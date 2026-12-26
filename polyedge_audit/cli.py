"""Read-only CLI for Polymarket wallet eligibility, leaderboard, and orderbook audits."""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from typing import Any, Dict, List, Optional

from . import __version__
from .client import VALID_SORT_BY, VALID_TIME_PERIODS, PolymarketAuditClient
from .eligibility import score_wallet_eligibility
from .latency_decay import compute_copy_decay
from .orderbook import evaluate_copy_execution

COPY_DECAY_BLOCK_TITLE = "Copy-Latency & Post-Fee Survival (100ms / 500ms / 2s)"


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


def _parse_slippage_bps(value: str) -> float:
    try:
        bps = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"invalid bps value: {value!r}") from exc
    if not math.isfinite(bps) or bps < 0.0:
        raise argparse.ArgumentTypeError(f"bps must be a finite number >= 0, got {value!r}")
    return bps


def _output_parent() -> argparse.ArgumentParser:
    parent = argparse.ArgumentParser(add_help=False)
    fmt = parent.add_mutually_exclusive_group()
    fmt.add_argument(
        "--json",
        dest="output_format",
        action="store_const",
        const="json",
        help="Print machine-readable JSON (default)",
    )
    fmt.add_argument(
        "--text",
        dest="output_format",
        action="store_const",
        const="text",
        help="Print a human-readable summary instead of JSON",
    )
    parent.set_defaults(output_format="json")
    return parent


def _copy_decay_parent() -> argparse.ArgumentParser:
    parent = argparse.ArgumentParser(add_help=False)
    parent.add_argument(
        "--with-copy-decay",
        action="store_true",
        help=(
            "Attach post-fee net edge, maker-rebate dependency, and 100ms/500ms/2s "
            "follower copy-latency decay metrics (\"copy_decay\")"
        ),
    )
    parent.add_argument(
        "--copy-slippage-bps",
        type=_parse_slippage_bps,
        default=None,
        help=(
            "Optional orderbook depth slippage in bps (e.g. from probe-book "
            "depth_slippage_pct * 100) applied to every simulated copy entry"
        ),
    )
    return parent


def build_parser() -> argparse.ArgumentParser:
    output_parent = _output_parent()
    decay_parent = _copy_decay_parent()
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

    p_wallet = sub.add_parser(
        "audit-wallet",
        help="Audit one wallet via Data API v2 activity",
        parents=[output_parent, decay_parent],
    )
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

    p_lb = sub.add_parser(
        "audit-leaderboard",
        help="Audit Top-N leaderboard wallets across Data API v2 boards",
        parents=[output_parent, decay_parent],
    )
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
        "probe-book",
        help="Walk live CLOB L2 /book for $500 & $2,000 VWAP and fees",
        parents=[output_parent],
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
    result: Dict[str, Any] = {
        "sampled_at_utc": _utc_now(),
        "time_period": args.time_period,
        "http_latency_ms": round(activity_ms + lb_ms, 2),
        "activity_http_ms": activity_ms,
        "leaderboard_http_ms": lb_ms,
        "leaderboard_lookup_status": lb_status,
        "report": report_dict,
    }
    if getattr(args, "with_copy_decay", False):
        result["copy_decay"] = _copy_decay_dict(activity, args)
    return result


