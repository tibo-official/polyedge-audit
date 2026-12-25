"""CLOB L2 orderbook normalization, VWAP slippage, and CLOB V2 taker fee calculation."""

from __future__ import annotations

import math
import re
from typing import Any

from .models import (
    FeeCalculation,
    MarketFeeMetadata,
    OrderBookLevel,
    OrderBookSnapshot,
    VwapExecutionResult,
)

_HIGH_FEE_SPORTS_LEAGUES: frozenset[str] = frozenset({"nfl", "nba", "mlb", "nhl", "ucl", "ufc"})
_HIGH_FEE_SPORTS_TERMS: frozenset[str] = frozenset({"sport", "sports", "soccer", "football", "tennis"})
_HIGH_FEE_FINANCE_TECH: frozenset[str] = frozenset(
    {"finance", "financial", "stock", "stocks", "earnings", "tech", "technology", "ai"}
)
_HIGH_FEE_ELECTIONS: frozenset[str] = frozenset(
    {"election", "elections", "presidential", "nomination", "senate", "governor"}
)
_HIGH_FEE_SHORT_HORIZON: frozenset[str] = frozenset({"5m", "15m"})

HIGH_FEE_EXACT_TOKENS: frozenset[str] = (
    _HIGH_FEE_SPORTS_LEAGUES
    | _HIGH_FEE_SPORTS_TERMS
    | _HIGH_FEE_FINANCE_TECH
    | _HIGH_FEE_ELECTIONS
    | _HIGH_FEE_SHORT_HORIZON
)

_ZERO_FEE_GEOPOLITICS: frozenset[str] = frozenset(
    {"geopolitic", "geopolitics", "geopolitical", "ceasefire", "nato", "nuclear"}
)
_ZERO_FEE_CONFLICT: frozenset[str] = frozenset(
    {"war", "wars", "strike", "strikes", "invasion", "military"}
)

ZERO_FEE_EXACT_TOKENS: frozenset[str] = _ZERO_FEE_GEOPOLITICS | _ZERO_FEE_CONFLICT

_TOKEN_SPLIT_RE = re.compile(r"[a-z0-9]+")


def _extract_level(raw: Any) -> tuple[float, float] | None:
    if isinstance(raw, dict):
        p_raw = raw.get("price")
        s_raw = raw.get("size")
    elif isinstance(raw, (list, tuple)) and len(raw) >= 2:
        p_raw, s_raw = raw[0], raw[1]
    else:
        return None

    if isinstance(p_raw, bool) or isinstance(s_raw, bool):
        return None
    try:
        price = float(p_raw)
        size = float(s_raw)
    except (TypeError, ValueError):
        return None

    if not (math.isfinite(price) and math.isfinite(size)):
        return None
    rounded_price = round(price, 6)
    if size <= 0.0 or rounded_price <= 0.0 or rounded_price >= 1.0:
        return None
    return (rounded_price, size)


