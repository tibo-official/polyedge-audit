"""Offline CLI tests using a stub Polymarket client."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from polyedge_audit import __version__
from polyedge_audit.cli import main
from polyedge_audit.client import PolymarketAuditClient
from polyedge_audit.models import MarketFeeMetadata, OrderBookSnapshot, OrderBookLevel


class _StubClient:
    def fetch_leaderboard(self, time_period: str = "month", sort_by: str = "PNL", limit: int = 20):
        rows = [
            {"rank": 1, "user_id": "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "user_name": "arb", "pnl": 100000.0, "volume": 500000.0},
            {"rank": 2, "user_id": "0xbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", "user_name": "trader", "pnl": 50000.0, "volume": 400000.0},
            {"rank": 4, "user_id": "0xcccccccccccccccccccccccccccccccccccccccc", "user_name": "open_whale", "pnl": 2288006.99, "volume": 209096505.03},
        ]
        return rows[:limit], 12.5

    def fetch_wallet_leaderboard(self, wallet: str, time_period: str = "month"):
        norm = wallet.strip().lower()
        if norm.startswith("0xcccc"):
            return {
                "user_id": norm,
                "user_name": "open_whale",
                "rank_pnl": 4,
                "pnl": 2288006.99,
                "volume": 209096505.03,
            }, 5.5
        if norm.startswith("0xbbbb"):
            return {
                "user_id": norm,
                "user_name": "trader",
                "rank_pnl": 2,
                "pnl": 50000.0,
                "volume": 400000.0,
            }, 5.0
        return None, 4.0

    def fetch_wallet_activity(self, wallet: str, limit: int = 100):
        if wallet.startswith("0xaaaa"):
            events = [
                {"type": "MERGE", "condition_id": f"c{i}", "timestamp": 1796000000 + i}
                for i in range(20)
            ]
        elif wallet.startswith("0xcccc"):
            events = [
                {
                    "type": "TRADE",
                    "side": "BUY",
                    "token_id": f"tok{i % 5}",
                    "price": 0.55,
                    "size": 1000.0,
                    "usdc_size": 550.0,
                    "condition_id": f"open_c{i % 5}",
                    "timestamp": 1796000000 + i * 60,
                }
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

    def test_cli_help_subprocess_exits_zero_on_python_39_plus(self) -> None:
        self.assertGreaterEqual(sys.version_info[:2], (3, 9))
        pkg_root = Path(__file__).resolve().parent.parent
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        for extra_args in (
            ("--help",),
            ("audit-leaderboard", "--help"),
            ("audit-wallet", "--help"),
            ("probe-book", "--help"),
        ):
            proc = subprocess.run(
                [sys.executable, "-B", "-m", "polyedge_audit.cli", *extra_args],
                cwd=str(pkg_root),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                msg=f"CLI failed for {extra_args} on Python {sys.version}: {proc.stderr}",
            )
            self.assertIn("usage:", proc.stdout.lower())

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

    def test_audit_wallet_matches_leaderboard_without_closed_positions(self) -> None:
        wallet = "0xcccccccccccccccccccccccccccccccccccccccc"
        buf_wallet = io.StringIO()
        buf_lb = io.StringIO()
        with patch("polyedge_audit.cli.PolymarketAuditClient", _StubClient):
            with redirect_stdout(buf_wallet):
                rc_w = main(["audit-wallet", "--wallet", wallet, "--limit", "100"])
            with redirect_stdout(buf_lb):
                rc_lb = main(["audit-leaderboard", "--limit", "3"])
        self.assertEqual(rc_w, 0)
        self.assertEqual(rc_lb, 0)
        wallet_out = json.loads(buf_wallet.getvalue())
        lb_out = json.loads(buf_lb.getvalue())
        lb_report = next(r for r in lb_out["reports"] if r["wallet"] == wallet)
        self.assertEqual(wallet_out["report"], lb_report)
        self.assertFalse(wallet_out["report"]["copy_eligible"])
        self.assertEqual(wallet_out["report"]["leaderboard_rank"], 4)
        self.assertEqual(wallet_out["report"]["closed_positions_n"], 0)
        self.assertEqual(wallet_out["report"]["estimate_status"], "insufficient_sample")
        self.assertIsNone(wallet_out["report"]["estimated_directional_win_rate"])
        self.assertIsNone(wallet_out["report"]["historical_directional_edge_pct"])
        self.assertFalse(wallet_out["report"]["edge_capped"])
        self.assertEqual(wallet_out["report"]["edge_source"], "none")
        self.assertAlmostEqual(wallet_out["http_latency_ms"], 13.5, places=2)

    def test_fetch_wallet_leaderboard_handles_dict_null_and_errors(self) -> None:
        client = PolymarketAuditClient()
        sample = {"user_id": "0xabc", "rank_pnl": 4, "pnl": 100.0, "volume": 5000.0}
        with patch.object(client, "_get_json", return_value=({"data": sample}, 11.2)):
            row, ms = client.fetch_wallet_leaderboard("0xABC")
        self.assertEqual(row, sample)
        self.assertEqual(ms, 11.2)

        with patch.object(client, "_get_json", return_value=({"data": None}, 9.1)):
            row_none, ms_none = client.fetch_wallet_leaderboard("0xabc")
        self.assertIsNone(row_none)
        self.assertEqual(ms_none, 9.1)

        with patch.object(client, "_get_json", side_effect=OSError("timeout")):
            with self.assertRaises(OSError):
                client.fetch_wallet_leaderboard("0xabc")

    def test_fetch_wallet_leaderboard_rejects_mismatched_rows(self) -> None:
        client, top = PolymarketAuditClient(), {"rank": 1, "user_id": "0xtop", "pnl": 4.7e6}
        for payload in ({"data": [top]}, {"data": top}):
            with patch.object(client, "_get_json", return_value=(payload, 1.0)):
                self.assertEqual(client.fetch_wallet_leaderboard("0xabc"), (None, 1.0))
        matched = {"proxyWallet": "0xABC", "pnl": 50.0}
        with patch.object(client, "_get_json", return_value=({"data": [top, matched]}, 2.0)):
            self.assertEqual(client.fetch_wallet_leaderboard("0xabc"), (matched, 2.0))

    def test_audit_wallet_leaderboard_lookup_status(self) -> None:
        class _ErrClient(_StubClient):
            def fetch_wallet_leaderboard(self, wallet: str, time_period: str = "month"):
                raise OSError("HTTP 429")
        for cls, wallet, expected in ((_StubClient, "0xcccc", "ok"), (_StubClient, "0xaaaa", "not_found"), (_ErrClient, "0xcccc", "error")):
            buf = io.StringIO()
            with patch("polyedge_audit.cli.PolymarketAuditClient", cls), redirect_stdout(buf):
                self.assertEqual(main(["audit-wallet", "--wallet", wallet]), 0)
            self.assertEqual(json.loads(buf.getvalue())["leaderboard_lookup_status"], expected)


if __name__ == "__main__":
    unittest.main()