def _copy_decay_dict(activity: Any, args: argparse.Namespace) -> Dict[str, Any]:
    return compute_copy_decay(
        activity, orderbook_slippage_bps=getattr(args, "copy_slippage_bps", None)
    ).to_dict()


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
    with_decay = bool(getattr(args, "with_copy_decay", False))
    reports: List[Dict[str, Any]] = []
    for row in lb_rows[: args.limit]:
        wallet = _pick_wallet(row)
        if not wallet:
            continue
        activity, _ = client.fetch_wallet_activity(
            wallet, limit=args.activity_limit, max_pages=args.max_pages
        )
        report = score_wallet_eligibility(wallet, activity, leaderboard_row=row).to_dict()
        if with_decay:
            report["copy_decay"] = _copy_decay_dict(activity, args)
        reports.append(report)
    if args.anonymize_handles:
        _anonymize_reports_in_rank_order(reports)
    eligible = sum(1 for report in reports if report["copy_eligible"])
    result: Dict[str, Any] = {
        "sampled_at_utc": _utc_now(),
        "time_period": args.time_period,
        "sort_by": args.sort_by,
        "leaderboard_http_ms": lb_ms,
        "audited_count": len(reports),
        "copy_eligible_count": eligible,
        "disqualified_count": len(reports) - eligible,
        "reports": reports,
    }
    if with_decay:
        decays = [report["copy_decay"] for report in reports]
        result["copy_decay_summary"] = {
            "fee_illusion_count": sum(1 for d in decays if d["fee_illusion_flag"]),
            "maker_rebate_dependent_count": sum(1 for d in decays if d["maker_rebate_dependent"]),
            "survives_500ms_count": sum(1 for d in decays if d["copy_decay_curve"]["survives_500ms"]),
            "survives_2000ms_count": sum(1 for d in decays if d["copy_decay_curve"]["survives_2000ms"]),
        }
    return result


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

    if getattr(args, "output_format", "json") == "text":
        print(render_text(args.cmd, result))
    else:
        print(json.dumps(result, indent=2, allow_nan=False))
    return 0


# --------------------------------------------------------------------------- #
# Human-readable rendering (--text)
# --------------------------------------------------------------------------- #


def _usd(value: Any) -> str:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return "n/a"
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f}"


def _pct(value: Any) -> str:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return "n/a"
    return f"{value:+.2f}%"


def _yes_no(flag: Any) -> str:
    return "YES" if flag else "no"


def render_copy_decay_block(decay: Dict[str, Any], indent: str = "") -> List[str]:
    """Render a ``copy_decay`` dict as the crisp human-readable survival block."""
    curve = decay.get("copy_decay_curve", {})
    half_life = curve.get("edge_half_life_ms")
    half_life_txt = (
        "not reached (no decay or > 1h search window)" if half_life is None else f"{half_life:,} ms"
    )
    dependent = decay.get("maker_rebate_dependent")
    profile = "maker-rebate dependent" if dependent else "directional taker"
    lines = [
        f"{indent}{COPY_DECAY_BLOCK_TITLE}",
        f"{indent}  Sample:                  {decay.get('sample_status')} "
        f"({decay.get('closed_conditions_n')} closed / {decay.get('open_conditions_n')} open / "
        f"{decay.get('excluded_arb_conditions_n')} arb-excluded conditions)",
        f"{indent}  Headline pre-fee PnL:    {_usd(decay.get('headline_pre_fee_pnl_usd'))} "
        f"(ROI {_pct(decay.get('pre_fee_roi_pct'))})",
        f"{indent}  Fee drag:                {_usd(decay.get('fee_drag_usd'))}",
        f"{indent}  Post-fee net PnL:        {_usd(decay.get('post_fee_net_pnl_usd'))} "
        f"(ROI {_pct(decay.get('post_fee_roi_pct'))})",
        f"{indent}  Fee illusion:            {_yes_no(decay.get('fee_illusion_flag'))}",
        f"{indent}  Maker-rebate dependency: {decay.get('maker_rebate_dependency_score', 0.0):.4f} "
        f"({profile}; rebates {_usd(decay.get('maker_rebate_usd'))})",
        f"{indent}  Copy PnL 0ms (taker):    {_usd(curve.get('copy_pnl_0ms_usd'))}",
        f"{indent}  Copy PnL 100ms:          {_usd(curve.get('copy_pnl_100ms_usd'))}",
        f"{indent}  Copy PnL 500ms:          {_usd(curve.get('copy_pnl_500ms_usd'))}",
        f"{indent}  Copy PnL 2s:             {_usd(curve.get('copy_pnl_2000ms_usd'))}",
        f"{indent}  Edge half-life:          {half_life_txt}",
        f"{indent}  Survives 500ms / 2s:     {_yes_no(curve.get('survives_500ms'))} / "
        f"{_yes_no(curve.get('survives_2000ms'))}",
        f"{indent}  Drift model:             {decay.get('drift_bps_per_sqrt_second')} bps/sqrt(s) "
        f"[{decay.get('drift_source')}, n={decay.get('drift_pairs_n')}] + "
        f"{decay.get('orderbook_slippage_bps')} bps book slippage",
    ]
    return lines