def normalize_clob_book(raw_book: dict[str, Any], token_id: str | None = None) -> OrderBookSnapshot:
    """
    Normalize raw CLOB `/book` JSON into an OrderBookSnapshot with strictly
    ascending asks and strictly descending bids. Zero/invalid sizes are dropped
    and duplicate price ticks are merged.
    """
    if not isinstance(raw_book, dict):
        raise TypeError("raw_book must be a dict returned by CLOB /book")

    resolved_token_id = str(token_id or raw_book.get("asset_id") or raw_book.get("token_id") or "")

    raw_asks = raw_book.get("asks")
    raw_asks_iter = raw_asks if isinstance(raw_asks, (list, tuple)) else ()
    raw_asks_parsed: list[tuple[float, float]] = []
    for item in raw_asks_iter:
        parsed = _extract_level(item)
        if parsed is not None:
            raw_asks_parsed.append(parsed)

    raw_bids = raw_book.get("bids")
    raw_bids_iter = raw_bids if isinstance(raw_bids, (list, tuple)) else ()
    raw_bids_parsed: list[tuple[float, float]] = []
    for item in raw_bids_iter:
        parsed = _extract_level(item)
        if parsed is not None:
            raw_bids_parsed.append(parsed)

    raw_asks_descending_trap = bool(
        len(raw_asks_parsed) > 1 and raw_asks_parsed[0][0] > raw_asks_parsed[-1][0]
    )
    raw_bids_ascending_note = bool(
        len(raw_bids_parsed) > 1 and raw_bids_parsed[0][0] < raw_bids_parsed[-1][0]
    )

    ask_buckets: dict[float, float] = {}
    for p, s in raw_asks_parsed:
        key = round(p, 6)
        ask_buckets[key] = ask_buckets.get(key, 0.0) + s

    bid_buckets: dict[float, float] = {}
    for p, s in raw_bids_parsed:
        key = round(p, 6)
        bid_buckets[key] = bid_buckets.get(key, 0.0) + s

    asks_sorted = tuple(
        OrderBookLevel(price=p, size=s)
        for p, s in sorted(ask_buckets.items(), key=lambda kv: kv[0])
    )
    bids_sorted = tuple(
        OrderBookLevel(price=p, size=s)
        for p, s in sorted(bid_buckets.items(), key=lambda kv: -kv[0])
    )

    best_ask = asks_sorted[0].price if asks_sorted else 0.0
    best_bid = bids_sorted[0].price if bids_sorted else 0.0

    if len(asks_sorted) > 1 and asks_sorted[0].price > asks_sorted[-1].price:
        raise AssertionError("Ask book invariant violated: asks[0] is not best_ask")
    if len(bids_sorted) > 1 and bids_sorted[0].price < bids_sorted[-1].price:
        raise AssertionError("Bid book invariant violated: bids[0] is not best_bid")

    spread_abs = round(best_ask - best_bid, 6) if (best_ask > 0.0 and best_bid > 0.0) else 0.0
    spread_pct = (
        round((best_ask - best_bid) / best_ask * 100.0, 4)
        if (best_ask > 0.0 and best_bid > 0.0)
        else None
    )
    total_ask_depth_usd = round(sum(lvl.notional_usd for lvl in asks_sorted), 4)
    total_bid_depth_usd = round(sum(lvl.notional_usd for lvl in bids_sorted), 4)

    return OrderBookSnapshot(
        token_id=resolved_token_id,
        asks=asks_sorted,
        bids=bids_sorted,
        raw_asks_descending_trap=raw_asks_descending_trap,
        raw_bids_ascending_note=raw_bids_ascending_note,
        best_ask=best_ask,
        best_bid=best_bid,
        spread_abs=spread_abs,
        spread_pct=spread_pct,
        total_ask_depth_usd=total_ask_depth_usd,
        total_bid_depth_usd=total_bid_depth_usd,
    )


def resolve_category_fee_rate(
    category: str | None,
    fee_type: str | None = None,
    market_slug: str | None = None,
) -> float:
    """
    Resolve the CLOB V2 category fee rate when Gamma `feeSchedule.rate` is omitted:
    - 0.05: Sports / Finance / Tech / Elections / short-horizon crypto
    - 0.00: Geopolitics
    - 0.01: Economy / non-election politics / other crypto (default fallback)
    """
    ft = (fee_type or "").strip().lower()
    cat = (category or "").strip().lower()
    slug = (market_slug or "").strip().lower()

    if ft:
        ft_tokens = set(_TOKEN_SPLIT_RE.findall(ft))
        if ft_tokens & ZERO_FEE_EXACT_TOKENS or ft in ("none", "zero", "free"):
            return 0.0
        if ft_tokens & HIGH_FEE_EXACT_TOKENS or "fast" in ft_tokens:
            return 0.05
        if any(k in ft for k in ("politic", "econom", "macro", "crypto")):
            return 0.01

    combined = f"{cat} {slug}"
    tokens = set(_TOKEN_SPLIT_RE.findall(combined))
    if "5m" in tokens or "15m" in tokens or "updown-5m" in combined or "updown-15m" in combined:
        return 0.05
    if tokens & ZERO_FEE_EXACT_TOKENS:
        return 0.0
    if tokens & HIGH_FEE_EXACT_TOKENS:
        return 0.05
    return 0.01


