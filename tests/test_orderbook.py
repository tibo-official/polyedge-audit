"""Unit tests for orderbook normalization, VWAP slippage, and CLOB V2 fees."""

from __future__ import annotations

import unittest

from polyedge_audit.models import MarketFeeMetadata
from polyedge_audit.orderbook import (
    compute_clob_v2_taker_fee,
    evaluate_copy_execution,
    normalize_clob_book,
    resolve_category_fee_rate,
    walk_orderbook_vwap,
)


class TestOrderbookAndFees(unittest.TestCase):
    def test_descending_asks_trap_and_zero_size_filtering(self) -> None:
        raw_book = {
            "asset_id": "example-token-1",
            "asks": [
                {"price": "0.99", "size": "5000"},
                {"price": "0.95", "size": "0"},
                {"price": "0.92", "size": "-12"},
                {"price": "0.90", "size": "800"},
                {"price": "0.88", "size": "150"},
                {"price": "0.88", "size": "150"},
                {"price": "0.87", "size": "200"},
            ],
            "bids": [
                {"price": "0.10", "size": "1000"},
                {"price": "0.85", "size": "400"},
                {"price": "0.86", "size": "250"},
            ],
        }
        snap = normalize_clob_book(raw_book)
        self.assertTrue(snap.raw_asks_descending_trap)
        self.assertTrue(snap.raw_bids_ascending_note)
        self.assertEqual(snap.best_ask, 0.87)
        self.assertEqual(snap.best_bid, 0.86)
        self.assertEqual(snap.asks[0].price, snap.best_ask)
        self.assertEqual(snap.bids[0].price, snap.best_bid)
        self.assertEqual(len(snap.asks), 4)
        self.assertAlmostEqual(snap.asks[1].price, 0.88)
        self.assertAlmostEqual(snap.asks[1].size, 300.0)

        res_500 = walk_orderbook_vwap(snap, target_usd=500.0, side="BUY", whale_fill_price=0.80)
        self.assertTrue(res_500.fully_filled)
        self.assertEqual(res_500.levels_walked, 3)
        expected_vwap = 500.0 / (200.0 + 300.0 + 62.0 / 0.90)
        self.assertAlmostEqual(res_500.vwap_price, expected_vwap, places=5)
        self.assertLess(res_500.vwap_price, 0.89)

    def test_clob_v2_dynamic_fee_and_legacy_flag_ignored(self) -> None:
        meta = MarketFeeMetadata(
            token_id="example-token-2",
            market_slug="btc-updown-5m-1796854800",
            category="crypto",
            fees_enabled=True,
            schedule_rate=0.05,
            schedule_exponent=1,
            legacy_base_fee_flag=1000,
        )
        fee = compute_clob_v2_taker_fee(vwap_price=0.52, filled_usd=5.20, meta=meta)
        self.assertTrue(fee.fees_enabled)
        self.assertEqual(fee.fee_source, "gamma_schedule")
        self.assertAlmostEqual(fee.taker_fee_pct, 2.40, places=4)
        self.assertAlmostEqual(fee.taker_fee_usd, 0.124800, places=6)

        meta_disabled = MarketFeeMetadata(
            token_id="example-token-3",
            market_slug="legacy-free-market",
            fees_enabled=False,
            schedule_rate=0.05,
            legacy_base_fee_flag=1000,
        )
        fee_zero = compute_clob_v2_taker_fee(vwap_price=0.52, filled_usd=1000.0, meta=meta_disabled)
        self.assertEqual(fee_zero.taker_fee_pct, 0.0)
        self.assertEqual(fee_zero.taker_fee_usd, 0.0)
        self.assertEqual(fee_zero.fee_source, "fees_disabled")

        self.assertEqual(resolve_category_fee_rate("Sports", None, "ucl-psv-atm"), 0.05)
        self.assertEqual(resolve_category_fee_rate(None, "politics_elections_fees", "presidential-2028"), 0.05)
        self.assertEqual(resolve_category_fee_rate(None, "politics_fees", "macro-question"), 0.01)
        self.assertEqual(resolve_category_fee_rate("Geopolitics", None, "will-israel-strike-15"), 0.0)

    def test_sell_side_bid_walk_and_partial_depth_exhaustion(self) -> None:
        raw_book = {
            "asset_id": "thin-tok",
            "asks": [{"price": "0.60", "size": "100"}],
            "bids": [
                {"price": "0.50", "size": "400"},
                {"price": "0.55", "size": "400"},
            ],
        }
        snap, res_map = evaluate_copy_execution(
            raw_book=raw_book,
            side="SELL",
            whale_fill_price=0.56,
            notionals_usd=(300.0, 2000.0),
        )
        self.assertEqual(snap.best_bid, 0.55)
        r300 = res_map[300.0]
        self.assertTrue(r300.fully_filled)
        self.assertEqual(r300.levels_walked, 2)
        self.assertGreater(r300.depth_slippage_pct or 0.0, 0.0)

        r2000 = res_map[2000.0]
        self.assertFalse(r2000.fully_filled)
        self.assertAlmostEqual(r2000.filled_usd, 420.0, places=2)
        self.assertAlmostEqual(r2000.unfilled_usd, 1580.0, places=2)

    def test_invalid_inputs_are_rejected(self) -> None:
        with self.assertRaises(TypeError):
            normalize_clob_book("not-a-dict")  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            walk_orderbook_vwap(normalize_clob_book({"asks": [], "bids": []}), 500.0, side="HOLD")
        with self.assertRaises(ValueError):
            compute_clob_v2_taker_fee(float("nan"), 100.0)
        with self.assertRaises(ValueError):
            compute_clob_v2_taker_fee(True, 100.0)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
