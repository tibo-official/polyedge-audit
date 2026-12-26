"""Offline CLI tests using a stub Polymarket client."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any, Dict, List
from unittest.mock import patch

from polyedge_audit import __version__
from polyedge_audit.cli import main
from polyedge_audit.client import USER_AGENT, PolymarketAuditClient
from polyedge_audit.models import MarketFeeMetadata, OrderBookLevel, OrderBookSnapshot


class _StubClient:
    calls: List[Dict[str, Any]] = []

    def __init__(self) -> None:
        self.__class__.calls = []

    def fetch_leaderboard(
        self,
        time_period: str = "month",
        sort_by: str = "PNL",
        limit: int = 20,
        max_pages: int = 10,
    ):
        self.__class__.calls.append(
            {
                "method": "fetch_leaderboard",
                "time_period": time_period,
                "sort_by": sort_by,
                "limit": limit,
                "max_pages": max_pages,
            }
        )
        rows = [
            {"rank": 1, "user_id": "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "user_name": "arb", "pnl": 100000.0, "volume": 500000.0},
            {"rank": 2, "user_id": "0xbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", "user_name": "trader", "pnl": 50000.0, "volume": 400000.0},
            {"rank": 4, "user_id": "0xcccccccccccccccccccccccccccccccccccccccc", "user_name": "open_whale", "pnl": 2288006.99, "volume": 209096505.03},
        ]
        return rows[:limit], 12.5

    def fetch_wallet_leaderboard(self, wallet: str, time_period: str = "month"):
        self.__class__.calls.append(
            {
                "method": "fetch_wallet_leaderboard",
                "wallet": wallet,
                "time_period": time_period,
            }
        )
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

    def fetch_wallet_activity(self, wallet: str, limit: int = 100, max_pages: int = 10):
        self.__class__.calls.append(
            {
                "method": "fetch_wallet_activity",
                "wallet": wallet,
                "limit": limit,
                "max_pages": max_pages,
            }
        )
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

    def test_version_and_user_agent_are_0_2_0(self) -> None:
        self.assertEqual(__version__, "0.2.0")
        self.assertIn("polyedge-audit/0.2.0", USER_AGENT)

    def test_fetch_leaderboard_cursor_pagination_and_validation(self) -> None:
        client = PolymarketAuditClient()
        requested_urls: List[str] = []

        def fake_get_json(url: str):
            requested_urls.append(url)
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            cursor = qs.get("cursor", [None])[0]
            if cursor is None:
                rows = [{"rank": i + 1, "user_id": f"0x{i:040x}"} for i in range(200)]
                return (
                    {"data": rows, "pagination": {"has_more": True, "next_cursor": "cur_page_2"}},
                    10.0,
                )
            if cursor == "cur_page_2":
                rows = [{"rank": 200 + i + 1, "user_id": f"0x{200 + i:040x}"} for i in range(50)]
                return (
                    {"data": rows, "pagination": {"has_more": True, "next_cursor": "cur_page_3"}},
                    15.5,
                )
            raise AssertionError(f"Unexpected cursor: {cursor}")

        with patch.object(client, "_get_json", side_effect=fake_get_json):
            rows, ms = client.fetch_leaderboard(
                time_period="week", sort_by="VOL", limit=250, max_pages=5
            )

        self.assertEqual(len(rows), 250)
        self.assertAlmostEqual(ms, 25.5, places=2)
        self.assertEqual(len(requested_urls), 2)
        for url in requested_urls:
            self.assertNotIn("offset=", url)
            self.assertIn("time_period=week", url)
            self.assertIn("sort_by=VOLUME", url)
        self.assertIn("limit=200", requested_urls[0])
        self.assertNotIn("cursor=", requested_urls[0])
        self.assertIn("limit=50", requested_urls[1])
        self.assertIn("cursor=cur_page_2", requested_urls[1])

        # Repeated cursor must terminate cleanly without looping forever.
        repeat_urls: List[str] = []

        def fake_repeat(url: str):
            repeat_urls.append(url)
            return (
                {"data": [{"rank": 1, "user_id": "0x1"}], "pagination": {"has_more": True, "next_cursor": "same"}},
                3.0,
            )

        with patch.object(client, "_get_json", side_effect=fake_repeat):
            rep_rows, _ = client.fetch_leaderboard(time_period="day", sort_by="PNL", limit=50, max_pages=10)
        self.assertEqual(len(repeat_urls), 2)
        self.assertEqual(len(rep_rows), 2)
        for url in repeat_urls:
            self.assertNotIn("offset=", url)

        # Validation rejects unsupported time_period and sort_by.
        with self.assertRaises(ValueError):
            client.fetch_leaderboard(time_period="year")
        with self.assertRaises(ValueError):
            client.fetch_leaderboard(sort_by="INVALID")

    def test_fetch_wallet_activity_cursor_pagination_and_bare_list(self) -> None:
        client = PolymarketAuditClient()
        requested_urls: List[str] = []

        def fake_get_json(url: str):
            requested_urls.append(url)
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            cursor = qs.get("cursor", [None])[0]
            if cursor is None:
                events = [{"type": "TRADE", "id": i} for i in range(500)]
                return (
                    {"data": events, "pagination": {"has_more": True, "next_cursor": "act_cur_2"}},
                    11.0,
                )
            if cursor == "act_cur_2":
                events = [{"type": "TRADE", "id": 500 + i} for i in range(150)]
                return (
                    {"data": events, "pagination": {"has_more": False, "next_cursor": None}},
                    9.25,
                )
            raise AssertionError(f"Unexpected cursor: {cursor}")

        with patch.object(client, "_get_json", side_effect=fake_get_json):
            payload, ms = client.fetch_wallet_activity("0xabc", limit=600, max_pages=5)

        self.assertIsInstance(payload, dict)
        self.assertEqual(len(payload["data"]), 600)
        self.assertAlmostEqual(ms, 20.25, places=2)
        self.assertEqual(len(requested_urls), 2)
        for url in requested_urls:
            self.assertNotIn("offset=", url)
        self.assertIn("limit=500", requested_urls[0])
        self.assertNotIn("cursor=", requested_urls[0])
        self.assertIn("limit=100", requested_urls[1])
        self.assertIn("cursor=act_cur_2", requested_urls[1])

        # Bare list payload returns sliced up to limit without cursor requests.
        bare_events = [{"type": "TRADE", "id": i} for i in range(25)]
        with patch.object(client, "_get_json", return_value=(bare_events, 4.0)):
            bare_payload, bare_ms = client.fetch_wallet_activity("0xabc", limit=10, max_pages=5)
        self.assertIsInstance(bare_payload, list)
        self.assertEqual(len(bare_payload), 10)
        self.assertAlmostEqual(bare_ms, 4.0, places=2)

    def test_cli_multiboard_flags_and_anonymize_handles(self) -> None:
        buf = io.StringIO()
        with patch("polyedge_audit.cli.PolymarketAuditClient", _StubClient), redirect_stdout(buf):
            rc = main(
                [
                    "audit-leaderboard",
                    "--time-period",
                    "week",
                    "--sort-by",
                    "VOLUME",
                    "--limit",
                    "3",
                    "--max-pages",
                    "4",
                    "--anonymize-handles",
                ]
            )
        self.assertEqual(rc, 0)
        out = json.loads(buf.getvalue())
        self.assertEqual(out["time_period"], "week")
        self.assertEqual(out["sort_by"], "VOLUME")
        self.assertEqual(
            [r["user_name"] for r in out["reports"]],
            ["trader_001", "trader_002", "trader_003"],
        )
        lb_call = _StubClient.calls[0]
        self.assertEqual(lb_call["time_period"], "week")
        self.assertEqual(lb_call["sort_by"], "VOLUME")
        self.assertEqual(lb_call["max_pages"], 4)

        # CLI alias VOL normalizes to VOLUME.
        buf_vol = io.StringIO()
        with patch("polyedge_audit.cli.PolymarketAuditClient", _StubClient), redirect_stdout(buf_vol):
            rc_vol = main(["audit-leaderboard", "--sort-by", "VOL", "--limit", "1"])
        self.assertEqual(rc_vol, 0)
        out_vol = json.loads(buf_vol.getvalue())
        self.assertEqual(out_vol["sort_by"], "VOLUME")
        self.assertEqual(_StubClient.calls[0]["sort_by"], "VOLUME")

        # audit-wallet supports --time-period, --max-pages, and --anonymize-handles.
        buf_w = io.StringIO()
        with patch("polyedge_audit.cli.PolymarketAuditClient", _StubClient), redirect_stdout(buf_w):
            rc_w = main(
                [
                    "audit-wallet",
                    "--wallet",
                    "0xcccccccccccccccccccccccccccccccccccccccc",
                    "--time-period",
                    "day",
                    "--max-pages",
                    "3",
                    "--anonymize-handles",
                ]
            )
        self.assertEqual(rc_w, 0)
        out_w = json.loads(buf_w.getvalue())
        self.assertEqual(out_w["time_period"], "day")
        self.assertEqual(out_w["report"]["user_name"], "trader_001")
        act_call = next(c for c in _StubClient.calls if c["method"] == "fetch_wallet_activity")
        wlb_call = next(c for c in _StubClient.calls if c["method"] == "fetch_wallet_leaderboard")
        self.assertEqual(act_call["max_pages"], 3)
        self.assertEqual(wlb_call["time_period"], "day")

    def test_verify_report_default_all_and_failure(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        script = repo_root / "verify_report.py"
        self.assertTrue(script.is_file())

        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(script)],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        data = json.loads(proc.stdout)
        self.assertTrue(data["ok"])
        self.assertEqual(len(data["verified_bundles"]), 1)
        self.assertEqual(data["verified_bundles"][0]["report"], "polymarket-top200-audit")
        self.assertTrue(data["verified_bundles"][0]["sha256_ok"])
        self.assertEqual(data["verified_bundles"][0]["diff_count"], 0)

        proc_all = subprocess.run(
            [sys.executable, "-I", "-B", str(script), "--all"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc_all.returncode, 0, msg=proc_all.stderr or proc_all.stdout)
        data_all = json.loads(proc_all.stdout)
        self.assertTrue(data_all["ok"])
        self.assertGreaterEqual(len(data_all["verified_bundles"]), 2)

        with tempfile.TemporaryDirectory() as tmpdir:
            bad_bundle = Path(tmpdir) / "bad-bundle"
            bad_bundle.mkdir()
            (bad_bundle / "recompute.py").write_text(
                'import json, sys\n'
                'print(json.dumps({"ok": True, "sha256_ok": True, "diff_count": 2, "report": "bad"}))\n'
                'sys.exit(0)\n',
                encoding="utf-8",
            )
            proc_bad = subprocess.run(
                [sys.executable, "-I", "-B", str(script), "--bundle", str(bad_bundle)],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc_bad.returncode, 0)
            data_bad = json.loads(proc_bad.stdout)
            self.assertFalse(data_bad["ok"])
            self.assertFalse(data_bad["verified_bundles"][0]["ok"])


class _FeeIllusionStubClient(_StubClient):
    """Stub whose 0xdddd wallet scalps a thin pre-fee margin on a 5% fee schedule."""

    def fetch_wallet_activity(self, wallet: str, limit: int = 100, max_pages: int = 10):
        if not wallet.startswith("0xdddd"):
            return super().fetch_wallet_activity(wallet, limit=limit, max_pages=max_pages)
        events = []
        for i in range(10):
            ts = 1796000000 + i * 10000
            events.append({"type": "TRADE", "side": "BUY", "token_id": f"t{i}", "price": 0.30,
                           "size": 1000.0, "condition_id": f"f{i}", "timestamp": ts, "fee_rate": 0.05})
            events.append({"type": "TRADE", "side": "SELL", "token_id": f"t{i}", "price": 0.305,
                           "size": 1000.0, "condition_id": f"f{i}", "timestamp": ts + 86400, "fee_rate": 0.05})
        return {"data": events}, 3.0


class TestCliCopyDecay(unittest.TestCase):
    WALLET = "0xbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"

    def _run(self, argv: List[str], client: Any = _StubClient) -> str:
        buf = io.StringIO()
        with patch("polyedge_audit.cli.PolymarketAuditClient", client), redirect_stdout(buf):
            self.assertEqual(main(argv), 0)
        return buf.getvalue()

    def _assert_argparse_error(self, argv: List[str]) -> None:
        with patch("polyedge_audit.cli.PolymarketAuditClient", _StubClient), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as cm:
                main(argv)
        self.assertEqual(cm.exception.code, 2)

    def test_default_output_has_no_copy_decay(self) -> None:
        wallet_out = json.loads(self._run(["audit-wallet", "--wallet", self.WALLET]))
        self.assertNotIn("copy_decay", wallet_out)
        lb_out = json.loads(self._run(["audit-leaderboard", "--limit", "3"]))
        self.assertNotIn("copy_decay_summary", lb_out)
        for report in lb_out["reports"]:
            self.assertNotIn("copy_decay", report)
        # Explicit --json is identical to the default JSON shape.
        explicit = json.loads(self._run(["audit-wallet", "--wallet", self.WALLET, "--json"]))
        self.assertEqual(set(explicit), set(wallet_out))
        self.assertEqual(explicit["report"], wallet_out["report"])

    def test_audit_wallet_with_copy_decay_json(self) -> None:
        out = json.loads(
            self._run(["audit-wallet", "--wallet", self.WALLET, "--with-copy-decay", "--json"])
        )
        decay = out["copy_decay"]
        curve = decay["copy_decay_curve"]
        self.assertEqual(decay["sample_status"], "observed")
        self.assertEqual(decay["closed_conditions_n"], 10)
        self.assertEqual(decay["headline_pre_fee_pnl_usd"], 1000.0)
        self.assertEqual(decay["post_fee_net_pnl_usd"], 995.0)
        self.assertFalse(decay["fee_illusion_flag"])
        self.assertFalse(decay["maker_rebate_dependent"])
        self.assertGreaterEqual(curve["copy_pnl_100ms_usd"], curve["copy_pnl_500ms_usd"])
        self.assertGreaterEqual(curve["copy_pnl_500ms_usd"], curve["copy_pnl_2000ms_usd"])
        self.assertTrue(curve["survives_500ms"])
        self.assertTrue(curve["survives_2000ms"])
        self.assertIn("edge_half_life_ms", curve)
        # The eligibility report itself is unchanged by the flag.
        plain = json.loads(self._run(["audit-wallet", "--wallet", self.WALLET]))
        self.assertEqual(out["report"], plain["report"])

    def test_copy_slippage_bps_lowers_copy_pnl(self) -> None:
        base = json.loads(self._run(["audit-wallet", "--wallet", self.WALLET, "--with-copy-decay"]))
        slipped = json.loads(
            self._run(["audit-wallet", "--wallet", self.WALLET, "--with-copy-decay", "--copy-slippage-bps", "100"])
        )
        self.assertEqual(slipped["copy_decay"]["orderbook_slippage_bps"], 100.0)
        self.assertAlmostEqual(
            base["copy_decay"]["copy_decay_curve"]["copy_pnl_500ms_usd"]
            - slipped["copy_decay"]["copy_decay_curve"]["copy_pnl_500ms_usd"],
            10.0,
            places=3,
        )

    def test_audit_wallet_with_copy_decay_text_block(self) -> None:
        text = self._run(["audit-wallet", "--wallet", self.WALLET, "--with-copy-decay", "--text"])
        with self.assertRaises(ValueError):
            json.loads(text)
        self.assertIn("Copy-Latency & Post-Fee Survival (100ms / 500ms / 2s)", text)
        for label in ("Post-fee net PnL:", "Fee illusion:", "Maker-rebate dependency:",
                      "Copy PnL 100ms:", "Copy PnL 500ms:", "Copy PnL 2s:", "Edge half-life:",
                      "Survives 500ms / 2s:"):
            self.assertIn(label, text)
        self.assertIn("$995.00", text)
        plain_text = self._run(["audit-wallet", "--wallet", self.WALLET, "--text"])
        self.assertIn("Copy-eligible: YES", plain_text)
        self.assertNotIn("Copy-Latency", plain_text)

    def test_fee_illusion_wallet_flagged_in_json_and_text(self) -> None:
        wallet = "0xdddddddddddddddddddddddddddddddddddddddd"
        out = json.loads(
            self._run(["audit-wallet", "--wallet", wallet, "--with-copy-decay"], _FeeIllusionStubClient)
        )
        decay = out["copy_decay"]
        self.assertEqual(decay["headline_pre_fee_pnl_usd"], 50.0)
        self.assertLess(decay["post_fee_net_pnl_usd"], 0.0)
        self.assertTrue(decay["fee_illusion_flag"])
        self.assertEqual(decay["copy_decay_curve"]["edge_half_life_ms"], 0)
        self.assertFalse(decay["copy_decay_curve"]["survives_500ms"])
        text = self._run(
            ["audit-wallet", "--wallet", wallet, "--with-copy-decay", "--text"], _FeeIllusionStubClient
        )
        self.assertIn("Fee illusion:            YES", text)
        self.assertIn("Survives 500ms / 2s:     no / no", text)

    def test_audit_leaderboard_with_copy_decay_json_and_text(self) -> None:
        out = json.loads(
            self._run(["audit-leaderboard", "--limit", "3", "--with-copy-decay", "--anonymize-handles"])
        )
        self.assertEqual(out["audited_count"], 3)
        self.assertEqual(out["copy_eligible_count"], 1)
        self.assertEqual([r["user_name"] for r in out["reports"]], ["trader_001", "trader_002", "trader_003"])
        decays = [r["copy_decay"] for r in out["reports"]]
        self.assertEqual(decays[0]["excluded_arb_conditions_n"], 20)
        self.assertEqual(decays[0]["sample_status"], "insufficient_sample")
        self.assertEqual(decays[2]["open_conditions_n"], 5)
        self.assertEqual(
            out["copy_decay_summary"],
            {
                "fee_illusion_count": 0,
                "maker_rebate_dependent_count": 0,
                "survives_500ms_count": 1,
                "survives_2000ms_count": 1,
            },
        )
        text = self._run(["audit-leaderboard", "--limit", "3", "--with-copy-decay", "--text"])
        self.assertEqual(text.count("Copy-Latency & Post-Fee Survival (100ms / 500ms / 2s)"), 3)
        self.assertIn("Copy-decay summary:", text)

    def test_probe_book_text_mode(self) -> None:
        text = self._run(["probe-book", "--token-id", "12345", "--text"])
        self.assertIn("market=stub-market", text)
        self.assertIn("$500: VWAP 0.5", text)
        self.assertIn("$2,000: VWAP 0.5", text)

    def test_invalid_flags_rejected(self) -> None:
        self._assert_argparse_error(
            ["audit-wallet", "--wallet", self.WALLET, "--with-copy-decay", "--copy-slippage-bps", "-5"]
        )
        self._assert_argparse_error(
            ["audit-wallet", "--wallet", self.WALLET, "--copy-slippage-bps", "nan"]
        )
        self._assert_argparse_error(["audit-wallet", "--wallet", self.WALLET, "--json", "--text"])
        self._assert_argparse_error(["probe-book", "--token-id", "1", "--with-copy-decay"])


if __name__ == "__main__":
    unittest.main()
