"""Unit tests for wallet copy-eligibility and arb/market-maker noise scoring."""

from __future__ import annotations

import unittest

from polyedge_audit.eligibility import score_wallet_eligibility


class TestWalletEligibility(unittest.TestCase):
    def test_split_redeem_arbitrageur_rejected(self) -> None:
        wallet = "0x1111111111111111111111111111111111111111"
        events = (
            [
                {"type": "SPLIT", "condition_id": f"c_{i}", "timestamp": 1796000000 + i * 60}
                for i in range(42)
            ]
            + [
                {"type": "REDEEM", "condition_id": f"c_{i}", "timestamp": 1796003600 + i * 60}
                for i in range(42)
            ]
        )
        rep = score_wallet_eligibility(
            wallet=wallet,
            activity_payload={"data": events, "pagination": {"next_cursor": None}},
            leaderboard_row={"rank": 1, "user_id": wallet, "pnl": 5850001.62},
        )
        self.assertFalse(rep.copy_eligible)
        self.assertEqual(rep.directional_trade_events, 0)
        self.assertEqual(rep.split_events, 42)
        self.assertEqual(rep.redeem_events, 42)
        self.assertAlmostEqual(rep.arb_noise_ratio, 0.50, places=4)
        joined = " | ".join(rep.disqualification_reasons)
        self.assertIn("INSUFFICIENT_DIRECTIONAL_TRADES", joined)
        self.assertIn("ARB_SPLIT_MERGE_CONVERSION_NOISE", joined)

    def test_negrisk_merge_conversion_arbitrageur_rejected(self) -> None:
        wallet = "0x2222222222222222222222222222222222222222"
        events = (
            [
                {"type": "MERGE", "condition_id": f"c_{i % 8}", "timestamp": 1796100000 + i}
                for i in range(68)
            ]
            + [
                {"type": "CONVERSION", "condition_id": f"c_{i % 4}", "timestamp": 1796101000 + i}
                for i in range(9)
            ]
            + [
                {"type": "REDEEM", "condition_id": f"c_{i}", "timestamp": 1796102000 + i}
                for i in range(2)
            ]
            + [
                {
                    "type": "TRADE",
                    "side": "BUY",
                    "token_id": f"tok_{i}",
                    "price": 0.48,
                    "size": 500,
                    "condition_id": f"c_tr_{i}",
                    "timestamp": 1796103000 + i * 300,
                }
                for i in range(21)
            ]
        )
        rep = score_wallet_eligibility(
            wallet=wallet,
            activity_payload={"data": events},
            leaderboard_row={"rank": 2, "user_id": wallet, "user_name": "arb_wallet", "pnl": 5619521.57},
        )
        self.assertFalse(rep.copy_eligible)
        self.assertEqual(rep.merge_events, 68)
        self.assertEqual(rep.conversion_events, 9)
        self.assertEqual(rep.arb_noise_events, 77)
        self.assertAlmostEqual(rep.arb_noise_ratio, 0.77, places=4)
        self.assertTrue(
            any("ARB_SPLIT_MERGE_CONVERSION_NOISE" in r for r in rep.disqualification_reasons)
        )

    def test_two_sided_market_maker_and_hft_scalper_rejected(self) -> None:
        wallet = "0x3333333333333333333333333333333333333333"
        events = []
        for idx in range(10):
            events.append(
                {
                    "type": "TRADE",
                    "side": "BUY",
                    "token_id": f"yes_{idx}",
                    "price": 0.49,
                    "size": 400,
                    "condition_id": f"cond_{idx}",
                    "timestamp": 1796200000 + idx * 120,
                }
            )
            events.append(
                {
                    "type": "TRADE",
                    "side": "SELL",
                    "token_id": f"yes_{idx}",
                    "price": 0.51,
                    "size": 400,
                    "condition_id": f"cond_{idx}",
                    "timestamp": 1796200000 + idx * 120 + 35,
                }
            )
        rep = score_wallet_eligibility(
            wallet, {"data": events}, {"pnl": 12000.0, "volume": 900000.0}
        )
        self.assertFalse(rep.copy_eligible)
        self.assertAlmostEqual(rep.two_sided_condition_ratio, 1.0, places=4)
        self.assertAlmostEqual(rep.median_hold_seconds or 0.0, 35.0, places=2)
        joined = " | ".join(rep.disqualification_reasons)
        self.assertIn("TWO_SIDED_MARKET_MAKER", joined)
        self.assertIn("HFT_SCALPER_HOLD_UNDER_180S", joined)

    def test_clean_directional_whale_approved(self) -> None:
        wallet = "0x7777777777777777777777777777777777777777"
        events = []
        base_ts = 1795000000
        for i in range(15):
            cid = f"dir_cond_{i}"
            events.append(
                {
                    "type": "TRADE",
                    "side": "BUY",
                    "token_id": f"tok_yes_{i}",
                    "price": 0.60,
                    "size": 1000.0,
                    "usdc_size": 600.0,
                    "condition_id": cid,
                    "timestamp": base_ts + i * 10_000,
                }
            )
            payout = 1000.0 if i < 11 else 0.0
            events.append(
                {
                    "type": "REDEEM",
                    "usdc_size": payout,
                    "condition_id": cid,
                    "timestamp": base_ts + i * 10_000 + 172_800,
                }
            )
        rep = score_wallet_eligibility(
            wallet=wallet,
            activity_payload={"data": events},
            leaderboard_row={"rank": 19, "user_id": wallet, "user_name": "MacroConviction", "pnl": 2000.0},
        )
        self.assertTrue(rep.copy_eligible, msg=f"Unexpected reasons: {rep.disqualification_reasons}")
        self.assertEqual(rep.arb_noise_events, 0)
        self.assertEqual(rep.two_sided_conditions, 0)
        self.assertEqual(rep.closed_positions_n, 15)
        self.assertEqual(rep.estimate_status, "observed")
        self.assertAlmostEqual(rep.estimated_directional_win_rate or 0.0, round(11 / 15, 4), places=4)
        self.assertGreaterEqual(rep.median_hold_seconds or 0.0, 172_800.0)
        self.assertEqual(rep.historical_directional_edge_pct, 25.0)
        self.assertTrue(rep.edge_capped)
        self.assertEqual(rep.edge_source, "closed_conditions")
        self.assertEqual(rep.disqualification_reasons, ())

    def test_empty_or_invalid_payload_rejected(self) -> None:
        rep = score_wallet_eligibility("0xabcd", {"data": []}, {"pnl": 100.0})
        self.assertFalse(rep.copy_eligible)
        self.assertEqual(rep.total_events, 0)
        self.assertIn("NO_ACTIVITY_EVENTS", rep.disqualification_reasons)
        rep_bad = score_wallet_eligibility("0xabcd", "not-a-dict", None)
        self.assertFalse(rep_bad.copy_eligible)
        self.assertEqual(rep_bad.total_events, 0)

    def test_millisecond_and_iso_timestamps_are_parsed(self) -> None:
        wallet = "0x8888888888888888888888888888888888888888"
        events = []
        for i in range(10):
            cid = f"iso_{i}"
            events.append(
                {
                    "type": "TRADE",
                    "side": "BUY",
                    "token_id": f"tok_{i}",
                    "price": 0.5,
                    "size": 200.0,
                    "condition_id": cid,
                    "timestamp": 1795000000000 + i * 10_000_000,
                }
            )
            events.append(
                {
                    "type": "REDEEM",
                    "usdc_size": 200.0 if i < 8 else 0.0,
                    "condition_id": cid,
                    "timestamp": "2026-11-20T12:00:00Z",
                }
            )
        rep = score_wallet_eligibility(wallet, {"data": events})
        self.assertIsNotNone(rep.median_hold_seconds)
        self.assertGreater(rep.median_hold_seconds or 0.0, 0.0)

    def test_open_only_whale_uses_single_user_leaderboard_pnl_and_rank_pnl(self) -> None:
        wallet = "0x2c335066fe58fe9237c3d3dc7b275c2a034a0563"
        events = [
            {
                "type": "TRADE",
                "side": "BUY",
                "token_id": f"tok_{i % 5}",
                "price": 0.55,
                "size": 1000.0,
                "usdc_size": 550.0,
                "condition_id": f"open_cond_{i % 5}",
                "timestamp": 1797700000 + i * 60,
            }
            for i in range(99)
        ] + [
            {
                "type": "REDEEM",
                "usdc_size": 5000.0,
                "condition_id": "older_resolved_cond",
                "timestamp": 1797710000,
            }
        ]
        # Data API v2 single-user /v2/leaderboard?user=... returns rank_pnl instead of rank.
        single_user_lb = {
            "user_id": wallet,
            "user_name": "whale_open_positions",
            "rank_pnl": 4,
            "pnl": 2288006.99,
            "volume": 209096505.03,
        }
        rep = score_wallet_eligibility(wallet, {"data": events}, leaderboard_row=single_user_lb)
        self.assertFalse(rep.copy_eligible)
        self.assertEqual(rep.leaderboard_rank, 4)
        self.assertEqual(rep.user_name, "whale_open_positions")
        self.assertAlmostEqual(rep.reported_pnl_usd, 2288006.99, places=2)
        self.assertEqual(rep.closed_positions_n, 0)
        self.assertEqual(rep.estimate_status, "insufficient_sample")
        self.assertIsNone(rep.estimated_directional_win_rate)
        self.assertIsNone(rep.historical_directional_edge_pct)
        self.assertFalse(rep.edge_capped)
        self.assertEqual(rep.edge_source, "none")
        self.assertTrue(
            any("INSUFFICIENT_CLOSED_POSITIONS_FOR_EDGE" in r for r in rep.disqualification_reasons)
        )

        # Without leaderboard row, behavior stays identically fail-closed with null estimates.
        rep_no_lb = score_wallet_eligibility(wallet, {"data": events}, leaderboard_row=None)
        self.assertFalse(rep_no_lb.copy_eligible)
        self.assertEqual(rep_no_lb.estimate_status, "insufficient_sample")
        self.assertIsNone(rep_no_lb.estimated_directional_win_rate)
        self.assertIsNone(rep_no_lb.historical_directional_edge_pct)
        self.assertEqual(rep_no_lb.edge_source, "none")

    def test_small_closed_sample_returns_null_and_observed_sample_tracks_edge_cap(self) -> None:
        wallet = "0x9999999999999999999999999999999999999999"
        base_ts = 1796500000

        def _make_closed(n: int, buy_price: float, sell_price: float) -> list[dict[str, object]]:
            ev: list[dict[str, object]] = []
            for i in range(n):
                cid = f"c_{i}"
                ev.append(
                    {
                        "type": "TRADE",
                        "side": "BUY",
                        "token_id": f"t_{i}",
                        "price": buy_price,
                        "size": 100.0,
                        "usdc_size": 100.0 * buy_price,
                        "condition_id": cid,
                        "timestamp": base_ts + i * 50_000,
                    }
                )
                ev.append(
                    {
                        "type": "TRADE",
                        "side": "SELL",
                        "token_id": f"t_{i}",
                        "price": sell_price,
                        "size": 100.0,
                        "usdc_size": 100.0 * sell_price,
                        "condition_id": cid,
                        "timestamp": base_ts + i * 50_000 + 20_000,
                    }
                )
            return ev

        # Small sample (n = 5 < 10): must fail closed with null estimates (never 0.58 or +/-25%).
        rep_small = score_wallet_eligibility(
            wallet,
            {"data": _make_closed(5, 0.50, 0.90)},
            leaderboard_row={"pnl": 50000.0, "volume": 100000.0},
        )
        self.assertEqual(rep_small.closed_positions_n, 5)
        self.assertEqual(rep_small.estimate_status, "insufficient_sample")
        self.assertIsNone(rep_small.estimated_directional_win_rate)
        self.assertIsNone(rep_small.historical_directional_edge_pct)
        self.assertFalse(rep_small.edge_capped)
        self.assertEqual(rep_small.edge_source, "none")
        self.assertFalse(rep_small.copy_eligible)

        # Sufficient sample (n = 10), moderate ROI (+12.5%): observed and uncapped.
        rep_uncapped = score_wallet_eligibility(wallet, {"data": _make_closed(10, 0.80, 0.90)})
        self.assertEqual(rep_uncapped.closed_positions_n, 10)
        self.assertEqual(rep_uncapped.estimate_status, "observed")
        self.assertEqual(rep_uncapped.estimated_directional_win_rate, 1.0)
        self.assertAlmostEqual(rep_uncapped.historical_directional_edge_pct or 0.0, round(12.5 * (10 / 13), 3), places=3)
        self.assertFalse(rep_uncapped.edge_capped)
        self.assertEqual(rep_uncapped.edge_source, "closed_conditions")
        self.assertTrue(rep_uncapped.copy_eligible)

        # Sufficient sample (n = 10), extreme ROI (+80% -> clamped +60%, shrunk > 25%): observed and capped.
        rep_capped = score_wallet_eligibility(wallet, {"data": _make_closed(10, 0.50, 0.90)})
        self.assertEqual(rep_capped.closed_positions_n, 10)
        self.assertEqual(rep_capped.estimate_status, "observed")
        self.assertEqual(rep_capped.historical_directional_edge_pct, 25.0)
        self.assertTrue(rep_capped.edge_capped)
        self.assertTrue(rep_capped.copy_eligible)

    def test_reward_events_excluded_from_arb_noise_ratio_denominator(self) -> None:
        wallet = "0x629c2844d5c0e36774a67fe10dcd43ca31a76c01"
        base_ts = 1797700000
        # 80 directional trades + 10 MERGE + 10 reward/rebate/yield events = 100 raw events.
        # Excluding rewards: 10 / 90 = 11.11% > 10% (must reject rather than dilute to 10.0%).
        reward_types = ["REWARD", "MAKER_REBATE", "TAKER_REBATE", "YIELD", "REFERRAL_REWARD"]
        events = (
            [
                {
                    "type": "TRADE",
                    "side": "BUY",
                    "token_id": f"tok_{i}",
                    "price": 0.50,
                    "size": 200.0,
                    "usdc_size": 100.0,
                    "condition_id": f"c_{i}",
                    "timestamp": base_ts + i * 300,
                }
                for i in range(80)
            ]
            + [
                {"type": "MERGE", "condition_id": f"m_{i}", "timestamp": base_ts + i * 60}
                for i in range(10)
            ]
            + [
                {
                    "type": reward_types[i % len(reward_types)],
                    "condition_id": "",
                    "usdc_size": 9.5,
                    "timestamp": base_ts + i * 60,
                }
                for i in range(10)
            ]
        )
        rep = score_wallet_eligibility(
            wallet,
            {"data": events},
            leaderboard_row={"rank_pnl": 5, "pnl": 1925159.41, "volume": 485660.21},
        )
        self.assertEqual(rep.total_events, 100)
        self.assertEqual(rep.directional_trade_events, 80)
        self.assertEqual(rep.reward_events, 10)
        self.assertEqual(rep.other_events, 0)
        self.assertEqual(rep.arb_noise_events, 10)
        self.assertAlmostEqual(rep.arb_noise_ratio, 10 / 90, places=4)
        self.assertFalse(rep.copy_eligible)
        self.assertTrue(
            any("ARB_SPLIT_MERGE_CONVERSION_NOISE" in r for r in rep.disqualification_reasons)
        )


if __name__ == "__main__":
    unittest.main()
