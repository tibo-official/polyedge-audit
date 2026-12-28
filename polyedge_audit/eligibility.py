"""Wallet copy-eligibility and directional edge scoring for Polymarket activity data."""

from __future__ import annotations

import datetime as dt
import math
import statistics
import sys
from dataclasses import dataclass
from typing import Any

from .models import WalletEligibilityReport

REWARD_EVENT_TYPES: frozenset[str] = frozenset(
    {
        "REWARD",
        "MAKER_REBATE",
        "TAKER_REBATE",
        "YIELD",
        "REFERRAL_REWARD",
    }
)


_SLOTS: dict[str, bool] = {"slots": True} if sys.version_info >= (3, 10) else {}


@dataclass(frozen=True, **_SLOTS)
class EligibilityThresholds:
    max_arb_noise_ratio: float = 0.10
    max_two_sided_condition_ratio: float = 0.25
    min_median_hold_seconds: float = 180.0
    mm_flip_window_seconds: float = 14_400.0
    min_directional_trades: int = 5
    min_closed_positions_for_estimate: int = 10
    min_historical_edge_pct: float = 0.5


def _pick(obj: dict[str, Any], *keys: str) -> Any:
    if not isinstance(obj, dict):
        return None
    for k in keys:
        val = obj.get(k)
        if val not in (None, ""):
            return val
    return None


def _safe_float(val: Any, default: float = 0.0) -> float:
    if val is None or val == "" or isinstance(val, bool):
        return default
    try:
        f = float(val)
    except (TypeError, ValueError):
        return default
    return f if math.isfinite(f) else default


def _to_epoch_seconds(val: Any) -> float | None:
    if val is None or val == "" or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        f = float(val)
        if not math.isfinite(f) or f <= 0.0:
            return None
        return f / 1000.0 if f > 1e12 else f
    s = str(val).strip()
    if not s:
        return None
    try:
        f = float(s)
        if not math.isfinite(f) or f <= 0.0:
            return None
        return f / 1000.0 if f > 1e12 else f
    except ValueError:
        pass
    try:
        ts = dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
        return ts if (math.isfinite(ts) and ts > 0.0) else None
    except ValueError:
        return None


def extract_v2_rows(payload: Any) -> list[dict[str, Any]]:
    """Unwrap a Data API v2 `{"data": [...]}` envelope or a legacy list."""
    if isinstance(payload, list):
        return [r for r in payload if isinstance(r, dict)]
    if isinstance(payload, dict):
        data = payload.get("data")
        if isinstance(data, list):
            return [r for r in data if isinstance(r, dict)]
    return []


