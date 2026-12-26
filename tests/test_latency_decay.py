"""Unit tests for post-fee net edge, maker-rebate dependency, and copy-latency decay."""

from __future__ import annotations

import json
import unittest
from decimal import Decimal

from polyedge_audit import (
    COPY_DELAYS_MS,
    CopyDecayConfig,
    CopyDecayInputs,
    compute_copy_decay,
    compute_copy_decay_from_inputs,
    extract_copy_decay_inputs,
    slippage_bps_from_execution,
)
from polyedge_audit.latency_decay import (
    ClosedEntry,
    adverse_drift_bps,
    normalize_slippage_bps,
    to_decimal,
)
from polyedge_audit.orderbook import normalize_clob_book, walk_orderbook_vwap

BASE_TS = 1796000000


def _trade(cid, side, price, size, ts, token=None, **extra):
    row = {
        "type": "TRADE",
        "side": side,
        "condition_id": cid,
        "token_id": token or f"tok-{cid}",
        "price": price,
        "size": size,
        "timestamp": ts,
    }
    row.update(extra)
    return row


def _redeem(cid, usdc, ts):
    return {"type": "REDEEM", "condition_id": cid, "usdc_size": usdc, "timestamp": ts}


def _directional_wallet(n=10, win_every=3):
    """n conditions: BUY 200 @ 0.50, redeem 400 on 2 of every 3, 0 otherwise."""
    events = []
    for i in range(n):
        cid = f"c{i}"
        events.append(_trade(cid, "BUY", 0.5, 200, BASE_TS + i * 10_000))
        events.append(_redeem(cid, 400 if i % win_every else 0, BASE_TS + i * 10_000 + 172_800))
    return {"data": events}


def _curve(report):
    return report.to_dict()["copy_decay_curve"]


class TestPostFeeAndFeeIllusion(unittest.TestCase):
    def test_fee_illusion_thin_margin_turns_negative_after_taker_fees(self) -> None:
        # Gross +$5 on $300 cost; 5% fee schedule: buy fee 0.05*0.70*300=10.5, sell fee 0.05*0.695*305=10.59875.
        events = [
            _trade("c1", "BUY", 0.30, 1000, BASE_TS, fee_rate=0.05),
            _trade("c1", "SELL", 0.305, 1000, BASE_TS + 86_400, fee_rate=0.05),
        ]
        report = compute_copy_decay({"data": events})
        self.assertEqual(report.headline_pre_fee_pnl_usd, 5.0)
        self.assertEqual(report.fee_drag_usd, 21.0988)
        self.assertEqual(report.post_fee_net_pnl_usd, -16.0988)
        self.assertTrue(report.fee_illusion_flag)
        self.assertAlmostEqual(report.pre_fee_roi_pct, 1.6667, places=4)
        self.assertLess(report.post_fee_roi_pct, 0.0)

    def test_no_fee_illusion_with_wide_margin(self) -> None:
        report = compute_copy_decay(_directional_wallet())
        # 10 x $100 cost; 6 winners x $400 -> exit $2,400, gross +$1,400; fees 0.01*0.5*100*10 = $5.
        self.assertEqual(report.closed_cost_basis_usd, 1000.0)
        self.assertEqual(report.gross_trading_pnl_usd, 1400.0)
        self.assertEqual(report.fee_drag_usd, 5.0)
        self.assertEqual(report.post_fee_net_pnl_usd, 1395.0)
        self.assertEqual(report.post_fee_roi_pct, 139.5)
        self.assertFalse(report.fee_illusion_flag)

    def test_no_fee_illusion_when_headline_already_negative(self) -> None:
        events = [
            _trade("c1", "BUY", 0.6, 100, BASE_TS),
            _redeem("c1", 0, BASE_TS + 100_000),
        ]
        report = compute_copy_decay({"data": events})
        self.assertLess(report.headline_pre_fee_pnl_usd, 0.0)
        self.assertFalse(report.fee_illusion_flag)

    def test_rebate_income_can_mask_fee_illusion_in_headline(self) -> None:
        inputs = CopyDecayInputs(
            closed_cost_basis_usd=Decimal("1000"),
            realized_exit_usd=Decimal("990"),
            wallet_fee_drag_usd=Decimal("40"),
            reward_income_usd=Decimal("30"),
            maker_rebate_usd=Decimal("30"),
        )
        report = compute_copy_decay_from_inputs(inputs)
        self.assertEqual(report.headline_pre_fee_pnl_usd, 20.0)
        self.assertEqual(report.post_fee_net_pnl_usd, -20.0)
        self.assertEqual(report.taker_alpha_net_pnl_usd, -50.0)
        self.assertTrue(report.fee_illusion_flag)

    def test_maker_labelled_fills_pay_no_wallet_fee_but_copier_still_pays_taker(self) -> None:
        events = [
            _trade("c1", "BUY", 0.5, 200, BASE_TS, liquidity="MAKER", fee_rate=0.05),
            _redeem("c1", 200, BASE_TS + 100_000),
        ]
        report = compute_copy_decay({"data": events})
        self.assertEqual(report.fee_drag_usd, 0.0)
        self.assertEqual(report.post_fee_net_pnl_usd, 100.0)
        self.assertEqual(report.maker_fill_share, 1.0)
        # Copier pays 0.05 * 0.5 * $100 = $2.50 taker fee at 0ms.
        self.assertEqual(_curve(report)["copy_pnl_0ms_usd"], 97.5)

    def test_category_fallback_and_config_override(self) -> None:
        events = [
            _trade("c1", "BUY", 0.5, 200, BASE_TS, slug="nba-lal-bos-2026-12-26"),
            _redeem("c1", 200, BASE_TS + 100_000),
        ]
        self.assertEqual(compute_copy_decay({"data": events}).fee_drag_usd, 2.5)
        zero = compute_copy_decay({"data": events}, config=CopyDecayConfig(fee_rate=Decimal("0")))
        self.assertEqual(zero.fee_drag_usd, 0.0)
        with self.assertRaises(ValueError):
            compute_copy_decay({"data": events}, config=CopyDecayConfig(fee_rate=Decimal("1.5")))