def compute_clob_v2_taker_fee(
    vwap_price: float,
    filled_usd: float,
    meta: MarketFeeMetadata | None = None,
) -> FeeCalculation:
    """
    Compute the CLOB V2 dynamic taker fee:
        fee_fraction_of_notional = feeRate * ((1 - vwap_price) ** exponent)

    The deprecated GET /fee-rate `base_fee` flag is ignored; fees are gated on
    `meta.fees_enabled`.
    """
    effective_meta = meta or MarketFeeMetadata(token_id="")
    if isinstance(vwap_price, bool) or isinstance(filled_usd, bool):
        raise ValueError("vwap_price and filled_usd must be numeric floats, not bool")
    if not (math.isfinite(vwap_price) and math.isfinite(filled_usd)):
        raise ValueError(f"Non-finite vwap_price ({vwap_price!r}) or filled_usd ({filled_usd!r})")

    raw_exp = effective_meta.schedule_exponent
    if isinstance(raw_exp, bool):
        raise ValueError("schedule_exponent cannot be bool")
    exponent = min(16, max(1, int(raw_exp)))

    if not effective_meta.fees_enabled or vwap_price <= 0.0 or filled_usd <= 0.0:
        return FeeCalculation(
            fees_enabled=bool(effective_meta.fees_enabled),
            effective_fee_rate=0.0,
            exponent=exponent,
            reference_price=round(max(0.0, vwap_price), 6),
            taker_fee_pct=0.0,
            taker_fee_bps=0.0,
            taker_fee_usd=0.0,
            fee_source="fees_disabled",
        )

    if effective_meta.schedule_rate is not None:
        if isinstance(effective_meta.schedule_rate, bool):
            raise ValueError("schedule_rate cannot be bool")
        rate = float(effective_meta.schedule_rate)
        if not math.isfinite(rate) or rate < 0.0 or rate > 1.0:
            raise ValueError(
                f"Invalid schedule_rate {rate!r}; expected finite fraction in [0.0, 1.0]"
            )
        source = "gamma_schedule"
    else:
        rate = resolve_category_fee_rate(
            effective_meta.category,
            effective_meta.fee_type,
            effective_meta.market_slug,
        )
        source = "category_fallback"

    clamped_price = min(max(vwap_price, 0.0), 1.0)
    fee_fraction = rate * ((1.0 - clamped_price) ** exponent)
    fee_pct = fee_fraction * 100.0
    fee_bps = fee_fraction * 10_000.0
    fee_usd = filled_usd * fee_fraction

    return FeeCalculation(
        fees_enabled=True,
        effective_fee_rate=round(rate, 6),
        exponent=exponent,
        reference_price=round(clamped_price, 6),
        taker_fee_pct=round(fee_pct, 4),
        taker_fee_bps=round(fee_bps, 2),
        taker_fee_usd=round(fee_usd, 6),
        fee_source=source,
    )


