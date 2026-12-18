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
        self.assertGreaterEqual(rep.median_hold_seconds or 0.0, 172_800.0)
        self.assertGreater(rep.historical_directional_edge_pct, 5.0)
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


if __name__ == "__main__":
    unittest.main()