class TestLatencyMonotonicity(unittest.TestCase):
    def test_curve_is_monotonic_across_price_drift_and_slippage_grid(self) -> None:
        for price in ("0.05", "0.35", "0.62", "0.97", "0.998"):
            for k in ("0", "3.5", "15", "120", "500"):
                for slip in (0, 12.5, 400):
                    with self.subTest(price=price, k=k, slip=slip):
                        inputs = CopyDecayInputs(
                            closed_cost_basis_usd=Decimal(price) * 1000,
                            realized_exit_usd=Decimal("700"),
                            entries=(ClosedEntry(Decimal(price), Decimal("1000"), Decimal("0.05")),),
                            drift_bps_per_sqrt_second=Decimal(k),
                            closed_conditions_n=1,
                        )
                        curve = _curve(compute_copy_decay_from_inputs(inputs, orderbook_slippage_bps=slip))
                        self.assertGreaterEqual(curve["copy_pnl_0ms_usd"], curve["copy_pnl_100ms_usd"])
                        self.assertGreaterEqual(curve["copy_pnl_100ms_usd"], curve["copy_pnl_500ms_usd"])
                        self.assertGreaterEqual(curve["copy_pnl_500ms_usd"], curve["copy_pnl_2000ms_usd"])

    def test_points_match_flat_keys_and_delays(self) -> None:
        curve = _curve(compute_copy_decay(_directional_wallet(), orderbook_slippage_bps=30))
        self.assertEqual([p["delay_ms"] for p in curve["points"]], list(COPY_DELAYS_MS))
        self.assertEqual(COPY_DELAYS_MS, (100, 500, 2000))
        for point in curve["points"]:
            self.assertEqual(point["copy_pnl_usd"], curve[f"copy_pnl_{point['delay_ms']}ms_usd"])
            self.assertAlmostEqual(
                point["total_entry_slippage_bps"], 30 + point["adverse_drift_bps"], places=2
            )
        drifts = [p["adverse_drift_bps"] for p in curve["points"]]
        self.assertEqual(drifts, sorted(drifts))

    def test_sqrt_time_drift_exact_values(self) -> None:
        self.assertEqual(adverse_drift_bps(0, Decimal("15")), Decimal(0))
        self.assertEqual(adverse_drift_bps(1000, Decimal("15")), Decimal("15"))
        self.assertEqual(adverse_drift_bps(4000, Decimal("15")), Decimal("30"))
        self.assertGreater(adverse_drift_bps(2000, Decimal("1")), adverse_drift_bps(500, Decimal("1")))
        with self.assertRaises(ValueError):
            adverse_drift_bps(-1, Decimal("15"))

    def test_slippage_shifts_every_point_by_exact_entry_cost(self) -> None:
        base = _curve(compute_copy_decay(_directional_wallet()))
        slipped = _curve(compute_copy_decay(_directional_wallet(), orderbook_slippage_bps=100))
        # Entry notional $1,000 * 100 bps = $10 lower at every delay (no price cap binds at 0.50).
        for key in ("copy_pnl_0ms_usd", "copy_pnl_100ms_usd", "copy_pnl_500ms_usd", "copy_pnl_2000ms_usd"):
            self.assertAlmostEqual(base[key] - slipped[key], 10.0, places=3)

    def test_survival_flags_500ms_yes_2000ms_no(self) -> None:
        # pnl(d) = 10 - 500 * 200 * sqrt(d/1000) / 10_000 -> 500ms: +2.93, 2000ms: -4.14
        inputs = CopyDecayInputs(
            closed_cost_basis_usd=Decimal("500"),
            realized_exit_usd=Decimal("510"),
            entries=(ClosedEntry(Decimal("0.5"), Decimal("1000"), Decimal("0")),),
            drift_bps_per_sqrt_second=Decimal("200"),
            closed_conditions_n=1,
        )
        curve = _curve(compute_copy_decay_from_inputs(inputs))
        self.assertTrue(curve["survives_500ms"])
        self.assertFalse(curve["survives_2000ms"])
        self.assertAlmostEqual(curve["copy_pnl_500ms_usd"], 2.9289, places=4)
        self.assertAlmostEqual(curve["copy_pnl_2000ms_usd"], -4.1421, places=4)