def score_wallet_eligibility(
    wallet: str,
    activity_payload: Any,
    leaderboard_row: dict[str, Any] | None = None,
    thresholds: EligibilityThresholds | None = None,
) -> WalletEligibilityReport:
    """
    Audit a wallet's activity history and optional leaderboard row to separate
    directional traders from SPLIT/MERGE/CONVERSION arbitrageurs, two-sided
    market makers, and sub-180s high-frequency scalpers.
    """
    cfg = thresholds or EligibilityThresholds()
    rows = extract_v2_rows(activity_payload)
    lb = leaderboard_row if isinstance(leaderboard_row, dict) else {}

    norm_wallet = str(
        wallet
        or _pick(lb, "user_id", "proxy_wallet", "proxyWallet", "user")
        or ""
    ).strip().lower()

    user_name = _pick(lb, "user_name", "userName", "pseudonym", "name")
    rank_raw = _pick(lb, "rank", "rank_pnl", "rankPnl")
    rank = (
        int(rank_raw)
        if rank_raw is not None
        and not isinstance(rank_raw, bool)
        and str(rank_raw).isdigit()
        else None
    )
    reported_pnl = _safe_float(_pick(lb, "pnl", "profit"), 0.0)

    total_events = len(rows)
    trade_events = 0
    split_events = 0
    merge_events = 0
    conversion_events = 0
    redeem_events = 0
    reward_events = 0
    other_events = 0

    conditions: dict[str, dict[str, Any]] = {}

    for row in rows:
        ev_type = str(_pick(row, "type", "action") or "UNKNOWN").strip().upper()
        ts = _to_epoch_seconds(_pick(row, "timestamp", "created_at", "createdAt"))
        cid = str(_pick(row, "condition_id", "conditionId") or "").strip()

        if ev_type == "TRADE":
            trade_events += 1
        elif ev_type == "SPLIT":
            split_events += 1
        elif ev_type == "MERGE":
            merge_events += 1
        elif ev_type == "CONVERSION":
            conversion_events += 1
        elif ev_type == "REDEEM":
            redeem_events += 1
        elif ev_type in REWARD_EVENT_TYPES:
            reward_events += 1
            continue
        else:
            other_events += 1

        if not cid:
            continue

        c = conditions.setdefault(
            cid,
            {
                "tokens": set(),
                "sides_missing_ts": set(),
                "buy_ts": [],
                "sell_ts": [],
                "redeem_ts": [],
                "redeem_count": 0,
                "buy_usd": 0.0,
                "buy_shares": 0.0,
                "sell_usd": 0.0,
                "sell_shares": 0.0,
                "redeem_usd": 0.0,
                "entry_prices": [],
            },
        )

        if ev_type == "TRADE":
            side = str(_pick(row, "side") or "").strip().upper()
            tok = str(_pick(row, "token_id", "asset", "tokenId") or "").strip()
            if tok:
                c["tokens"].add(tok)
            size = _safe_float(_pick(row, "size", "shares"), 0.0)
            price = _safe_float(_pick(row, "price"), 0.0)
            raw_usdc = _pick(row, "usdc_size", "usdcSize")
            usdc_size = (
                _safe_float(raw_usdc, size * price)
                if raw_usdc not in (None, "")
                else (size * price)
            )

            if side == "BUY":
                if ts is not None:
                    c["buy_ts"].append(ts)
                else:
                    c["sides_missing_ts"].add("BUY")
                c["buy_usd"] += max(0.0, usdc_size)
                c["buy_shares"] += max(0.0, size)
                if 0.0 < price < 1.0:
                    c["entry_prices"].append(price)
            elif side == "SELL":
                if ts is not None:
                    c["sell_ts"].append(ts)
                else:
                    c["sides_missing_ts"].add("SELL")
                c["sell_usd"] += max(0.0, usdc_size)
                c["sell_shares"] += max(0.0, size)
        elif ev_type == "REDEEM":
            c["redeem_count"] += 1
            if ts is not None:
                c["redeem_ts"].append(ts)
            redeem_val = _safe_float(
                _pick(row, "usdc_size", "usdcSize", "size", "amount"), 0.0
            )
            c["redeem_usd"] += max(0.0, redeem_val)

    trading_activity_events = total_events - reward_events
    arb_noise_events = split_events + merge_events + conversion_events
    arb_noise_ratio = (
        (arb_noise_events / trading_activity_events)
        if trading_activity_events > 0
        else 0.0
    )

    traded_conds = {
        cid: c
        for cid, c in conditions.items()
        if c["buy_ts"] or c["sell_ts"] or c["sides_missing_ts"]
    }
    unique_traded_conditions = len(traded_conds)
    two_sided_conditions = 0
    hold_durations: list[float] = []
    condition_rois: list[float] = []
    winning_conditions = 0
    resolved_conditions = 0

    for c in traded_conds.values():
        multi_token = len(c["tokens"]) > 1
        has_buy = bool(c["buy_ts"]) or ("BUY" in c["sides_missing_ts"])
        has_sell = bool(c["sell_ts"]) or ("SELL" in c["sides_missing_ts"])

        min_turnaround: float | None = None
        if c["buy_ts"] and c["sell_ts"]:
            b_sorted = sorted(c["buy_ts"])
            s_sorted = sorted(c["sell_ts"])
            i, j = 0, 0
            best_gap = float("inf")
            while i < len(b_sorted) and j < len(s_sorted):
                gap = abs(s_sorted[j] - b_sorted[i])
                if gap < best_gap:
                    best_gap = gap
                if b_sorted[i] < s_sorted[j]:
                    i += 1
                else:
                    j += 1
            min_turnaround = best_gap
            hold_durations.append(abs(s_sorted[0] - b_sorted[0]))
        elif c["buy_ts"] and c["redeem_ts"]:
            first_buy = min(c["buy_ts"])
            last_redeem = max(c["redeem_ts"])
            if last_redeem >= first_buy:
                hold_durations.append(last_redeem - first_buy)

        is_mm_churn = False
        if multi_token:
            is_mm_churn = True
        elif has_buy and has_sell:
            if min_turnaround is None or min_turnaround <= cfg.mm_flip_window_seconds:
                is_mm_churn = True

        if is_mm_churn:
            two_sided_conditions += 1

        if (
            not is_mm_churn
            and c["buy_usd"] > 1.0
            and (c["sell_usd"] > 0.0 or c["redeem_usd"] > 0.0 or c["redeem_count"] > 0)
        ):
            realized_out = c["sell_usd"] + c["redeem_usd"]
            closed_fraction = 1.0
            if (
                c["redeem_count"] == 0
                and c["buy_shares"] > 0.0
                and c["sell_shares"] > 0.0
            ):
                closed_fraction = min(1.0, c["sell_shares"] / c["buy_shares"])
            cost_basis = c["buy_usd"] * closed_fraction
            if cost_basis > 1.0:
                roi_pct = ((realized_out - cost_basis) / cost_basis) * 100.0
                clamped_roi = max(-50.0, min(60.0, roi_pct))
                condition_rois.append(clamped_roi)
                resolved_conditions += 1
                if roi_pct > 0.0:
                    winning_conditions += 1

    two_sided_ratio = (
        two_sided_conditions / unique_traded_conditions
        if unique_traded_conditions > 0
        else 0.0
    )
    median_hold_sec = (
        round(float(statistics.median(hold_durations)), 2)
        if hold_durations
        else None
    )

    closed_positions_n = resolved_conditions
    min_closed = max(1, cfg.min_closed_positions_for_estimate)
    if closed_positions_n >= min_closed and len(condition_rois) == closed_positions_n:
        raw_mean_edge = statistics.mean(condition_rois)
        shrunk_edge = raw_mean_edge * (closed_positions_n / (closed_positions_n + 3.0))
        raw_win_rate = winning_conditions / closed_positions_n
        if math.isfinite(shrunk_edge) and math.isfinite(raw_win_rate):
            edge_capped = shrunk_edge < -25.0 or shrunk_edge > 25.0
            historical_edge_pct: float | None = round(max(-25.0, min(25.0, shrunk_edge)), 3)
            estimated_win_rate: float | None = round(max(0.0, min(1.0, raw_win_rate)), 4)
            estimate_status = "observed"
            edge_source = "closed_conditions"
        else:
            edge_capped = False
            historical_edge_pct = None
            estimated_win_rate = None
            estimate_status = "insufficient_sample"
            edge_source = "none"
    else:
        edge_capped = False
        historical_edge_pct = None
        estimated_win_rate = None
        estimate_status = "insufficient_sample"
        edge_source = "none"

    reasons: list[str] = []
    if total_events == 0:
        reasons.append("NO_ACTIVITY_EVENTS")
    if trade_events < cfg.min_directional_trades:
        reasons.append(
            f"INSUFFICIENT_DIRECTIONAL_TRADES ({trade_events} < {cfg.min_directional_trades})"
        )
    if arb_noise_ratio > cfg.max_arb_noise_ratio:
        reasons.append(
            f"ARB_SPLIT_MERGE_CONVERSION_NOISE ({arb_noise_ratio:.1%} > {cfg.max_arb_noise_ratio:.1%})"
        )
    if unique_traded_conditions > 0 and two_sided_ratio >= cfg.max_two_sided_condition_ratio:
        reasons.append(
            f"TWO_SIDED_MARKET_MAKER ({two_sided_ratio:.1%} >= {cfg.max_two_sided_condition_ratio:.1%})"
        )
    if median_hold_sec is not None and median_hold_sec < cfg.min_median_hold_seconds:
        reasons.append(
            f"HFT_SCALPER_HOLD_UNDER_180S ({median_hold_sec:.1f}s < {cfg.min_median_hold_seconds:.1f}s)"
        )
    if historical_edge_pct is None:
        reasons.append(
            f"INSUFFICIENT_CLOSED_POSITIONS_FOR_EDGE ({closed_positions_n} < {min_closed})"
        )
    elif historical_edge_pct < cfg.min_historical_edge_pct:
        reasons.append(
            f"INSUFFICIENT_HISTORICAL_EDGE ({historical_edge_pct:.2f}% < {cfg.min_historical_edge_pct:.2f}%)"
        )

    return WalletEligibilityReport(
        wallet=norm_wallet,
        user_name=str(user_name) if user_name else None,
        leaderboard_rank=rank,
        reported_pnl_usd=round(reported_pnl, 2),
        total_events=total_events,
        directional_trade_events=trade_events,
        split_events=split_events,
        merge_events=merge_events,
        conversion_events=conversion_events,
        redeem_events=redeem_events,
        reward_events=reward_events,
        other_events=other_events,
        arb_noise_events=arb_noise_events,
        arb_noise_ratio=round(arb_noise_ratio, 4),
        unique_traded_conditions=unique_traded_conditions,
        two_sided_conditions=two_sided_conditions,
        two_sided_condition_ratio=round(two_sided_ratio, 4),
        closed_positions_n=closed_positions_n,
        median_hold_seconds=median_hold_sec,
        estimate_status=estimate_status,
        estimated_directional_win_rate=estimated_win_rate,
        historical_directional_edge_pct=historical_edge_pct,
        edge_capped=edge_capped,
        edge_source=edge_source,
        copy_eligible=(len(reasons) == 0),
        disqualification_reasons=tuple(reasons),
    )
