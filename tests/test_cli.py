"""Offline CLI tests using a stub Polymarket client."""

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from polyedge_audit import __version__
from polyedge_audit.cli import main
from polyedge_audit.models import MarketFeeMetadata, OrderBookSnapshot, OrderBookLevel


class _StubClient:
    def fetch_leaderboard(self, time_period: str = "month", sort_by: str = "PNL", limit: int = 20):
        rows = [
            {"rank": 1, "user_id": "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "user_name": "arb", "pnl": 100000.0, "volume": 500000.0},
            {"rank": 2, "user_id": "0xbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", "user_name": "trader", "pnl": 50000.0, "volume": 400000.0},
        ]
        return rows[:limit], 12.5

    def fetch_wallet_activity(self, wallet: str, limit: int = 100):
        if wallet.startswith("0xaaaa"):
            events = [
                {"type": "MERGE", "condition_id": f"c{i}", "timestamp": 1796000000 + i}
                for i in range(20)
            ]
        else:
            events = []
            base = 1796000000
            for i in range(10):
                events.append(
                    {
                        "type": "TRADE",
                        "side": "BUY",
                        "token_id": f"tok{i}",
                        "price": 0.5,
                        "size": 200.0,
                        "usdc_size": 100.0,
                        "condition_id": f"c{i}",
                        "timestamp": base + i * 10000,
                    }
                )
                events.append(
                    {
                        "type": "REDEEM",
                        "usdc_size": 200.0,
                        "condition_id": f"c{i}",
                        "timestamp": base + i * 10000 + 172800,
                    }
                )
        return {"data": events}, 8.0

    def fetch_clob_book(self, token_id: str):
        snap = OrderBookSnapshot(
            token_id=token_id,
            asks=(OrderBookLevel(price=0.50, size=2000.0),),
            bids=(OrderBookLevel(price=0.49, size=2000.0),),
            raw_asks_descending_trap=False,
            raw_bids_ascending_note=False,
            best_ask=0.50,
            best_bid=0.49,
            spread_abs=0.01,
            spread_pct=2.0,
            total_ask_depth_usd=1000.0,
            total_bid_depth_usd=980.0,
        )
        return snap, 6.0

    def fetch_market_fee_metadata(self, token_id: str):
        return (
            MarketFeeMetadata(
                token_id=token_id,
                market_slug="stub-market",
                category="sports",
                fees_enabled=True,
                schedule_rate=0.05,
                schedule_exponent=1,
            ),
            4.0,
        )


class TestCli(unittest.TestCase):
    def test_help_and_version_exit_zero(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            with self.assertRaises(SystemExit) as cm:
                main(["--help"])
        self.assertEqual(cm.exception.code, 0)
        self.assertIn("polyedge-audit", buf.getvalue())

        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            with self.assertRaises(SystemExit) as cm2:
                main(["--version"])
        self.assertEqual(cm2.exception.code, 0)
        self.assertIn(__version__, buf2.getvalue())

    def test_audit_leaderboard_offline_stub(self) -> None:
        buf = io.StringIO()
        with patch("polyedge_audit.cli.PolymarketAuditClient", _StubClient):
            with redirect_stdout(buf):
                rc = main(["audit-leaderboard", "--limit", "2"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["audited_count"], 2)
        self.assertEqual(data["copy_eligible_count"], 1)
        self.assertEqual(data["disqualified_count"], 1)
        self.assertFalse(data["reports"][0]["copy_eligible"])
        self.assertTrue(data["reports"][1]["copy_eligible"])
        self.assertRegex(data["sampled_at_utc"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

    def test_probe_book_offline_stub(self) -> None:
        buf = io.StringIO()
        with patch("polyedge_audit.cli.PolymarketAuditClient", _StubClient):
            with redirect_stdout(buf):
                rc = main(["probe-book", "--token-id", "12345", "--side", "BUY"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["market_slug"], "stub-market")
        self.assertEqual(data["vwap_500"]["target_usd"], 500.0)
        self.assertEqual(data["vwap_2000"]["target_usd"], 2000.0)
        self.assertAlmostEqual(data["vwap_500"]["vwap_price"], 0.50, places=6)
        self.assertAlmostEqual(data["vwap_500"]["fee"]["taker_fee_pct"], 2.5, places=4)


if __name__ == "__main__":
    unittest.main()