class TestEdgeHalfLife(unittest.TestCase):
    def _inputs(self, exit_usd: str, k: str) -> CopyDecayInputs:
        return CopyDecayInputs(
            closed_cost_basis_usd=Decimal("500"),
            realized_exit_usd=Decimal(exit_usd),
            entries=(ClosedEntry(Decimal("0.5"), Decimal("1000"), Decimal("0")),),
            drift_bps_per_sqrt_second=Decimal(k),
            closed_conditions_n=1,
        )

    def test_half_life_matches_closed_form(self) -> None:
        # pnl(d) = 100 - 5 * sqrt(d / 1000); half (50) reached exactly at d = 100,000 ms.
        curve = _curve(compute_copy_decay_from_inputs(self._inputs("600", "100")))
        self.assertEqual(curve["copy_pnl_0ms_usd"], 100.0)
        self.assertEqual(curve["edge_half_life_ms"], 100_000)

    def test_faster_drift_shortens_half_life(self) -> None:
        slow = _curve(compute_copy_decay_from_inputs(self._inputs("600", "100")))["edge_half_life_ms"]
        fast = _curve(compute_copy_decay_from_inputs(self._inputs("600", "400")))["edge_half_life_ms"]
        self.assertEqual(fast, 6_250)  # sqrt(d/1000) = 2.5
        self.assertLess(fast, slow)

    def test_half_life_zero_without_copyable_edge(self) -> None:
        curve = _curve(compute_copy_decay_from_inputs(self._inputs("490", "100")))
        self.assertEqual(curve["edge_half_life_ms"], 0)
        self.assertFalse(curve["survives_500ms"])

    def test_half_life_none_when_no_decay(self) -> None:
        curve = _curve(compute_copy_decay_from_inputs(self._inputs("600", "0")))
        self.assertIsNone(curve["edge_half_life_ms"])
        self.assertEqual(curve["copy_pnl_100ms_usd"], curve["copy_pnl_2000ms_usd"])