def walk_orderbook_vwap(
    book: OrderBookSnapshot,
    target_usd: float,
    side: str = "BUY",
    whale_fill_price: float | None = None,
    meta: MarketFeeMetadata | None = None,
) -> VwapExecutionResult:
    """
    Sweep normalized L2 book levels for `target_usd` notional and return exact
    VWAP, depth slippage, whale-entry drift, and the CLOB V2 dynamic taker fee.
    """
    if target_usd <= 0.0 or not math.isfinite(target_usd):
        raise ValueError(f"target_usd must be a positive finite number, got {target_usd!r}")

    norm_side = side.strip().upper()
    if norm_side not in ("BUY", "SELL"):
        raise ValueError(f"side must be 'BUY' or 'SELL', got {side!r}")

    levels = book.asks if norm_side == "BUY" else book.bids
    top_price = book.best_ask if norm_side == "BUY" else book.best_bid

    remaining_usd = float(target_usd)
    shares_accum = 0.0
    levels_walked = 0

    for lvl in levels:
        if remaining_usd <= 1e-9:
            break
        level_notional = lvl.price * lvl.size
        take_usd = min(remaining_usd, level_notional)
        shares_accum += take_usd / lvl.price
        remaining_usd -= take_usd
        levels_walked += 1

    filled_usd = target_usd - remaining_usd
    fully_filled = remaining_usd <= 0.01
    vwap_price = (filled_usd / shares_accum) if shares_accum > 0.0 else 0.0

    depth_slippage_pct: float | None = None
    if vwap_price > 0.0 and top_price > 0.0:
        if norm_side == "BUY":
            depth_slippage_pct = ((vwap_price - top_price) / top_price) * 100.0
        else:
            depth_slippage_pct = ((top_price - vwap_price) / top_price) * 100.0

    entry_drift_and_slippage_pct: float | None = None
    if vwap_price > 0.0 and whale_fill_price is not None and whale_fill_price > 0.0:
        if norm_side == "BUY":
            entry_drift_and_slippage_pct = (
                (vwap_price - whale_fill_price) / whale_fill_price
            ) * 100.0
        else:
            entry_drift_and_slippage_pct = (
                (whale_fill_price - vwap_price) / whale_fill_price
            ) * 100.0

    fee_calc = compute_clob_v2_taker_fee(vwap_price=vwap_price, filled_usd=filled_usd, meta=meta)

    total_friction_vs_top = (
        round(depth_slippage_pct + fee_calc.taker_fee_pct, 4)
        if depth_slippage_pct is not None
        else None
    )
    total_friction_vs_whale = (
        round(max(0.0, entry_drift_and_slippage_pct) + fee_calc.taker_fee_pct, 4)
        if entry_drift_and_slippage_pct is not None
        else None
    )

    return VwapExecutionResult(
        side=norm_side,
        target_usd=round(target_usd, 2),
        filled_usd=round(filled_usd, 4),
        unfilled_usd=round(max(0.0, remaining_usd), 4),
        fully_filled=fully_filled,
        shares_executed=round(shares_accum, 6),
        levels_walked=levels_walked,
        top_of_book_price=round(top_price, 6),
        vwap_price=round(vwap_price, 6),
        whale_fill_price=round(whale_fill_price, 6) if whale_fill_price is not None else None,
        depth_slippage_pct=round(depth_slippage_pct, 4) if depth_slippage_pct is not None else None,
        entry_drift_and_slippage_pct=(
            round(entry_drift_and_slippage_pct, 4)
            if entry_drift_and_slippage_pct is not None
            else None
        ),
        fee=fee_calc,
        total_friction_vs_top_pct=total_friction_vs_top,
        total_friction_vs_whale_pct=total_friction_vs_whale,
    )


def evaluate_copy_execution(
    raw_book: dict[str, Any] | OrderBookSnapshot,
    side: str = "BUY",
    whale_fill_price: float | None = None,
    meta: MarketFeeMetadata | None = None,
    notionals_usd: tuple[float, ...] = (500.0, 2000.0),
) -> tuple[OrderBookSnapshot, dict[float, VwapExecutionResult]]:
    """
    Normalize a raw CLOB `/book` payload once, then evaluate multiple target
    notionals ($500 and $2,000 by default).
    """
    snapshot = (
        raw_book
        if isinstance(raw_book, OrderBookSnapshot)
        else normalize_clob_book(raw_book, token_id=meta.token_id if meta else None)
    )
    results = {
        float(notional): walk_orderbook_vwap(
            book=snapshot,
            target_usd=float(notional),
            side=side,
            whale_fill_price=whale_fill_price,
            meta=meta,
        )
        for notional in notionals_usd
    }
    return snapshot, results
