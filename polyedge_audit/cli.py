"""Read-only CLI for Polymarket wallet eligibility, leaderboard, and orderbook audits."""

from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Any, Dict, List, Optional

from . import __version__
from .client import VALID_SORT_BY, VALID_TIME_PERIODS, PolymarketAuditClient
from .eligibility import score_wallet_eligibility
from .orderbook import evaluate_copy_execution


def _utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _pick_wallet(row: Dict[str, Any]) -> str:
    for key in ("user_id", "proxy_wallet", "proxyWallet", "user"):
        value = row.get(key)
        if value:
            return str(value).strip().lower()
    return ""


def _parse_time_period(value: str) -> str:
    return value.strip().lower()


def _parse_sort_by(value: str) -> str:
    norm = value.strip().upper()
    if norm == "VOL":
        return "VOLUME"
    return norm


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="polyedge-audit",
        description=(
            "Read-only Polymarket auditor: wallet copy-eligibility screening, "
            "leaderboard arbitration/market-maker noise filtering, and CLOB L2 "
            "$500/$2,000 VWAP slippage plus CLOB V2 dynamic taker fees."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_wallet = sub.add_parser("audit-wallet", help="Audit one wallet via Data API v2 activity")
    p_wallet.add_argument("--wallet", required=True, help="0x wallet address")
    p_wallet.add_argument("--limit", type=int, default=100, help="Activity sample size")
    p_wallet.add_argument(
        "--time-period",
        type=_parse_time_period,
        default="month",
        choices=list(VALID_TIME_PERIODS),
        help="Leaderboard time period window",
    )
    p_wallet.add_argument(
        "--max-pages",
        type=int,
        default=10,
        help="Maximum Data API v2 cursor pages to fetch",
    )
    p_wallet.add_argument(
        "--anonymize-handles",
        action="store_true",
        help="Replace user_name with anonymized trader_001 label",
    )

    p_lb = sub.add_parser("audit-leaderboard", help="Audit Top-N leaderboard wallets across Data API v2 boards")
    p_lb.add_argument("--limit", type=int, default=5, help="Number of top wallets to audit")
    p_lb.add_argument(
        "--activity-limit",
        type=int,
        default=100,
        help="Activity events fetched per wallet",
    )
    p_lb.add_argument(
        "--time-period",
        type=_parse_time_period,
        default="month",
        choices=list(VALID_TIME_PERIODS),
        help="Leaderboard time period window",
    )
    p_lb.add_argument(
        "--sort-by",
        type=_parse_sort_by,
        default="PNL",
        choices=list(VALID_SORT_BY),
        help="Leaderboard sort metric (PNL or VOLUME; VOL alias normalized to VOLUME)",
    )
    p_lb.add_argument(
        "--max-pages",
        type=int,
        default=10,
        help="Maximum Data API v2 cursor pages to fetch per endpoint",
    )
    p_lb.add_argument(
        "--anonymize-handles",
        action="store_true",
        help="Replace user_name values with trader_001, trader_002, ... in rank order",
    )

    p_book = sub.add_parser(
        "probe-book", help="Walk live CLOB L2 /book for $500 & $2,000 VWAP and fees"
    )
    p_book.add_argument("--token-id", required=True, help="Outcome token decimal ID")
    p_book.add_argument("--side", default="BUY", choices=["BUY", "SELL"])
    p_book.add_argument("--whale-price", type=float, default=None)

    return parser


def _run_audit_wallet(args: argparse.Namespace, client: PolymarketAuditClient) -> Dict[str, Any]:
    activity, activity_ms = client.fetch_wallet_activity(
        args.wallet, limit=args.limit, max_pages=args.max_pages
    )
    try:
        leaderboard_row, lb_ms = client.fetch_wallet_leaderboard(
            args.wallet, time_period=args.time_period
        )
        lb_status = "ok" if leaderboard_row is not None else "not_found"
    except Exception:
        leaderboard_row, lb_ms, lb_status = None, 0.0, "error"
    report_dict = score_wallet_eligibility(
        args.wallet, activity, leaderboard_row=leaderboard_row
    ).to_dict()
    if args.anonymize_handles:
        report_dict["user_name"] = "trader_001"
    return {
        "sampled_at_utc": _utc_now(),
        "time_period": args.time_period,
        "http_latency_ms": round(activity_ms + lb_ms, 2),
        "activity_http_ms": activity_ms,
        "leaderboard_http_ms": lb_ms,
        "leaderboard_lookup_status": lb_status,
        "report": report_dict,
    }


def _anonymize_reports_in_rank_order(reports: List[Dict[str, Any]]) -> None:
    ordered_indices = sorted(
        range(len(reports)),
        key=lambda idx: (
            reports[idx]["leaderboard_rank"]
            if isinstance(reports[idx].get("leaderboard_rank"), int)
            else sys.maxsize,
            idx,
        ),
    )
    for seq, idx in enumerate(ordered_indices, start=1):
        reports[idx]["user_name"] = f"trader_{seq:03d}"


def _run_audit_leaderboard(
    args: argparse.Namespace, client: PolymarketAuditClient
) -> Dict[str, Any]:
    lb_rows, lb_ms = client.fetch_leaderboard(
        time_period=args.time_period,
        sort_by=args.sort_by,
        limit=args.limit,
        max_pages=args.max_pages,
    )
    reports: List[Dict[str, Any]] = []
    for row in lb_rows[: args.limit]:
        wallet = _pick_wallet(row)
        if not wallet:
            continue
        activity, _ = client.fetch_wallet_activity(
            wallet, limit=args.activity_limit, max_pages=args.max_pages
        )
        reports.append(
            score_wallet_eligibility(wallet, activity, leaderboard_row=row).to_dict()
        )
    if args.anonymize_handles:
        _anonymize_reports_in_rank_order(reports)
    eligible = sum(1 for report in reports if report["copy_eligible"])
    return {
        "sampled_at_utc": _utc_now(),
        "time_period": args.time_period,
        "sort_by": args.sort_by,
        "leaderboard_http_ms": lb_ms,
        "audited_count": len(reports),
        "copy_eligible_count": eligible,
        "disqualified_count": len(reports) - eligible,
        "reports": reports,
    }


def _run_probe_book(args: argparse.Namespace, client: PolymarketAuditClient) -> Dict[str, Any]:
    snapshot, book_ms = client.fetch_clob_book(args.token_id)
    meta, gamma_ms = client.fetch_market_fee_metadata(args.token_id)
    _, exec_map = evaluate_copy_execution(
        raw_book=snapshot,
        side=args.side,
        whale_fill_price=args.whale_price,
        meta=meta,
        notionals_usd=(500.0, 2000.0),
    )
    return {
        "sampled_at_utc": _utc_now(),
        "clob_latency_ms": book_ms,
        "gamma_latency_ms": gamma_ms,
        "market_slug": meta.market_slug,
        "token_id": args.token_id,
        "book": snapshot.to_dict(),
        "vwap_500": exec_map[500.0].to_dict(),
        "vwap_2000": exec_map[2000.0].to_dict(),
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    client = PolymarketAuditClient()

    if args.cmd == "audit-wallet":
        result = _run_audit_wallet(args, client)
    elif args.cmd == "audit-leaderboard":
        result = _run_audit_leaderboard(args, client)
    elif args.cmd == "probe-book":
        result = _run_probe_book(args, client)
    else:
        parser.error(f"Unknown command: {args.cmd}")
        return 2

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