class TestMakerRebateDependency(unittest.TestCase):
    def test_rebate_farmer_flagged(self) -> None:
        events = []
        for i in range(6):
            cid = f"mm{i}"
            ts = BASE_TS + i * 1000
            events.append(_trade(cid, "BUY", 0.50, 1000, ts, liquidity="MAKER"))
            events.append(_trade(cid, "SELL", 0.495, 1000, ts + 30, liquidity="MAKER"))
            events.append({"type": "MAKER_REBATE", "usdc_size": 25.0, "timestamp": ts + 60})
        report = compute_copy_decay({"data": events})
        self.assertEqual(report.maker_rebate_usd, 150.0)
        self.assertLess(report.taker_alpha_net_pnl_usd, 0.0)
        self.assertGreater(report.post_fee_net_pnl_usd, 0.0)
        self.assertEqual(report.maker_rebate_dependency_score, 1.0)
        self.assertTrue(report.maker_rebate_dependent)
        self.assertFalse(_curve(report)["survives_500ms"])

    def test_directional_taker_with_tiny_rebate_not_dependent(self) -> None:
        payload = _directional_wallet()
        payload["data"].append({"type": "REWARD", "usdc_size": 5.0, "timestamp": BASE_TS})
        report = compute_copy_decay(payload)
        self.assertEqual(report.maker_rebate_usd, 5.0)
        self.assertLess(report.maker_rebate_dependency_score, 0.01)
        self.assertFalse(report.maker_rebate_dependent)

    def test_non_maker_rewards_count_as_income_not_rebate_dependency(self) -> None:
        payload = {"data": [{"type": "REFERRAL_REWARD", "usdc_size": 50.0, "timestamp": BASE_TS}]}
        report = compute_copy_decay(payload)
        self.assertEqual(report.reward_income_usd, 50.0)
        self.assertEqual(report.maker_rebate_usd, 0.0)
        self.assertEqual(report.maker_rebate_dependency_score, 0.0)

    def test_score_blend_uses_two_sided_ratio_when_unlabelled(self) -> None:
        inputs = CopyDecayInputs(
            closed_cost_basis_usd=Decimal("100"),
            realized_exit_usd=Decimal("100"),
            maker_rebate_usd=Decimal("10"),
            reward_income_usd=Decimal("10"),
            two_sided_condition_ratio=Decimal("0.5"),
        )
        report = compute_copy_decay_from_inputs(inputs)
        # income share = 10 / (10 + 0) = 1 -> 0.7 * 1 + 0.3 * 0.5 = 0.85
        self.assertEqual(report.maker_rebate_dependency_score, 0.85)
        self.assertTrue(report.maker_rebate_dependent)
        self.assertIsNone(report.maker_fill_share)

    def test_score_bounded_zero_one(self) -> None:
        for rebate, alpha_exit, ratio in (("0", "50", "1"), ("1000", "0", "1"), ("1", "1000000", "0")):
            inputs = CopyDecayInputs(
                closed_cost_basis_usd=Decimal("100"),
                realized_exit_usd=Decimal(alpha_exit),
                maker_rebate_usd=Decimal(rebate),
                two_sided_condition_ratio=Decimal(ratio),
            )
            score = compute_copy_decay_from_inputs(inputs).maker_rebate_dependency_score
            self.assertGreaterEqual(score, 0.0)
            self.assertLessEqual(score, 1.0)