def _render_wallet_report(report: Dict[str, Any], indent: str = "") -> List[str]:
    lines = [
        f"{indent}Wallet:        {report.get('wallet')}"
        f"  (name: {report.get('user_name') or 'n/a'}, rank: {report.get('leaderboard_rank') or 'n/a'})",
        f"{indent}Copy-eligible: {'YES' if report.get('copy_eligible') else 'NO'}",
    ]
    for reason in report.get("disqualification_reasons", []):
        lines.append(f"{indent}  - {reason}")
    lines.append(
        f"{indent}Events:        {report.get('total_events')} total | "
        f"TRADE {report.get('directional_trade_events')} | "
        f"SPLIT/MERGE/CONV {report.get('split_events')}/{report.get('merge_events')}/"
        f"{report.get('conversion_events')} | rewards {report.get('reward_events')}"
    )
    edge = report.get("historical_directional_edge_pct")
    lines.append(
        f"{indent}Edge:          {'n/a' if edge is None else f'{edge:+.3f}%'} "
        f"({report.get('estimate_status')}, closed_positions_n={report.get('closed_positions_n')})"
    )
    return lines


def render_text(cmd: str, result: Dict[str, Any]) -> str:
    """Human-readable rendering of a CLI result dict."""
    lines: List[str] = [f"polyedge-audit {cmd} @ {result.get('sampled_at_utc')}"]
    if cmd == "audit-wallet":
        lines.append(
            f"time_period={result.get('time_period')} | leaderboard={result.get('leaderboard_lookup_status')} "
            f"| http {result.get('http_latency_ms')} ms"
        )
        lines.extend(_render_wallet_report(result.get("report", {})))
        if "copy_decay" in result:
            lines.append("")
            lines.extend(render_copy_decay_block(result["copy_decay"]))
    elif cmd == "audit-leaderboard":
        lines.append(
            f"time_period={result.get('time_period')} | sort_by={result.get('sort_by')} | "
            f"audited {result.get('audited_count')} | copy-eligible {result.get('copy_eligible_count')} | "
            f"disqualified {result.get('disqualified_count')}"
        )
        for report in result.get("reports", []):
            lines.append("")
            lines.extend(_render_wallet_report(report))
            if "copy_decay" in report:
                lines.extend(render_copy_decay_block(report["copy_decay"], indent="  "))
        summary = result.get("copy_decay_summary")
        if summary:
            lines.append("")
            lines.append(
                f"Copy-decay summary: fee illusion {summary['fee_illusion_count']} | "
                f"rebate-dependent {summary['maker_rebate_dependent_count']} | "
                f"survive 500ms {summary['survives_500ms_count']} | "
                f"survive 2s {summary['survives_2000ms_count']}"
            )
    elif cmd == "probe-book":
        book = result.get("book", {})
        lines.append(
            f"market={result.get('market_slug')} | best bid/ask {book.get('best_bid')} / {book.get('best_ask')}"
        )
        for key in ("vwap_500", "vwap_2000"):
            vwap = result.get(key, {})
            fee = vwap.get("fee", {})
            lines.append(
                f"  ${vwap.get('target_usd', 0):,.0f}: VWAP {vwap.get('vwap_price')} | "
                f"depth slippage {vwap.get('depth_slippage_pct')}% | taker fee {fee.get('taker_fee_pct')}% | "
                f"total vs top {vwap.get('total_friction_vs_top_pct')}%"
            )
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())