class TestExtractionAndDrift(unittest.TestCase):
    def test_observed_refill_drift_median(self) -> None:
        events = []
        # 5 same-token refill pairs, gap 4s, drift (p2 - p1) / p1: 0, 100, 200, 300, 400 bps -> /2 -> median 100.
        for i, p2 in enumerate((0.50, 0.505, 0.51, 0.515, 0.52)):
            ts = BASE_TS + i * 1000
            events.append(_trade(f"c{i}", "BUY", 0.50, 100, ts))
            events.append(_trade(f"c{i}", "BUY", p2, 100, ts + 4))
        inputs = extract_copy_decay_inputs({"data": events})
        self.assertEqual(inputs.drift_source, "observed_same_token_refills")
        self.assertEqual(inputs.drift_pairs_n, 5)
        self.assertEqual(inputs.drift_bps_per_sqrt_second, Decimal("100"))
        self.assertEqual(inputs.open_conditions_n, 5)
        self.assertEqual(inputs.closed_conditions_n, 0)

    def test_drift_prior_when_too_few_pairs_or_gap_too_wide(self) -> None:
        events = [
            _trade("c1", "BUY", 0.50, 100, BASE_TS),
            _trade("c1", "BUY", 0.60, 100, BASE_TS + 3600),
        ]
        inputs = extract_copy_decay_inputs({"data": events})
        self.assertEqual(inputs.drift_source, "default_prior")
        self.assertEqual(inputs.drift_pairs_n, 0)
        self.assertEqual(inputs.drift_bps_per_sqrt_second, Decimal("15"))

    def test_arb_conditions_excluded_and_partial_close_fraction(self) -> None:
        events = [
            {"type": "SPLIT", "condition_id": "arb", "usdc_size": 500, "timestamp": BASE_TS},
            _trade("arb", "SELL", 0.6, 500, BASE_TS + 10),
            _trade("p1", "BUY", 0.40, 1000, BASE_TS),
            _trade("p1", "SELL", 0.50, 500, BASE_TS + 86_400),
            _trade("bad", "BUY", 1.5, 10, BASE_TS),
        ]
        inputs = extract_copy_decay_inputs({"data": events})
        self.assertEqual(inputs.excluded_arb_conditions_n, 1)
        self.assertEqual(inputs.closed_conditions_n, 1)
        self.assertEqual(inputs.skipped_trade_events, 1)
        self.assertEqual(inputs.closed_cost_basis_usd, Decimal("200.00"))  # $400 * 50% closed
        self.assertEqual(inputs.realized_exit_usd, Decimal("250.00"))
        self.assertEqual(inputs.entries[0].shares, Decimal("500.0"))

    def test_insufficient_sample_on_empty_activity(self) -> None:
        for payload in ({"data": []}, [], None, {"unexpected": 1}):
            report = compute_copy_decay(payload)
            self.assertEqual(report.sample_status, "insufficient_sample")
            self.assertIsNone(report.pre_fee_roi_pct)
            self.assertIsNone(report.post_fee_roi_pct)
            self.assertFalse(report.fee_illusion_flag)
            self.assertEqual(_curve(report)["edge_half_life_ms"], 0)

    def test_deterministic_and_order_independent_json(self) -> None:
        payload = _directional_wallet()
        reversed_payload = {"data": list(reversed(payload["data"]))}
        first = compute_copy_decay(payload, orderbook_slippage_bps=17.5).to_json(sort_keys=True)
        second = compute_copy_decay(reversed_payload, orderbook_slippage_bps=17.5).to_json(sort_keys=True)
        self.assertEqual(first, second)
        parsed = json.loads(first)
        json.dumps(parsed, allow_nan=False)
        self.assertEqual(parsed["model_version"], "copy-decay/1")


class TestDecimalAndSlippageInputs(unittest.TestCase):
    def test_to_decimal_parsing(self) -> None:
        self.assertEqual(to_decimal(0.1), Decimal("0.1"))
        self.assertEqual(to_decimal("2.50"), Decimal("2.50"))
        self.assertEqual(to_decimal(3), Decimal(3))
        for bad in (True, float("nan"), float("inf"), "NaN", "abc", "", None):
            self.assertIsNone(to_decimal(bad))

    def test_slippage_validation(self) -> None:
        self.assertEqual(normalize_slippage_bps(None), Decimal(0))
        self.assertEqual(normalize_slippage_bps(12.5), Decimal("12.5"))
        for bad in (-1, float("nan"), float("inf"), True, "x"):
            with self.assertRaises(ValueError):
                normalize_slippage_bps(bad)

    def test_slippage_from_live_orderbook_execution(self) -> None:
        book = normalize_clob_book(
            {"asks": [{"price": "0.52", "size": "500"}, {"price": "0.50", "size": "500"}], "bids": []},
            token_id="tok",
        )
        execution = walk_orderbook_vwap(book, target_usd=500.0, side="BUY")
        bps = slippage_bps_from_execution(execution)
        self.assertEqual(bps, Decimal(repr(execution.depth_slippage_pct)) * 100)
        self.assertGreater(bps, 0)
        self.assertIsNone(slippage_bps_from_execution(None))
        report = compute_copy_decay(_directional_wallet(), orderbook_slippage_bps=bps)
        self.assertEqual(report.orderbook_slippage_bps, float(bps.quantize(Decimal("0.01"))))


if __name__ == "__main__":
    unittest.main()
