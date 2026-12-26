"""Post-fee net edge, maker-rebate dependency, and copy-latency decay metrics.

Pure Python 3.9+ standard library. All money math runs on ``decimal.Decimal``
inside a fixed local context (precision 34, ROUND_HALF_EVEN) so results are
bit-for-bit deterministic across interpreters; outputs are quantized before
being converted to JSON-safe floats (never NaN / Infinity).

Model summary (see README "Copy-latency decay" for the long form):

* **Realized basis.** Only *closed* conditions (a BUY followed by a SELL,
  REDEEM, or both) are scored. Open positions are counted but never marked to
  market. Conditions touched by SPLIT / MERGE / CONVERSION are excluded from the
  PnL basis (their share accounting is not a directional copy).
* **Fee drag.** Each TRADE pays the CLOB V2 taker fee
  ``rate * (1 - price) ** exponent`` on its notional unless the event is
  explicitly labelled MAKER. ``rate`` comes from an explicit per-event
  ``fee_rate``, else ``CopyDecayConfig.fee_rate``, else the category fallback
  in :func:`polyedge_audit.orderbook.resolve_category_fee_rate`.
* **Headline vs post-fee.** ``headline = realized trading PnL + reward income``
  (pre-fee). ``post_fee_net = headline - fee_drag``. A positive headline that is
  ``<= 0`` after fees raises ``fee_illusion_flag``.
* **Copy decay.** A follower replicates every closed BUY share count, always as
  a taker, entering ``delay_ms`` later at
  ``price * (1 + (orderbook_slippage_bps + k * sqrt(delay_ms / 1000)) / 10_000)``
  (capped at ``max_copy_price`` but never below the whale price). ``k``
  (bps per sqrt-second) is the median positive same-token BUY refill drift the
  wallet itself left in the tape, or a documented prior when fewer than
  ``min_drift_pairs`` refills exist. Rebates are not copyable. Fees are held at
  the whale reference price so the curve isolates latency cost; therefore
  ``copy_pnl_100ms >= copy_pnl_500ms >= copy_pnl_2000ms`` always holds.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from decimal import ROUND_HALF_EVEN, Context, Decimal, InvalidOperation, localcontext
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .eligibility import REWARD_EVENT_TYPES, _pick, _to_epoch_seconds, extract_v2_rows
from .models import VwapExecutionResult
from .orderbook import resolve_category_fee_rate

COPY_DECAY_MODEL_VERSION = "copy-decay/1"
COPY_DELAYS_MS: Tuple[int, ...] = (100, 500, 2000)

MAKER_REBATE_EVENT_TYPES: frozenset = frozenset({"MAKER_REBATE", "REWARD"})
ARB_EVENT_TYPES: frozenset = frozenset({"SPLIT", "MERGE", "CONVERSION"})

_CTX = Context(prec=34, rounding=ROUND_HALF_EVEN)
_ZERO = Decimal(0)
_ONE = Decimal(1)
_BPS = Decimal(10_000)
_HUNDRED = Decimal(100)
_THOUSAND = Decimal(1000)
_Q_USD = Decimal("0.0001")
_Q_PCT = Decimal("0.0001")
_Q_SCORE = Decimal("0.0001")
_Q_BPS = Decimal("0.01")


# --------------------------------------------------------------------------- #
# Configuration & data containers
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class CopyDecayConfig:
    """Tunable, documented model parameters (all defaults are deterministic)."""

    fee_rate: Optional[Decimal] = None                      # Override category fallback (fraction, e.g. 0.05)
    fee_exponent: int = 1                                   # CLOB V2 schedule exponent
    default_drift_bps_per_sqrt_second: Decimal = Decimal("15")
    max_drift_bps_per_sqrt_second: Decimal = Decimal("500")
    min_drift_pairs: int = 5
    drift_pair_max_gap_seconds: int = 60
    max_copy_price: Decimal = Decimal("0.999")
    income_weight: Decimal = Decimal("0.7")                 # Weight of rebate-income share in the dependency score
    rebate_dependency_threshold: Decimal = Decimal("0.5")
    half_life_search_max_ms: int = 3_600_000


@dataclass(frozen=True)
class ClosedEntry:
    """One whale BUY fill on the closed (realized) basis."""

    price: Decimal          # Whale fill price in (0, 1)
    shares: Decimal         # Closed shares (fill size * condition closed fraction)
    fee_rate: Decimal       # Taker fee rate a copier would pay at this price


@dataclass(frozen=True)
class CopyDecayInputs:
    """Aggregated, already-audited wallet summary consumed by the decay model."""

    closed_cost_basis_usd: Decimal = _ZERO
    realized_exit_usd: Decimal = _ZERO
    wallet_fee_drag_usd: Decimal = _ZERO       # Fees the wallet itself paid (MAKER-labelled fills pay 0)
    copier_exit_fee_usd: Decimal = _ZERO       # Taker fees a copier pays on replicated SELL exits
    reward_income_usd: Decimal = _ZERO         # All REWARD_EVENT_TYPES income
    maker_rebate_usd: Decimal = _ZERO          # MAKER_REBATE + REWARD (liquidity) income
    entries: Tuple[ClosedEntry, ...] = ()
    two_sided_condition_ratio: Decimal = _ZERO
    maker_fill_share: Optional[Decimal] = None
    drift_bps_per_sqrt_second: Decimal = Decimal("15")
    drift_source: str = "default_prior"
    drift_pairs_n: int = 0
    closed_conditions_n: int = 0
    open_conditions_n: int = 0
    excluded_arb_conditions_n: int = 0
    skipped_trade_events: int = 0


@dataclass(frozen=True)
class CopyDecayReport:
    model_version: str
    sample_status: str                         # "observed" or "insufficient_sample"
    closed_conditions_n: int
    open_conditions_n: int
    excluded_arb_conditions_n: int
    skipped_trade_events: int
    closed_cost_basis_usd: float
    gross_trading_pnl_usd: float
    reward_income_usd: float
    maker_rebate_usd: float
    headline_pre_fee_pnl_usd: float
    fee_drag_usd: float
    post_fee_net_pnl_usd: float
    pre_fee_roi_pct: Optional[float]
    post_fee_roi_pct: Optional[float]
    taker_alpha_net_pnl_usd: float
    fee_illusion_flag: bool
    maker_rebate_dependency_score: float
    maker_rebate_dependent: bool
    maker_fill_share: Optional[float]
    two_sided_condition_ratio: float
    orderbook_slippage_bps: float
    drift_bps_per_sqrt_second: float
    drift_source: str
    drift_pairs_n: int
    copy_decay_curve: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_version": self.model_version,
            "sample_status": self.sample_status,
            "closed_conditions_n": self.closed_conditions_n,
            "open_conditions_n": self.open_conditions_n,
            "excluded_arb_conditions_n": self.excluded_arb_conditions_n,
            "skipped_trade_events": self.skipped_trade_events,
            "closed_cost_basis_usd": self.closed_cost_basis_usd,
            "gross_trading_pnl_usd": self.gross_trading_pnl_usd,
            "reward_income_usd": self.reward_income_usd,
            "maker_rebate_usd": self.maker_rebate_usd,
            "headline_pre_fee_pnl_usd": self.headline_pre_fee_pnl_usd,
            "fee_drag_usd": self.fee_drag_usd,
            "post_fee_net_pnl_usd": self.post_fee_net_pnl_usd,
            "pre_fee_roi_pct": self.pre_fee_roi_pct,
            "post_fee_roi_pct": self.post_fee_roi_pct,
            "taker_alpha_net_pnl_usd": self.taker_alpha_net_pnl_usd,
            "fee_illusion_flag": self.fee_illusion_flag,
            "maker_rebate_dependency_score": self.maker_rebate_dependency_score,
            "maker_rebate_dependent": self.maker_rebate_dependent,
            "maker_fill_share": self.maker_fill_share,
            "two_sided_condition_ratio": self.two_sided_condition_ratio,
            "orderbook_slippage_bps": self.orderbook_slippage_bps,
            "drift_bps_per_sqrt_second": self.drift_bps_per_sqrt_second,
            "drift_source": self.drift_source,
            "drift_pairs_n": self.drift_pairs_n,
            "copy_decay_curve": {
                key: (list(val) if isinstance(val, (list, tuple)) else val)
                for key, val in self.copy_decay_curve.items()
            },
        }

    def to_json(self, **kwargs: Any) -> str:
        kwargs.setdefault("sort_keys", False)
        return json.dumps(self.to_dict(), allow_nan=False, **kwargs)


# --------------------------------------------------------------------------- #
# Decimal helpers
# --------------------------------------------------------------------------- #


def to_decimal(value: Any, default: Optional[Decimal] = None) -> Optional[Decimal]:
    """Parse a finite Decimal from int/float/str/Decimal; bool, NaN, Inf -> default."""
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, int):
        dec = Decimal(value)
    elif isinstance(value, float):
        dec = Decimal(repr(value))  # shortest round-trip repr, not binary expansion
    else:
        text = str(value).strip()
        if not text:
            return default
        try:
            dec = Decimal(text)
        except (InvalidOperation, ValueError):
            return default
    if not dec.is_finite():
        return default
    return dec


def _q(value: Decimal, quantum: Decimal) -> float:
    with localcontext(_CTX):
        return float(value.quantize(quantum))


def _q_opt(value: Optional[Decimal], quantum: Decimal) -> Optional[float]:
    return None if value is None else _q(value, quantum)


def _clamp(value: Decimal, lo: Decimal, hi: Decimal) -> Decimal:
    return lo if value < lo else hi if value > hi else value


def _median(values: Sequence[Decimal]) -> Decimal:
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def normalize_slippage_bps(value: Any) -> Decimal:
    """Validate an orderbook slippage figure in basis points (None -> 0)."""
    if value is None:
        return _ZERO
    if isinstance(value, bool):
        raise ValueError("orderbook_slippage_bps cannot be bool")
    dec = to_decimal(value)
    if dec is None:
        raise ValueError(f"orderbook_slippage_bps must be a finite number, got {value!r}")
    if dec < 0:
        raise ValueError(f"orderbook_slippage_bps must be >= 0, got {value!r}")
    return dec


def slippage_bps_from_execution(result: Optional[VwapExecutionResult]) -> Optional[Decimal]:
    """Convert a live :class:`VwapExecutionResult` depth slippage (%) into bps (>= 0)."""
    if result is None or result.depth_slippage_pct is None:
        return None
    pct = to_decimal(result.depth_slippage_pct)
    if pct is None:
        return None
    with localcontext(_CTX):
        return max(_ZERO, pct * _HUNDRED)


# --------------------------------------------------------------------------- #
# Activity -> CopyDecayInputs
# --------------------------------------------------------------------------- #


def _liquidity_role(row: Dict[str, Any]) -> Optional[str]:
    for key in ("liquidity", "liquidity_role", "liquidityRole", "role", "trader_side", "traderSide", "maker_or_taker"):
        raw = row.get(key)
        if isinstance(raw, str):
            norm = raw.strip().upper()
            if norm in ("MAKER", "TAKER"):
                return norm
    for key in ("is_maker", "isMaker", "maker"):
        raw = row.get(key)
        if isinstance(raw, bool):
            return "MAKER" if raw else "TAKER"
    return None


def _event_fee_rate(row: Dict[str, Any], cfg: CopyDecayConfig) -> Decimal:
    explicit = to_decimal(_pick(row, "fee_rate", "feeRate"))
    if explicit is not None and _ZERO <= explicit <= _ONE:
        return explicit
    if cfg.fee_rate is not None:
        override = to_decimal(cfg.fee_rate)
        if override is None or not (_ZERO <= override <= _ONE):
            raise ValueError(f"CopyDecayConfig.fee_rate must be in [0, 1], got {cfg.fee_rate!r}")
        return override
    category = _pick(row, "category")
    slug = _pick(row, "slug", "eventSlug", "event_slug", "market_slug", "marketSlug")
    fallback = resolve_category_fee_rate(
        str(category) if category is not None else None,
        None,
        str(slug) if slug is not None else None,
    )
    return Decimal(repr(fallback))


def _fee_fraction(rate: Decimal, price: Decimal, exponent: int) -> Decimal:
    return rate * ((_ONE - _clamp(price, _ZERO, _ONE)) ** exponent)


def _normalize_trade(row: Dict[str, Any]) -> Optional[Tuple[Decimal, Decimal, Decimal]]:
    """Return (price, shares, notional_usd) or None when the fill is unusable."""
    price = to_decimal(_pick(row, "price"))
    shares = to_decimal(_pick(row, "size", "shares"))
    notional = to_decimal(_pick(row, "usdc_size", "usdcSize"))
    if price is not None and not (_ZERO < price < _ONE):
        price = None
    if shares is not None and shares <= 0:
        shares = None
    if notional is not None and notional <= 0:
        notional = None
    if price is None and shares is not None and notional is not None:
        derived = notional / shares
        price = derived if _ZERO < derived < _ONE else None
    if price is None:
        return None
    if shares is None and notional is not None:
        shares = notional / price
    if shares is None:
        return None
    if notional is None:
        notional = shares * price
    return price, shares, notional


def _new_condition() -> Dict[str, Any]:
    return {
        "tokens": set(),
        "has_arb": False,
        "buys": [],        # (price, shares, notional, fee_rate, role)
        "sells": [],       # (price, shares, notional, fee_rate, role)
        "redeem_usd": _ZERO,
        "redeem_count": 0,
    }


def _estimate_drift(
    buy_fills: List[Tuple[str, float, int, Decimal]], cfg: CopyDecayConfig
) -> Tuple[Decimal, str, int]:
    """Median positive same-token BUY refill drift (bps per sqrt-second)."""
    by_outcome_key: Dict[str, List[Tuple[float, int, Decimal]]] = {}
    for outcome_key, ts, idx, price in buy_fills:
        by_outcome_key.setdefault(outcome_key, []).append((ts, idx, price))
    samples: List[Decimal] = []
    max_gap = Decimal(max(0, int(cfg.drift_pair_max_gap_seconds)))
    for fills in by_outcome_key.values():
        fills.sort(key=lambda item: (item[0], item[1]))
        for (ts1, _, p1), (ts2, _, p2) in zip(fills, fills[1:]):
            gap = to_decimal(ts2 - ts1, _ZERO) or _ZERO
            if gap < 0 or gap > max_gap:
                continue
            drift_bps = (p2 - p1) / p1 * _BPS
            samples.append(max(_ZERO, drift_bps) / max(gap, _ONE).sqrt())
    if len(samples) >= max(1, int(cfg.min_drift_pairs)):
        value = _clamp(_median(samples), _ZERO, to_decimal(cfg.max_drift_bps_per_sqrt_second, _ZERO) or _ZERO)
        return value, "observed_same_token_refills", len(samples)
    prior = to_decimal(cfg.default_drift_bps_per_sqrt_second, _ZERO) or _ZERO
    return max(_ZERO, prior), "default_prior", len(samples)


def extract_copy_decay_inputs(
    activity_payload: Any, config: Optional[CopyDecayConfig] = None
) -> CopyDecayInputs:
    """Reduce raw Data API v2 activity into a deterministic :class:`CopyDecayInputs`."""
    cfg = config or CopyDecayConfig()
    exponent = min(16, max(1, int(cfg.fee_exponent)))
    rows = extract_v2_rows(activity_payload)

    with localcontext(_CTX):
        conditions: Dict[str, Dict[str, Any]] = {}
        reward_income = _ZERO
        maker_rebate = _ZERO
        skipped = 0
        labelled_total = _ZERO
        labelled_maker = _ZERO
        buy_fills: List[Tuple[str, float, int, Decimal]] = []

        for idx, row in enumerate(rows):
            ev_type = str(_pick(row, "type", "action") or "UNKNOWN").strip().upper()
            if ev_type in REWARD_EVENT_TYPES:
                amount = to_decimal(_pick(row, "usdc_size", "usdcSize", "amount", "size"), _ZERO) or _ZERO
                amount = max(_ZERO, amount)
                reward_income += amount
                if ev_type in MAKER_REBATE_EVENT_TYPES:
                    maker_rebate += amount
                continue

            cid = str(_pick(row, "condition_id", "conditionId") or "").strip()
            if ev_type in ARB_EVENT_TYPES:
                if cid:
                    conditions.setdefault(cid, _new_condition())["has_arb"] = True
                continue

            if ev_type == "REDEEM":
                if cid:
                    cond = conditions.setdefault(cid, _new_condition())
                    amount = to_decimal(_pick(row, "usdc_size", "usdcSize", "size", "amount"), _ZERO) or _ZERO
                    cond["redeem_usd"] += max(_ZERO, amount)
                    cond["redeem_count"] += 1
                continue

            if ev_type != "TRADE":
                continue

            side = str(_pick(row, "side") or "").strip().upper()
            fill = _normalize_trade(row)
            if side not in ("BUY", "SELL") or fill is None or not cid:
                skipped += 1
                continue
            price, shares, notional = fill
            role = _liquidity_role(row)
            fee_rate = _event_fee_rate(row, cfg)
            cond = conditions.setdefault(cid, _new_condition())
            token = str(_pick(row, "token_id", "asset", "tokenId") or "").strip()
            if token:
                cond["tokens"].add(token)
            record = (price, shares, notional, fee_rate, role)
            cond["buys" if side == "BUY" else "sells"].append(record)

            if role is not None:
                labelled_total += notional
                if role == "MAKER":
                    labelled_maker += notional
            if side == "BUY":
                ts = _to_epoch_seconds(_pick(row, "timestamp", "created_at", "createdAt"))
                if ts is not None:
                    buy_fills.append((token or f"cond:{cid}", ts, idx, price))

        closed_cost = _ZERO
        realized_exit = _ZERO
        wallet_fees = _ZERO
        copier_exit_fees = _ZERO
        entries: List[ClosedEntry] = []
        closed_n = open_n = arb_n = 0
        traded_n = two_sided_n = 0

        for cid in sorted(conditions):
            cond = conditions[cid]
            buys, sells = cond["buys"], cond["sells"]
            if buys or sells:
                traded_n += 1
                if len(cond["tokens"]) > 1 or (buys and sells):
                    two_sided_n += 1
            if cond["has_arb"]:
                arb_n += 1
                continue
            if not buys:
                continue
            buy_shares = sum((b[1] for b in buys), _ZERO)
            sell_shares = sum((s[1] for s in sells), _ZERO)
            if cond["redeem_count"] > 0:
                closed_fraction = _ONE
            elif sells and buy_shares > 0:
                closed_fraction = min(_ONE, sell_shares / buy_shares)
            else:
                open_n += 1
                continue
            closed_n += 1
            closed_cost += sum((b[2] for b in buys), _ZERO) * closed_fraction
            realized_exit += sum((s[2] for s in sells), _ZERO) + cond["redeem_usd"]
            for price, shares, notional, rate, role in buys:
                fee = _fee_fraction(rate, price, exponent) * notional * closed_fraction
                if role != "MAKER":
                    wallet_fees += fee
                entries.append(ClosedEntry(price=price, shares=shares * closed_fraction, fee_rate=rate))
            for price, shares, notional, rate, role in sells:
                fee = _fee_fraction(rate, price, exponent) * notional
                copier_exit_fees += fee
                if role != "MAKER":
                    wallet_fees += fee

        drift, drift_source, drift_pairs = _estimate_drift(buy_fills, cfg)
        return CopyDecayInputs(
            closed_cost_basis_usd=closed_cost,
            realized_exit_usd=realized_exit,
            wallet_fee_drag_usd=wallet_fees,
            copier_exit_fee_usd=copier_exit_fees,
            reward_income_usd=reward_income,
            maker_rebate_usd=maker_rebate,
            entries=tuple(entries),
            two_sided_condition_ratio=(Decimal(two_sided_n) / Decimal(traded_n)) if traded_n else _ZERO,
            maker_fill_share=(labelled_maker / labelled_total) if labelled_total > 0 else None,
            drift_bps_per_sqrt_second=drift,
            drift_source=drift_source,
            drift_pairs_n=drift_pairs,
            closed_conditions_n=closed_n,
            open_conditions_n=open_n,
            excluded_arb_conditions_n=arb_n,
            skipped_trade_events=skipped,
        )


# --------------------------------------------------------------------------- #
# CopyDecayInputs -> CopyDecayReport
# --------------------------------------------------------------------------- #


def adverse_drift_bps(delay_ms: Any, drift_bps_per_sqrt_second: Decimal) -> Decimal:
    """Square-root-of-time adverse drift: ``k * sqrt(delay_ms / 1000)`` (bps)."""
    delay = to_decimal(delay_ms)
    if delay is None or delay < 0:
        raise ValueError(f"delay_ms must be a finite non-negative number, got {delay_ms!r}")
    with localcontext(_CTX):
        return drift_bps_per_sqrt_second * (delay / _THOUSAND).sqrt()


def _copier_entry_cost(entries: Iterable[ClosedEntry], total_bps: Decimal, cap: Decimal) -> Decimal:
    cost = _ZERO
    bump = _ONE + total_bps / _BPS
    for entry in entries:
        delayed = min(entry.price * bump, cap)
        if delayed < entry.price:
            delayed = entry.price
        cost += entry.shares * delayed
    return cost


def compute_copy_decay_from_inputs(
    inputs: CopyDecayInputs,
    orderbook_slippage_bps: Any = None,
    config: Optional[CopyDecayConfig] = None,
) -> CopyDecayReport:
    """Deterministic post-fee, rebate-dependency, and 100ms/500ms/2s copy-decay metrics."""
    cfg = config or CopyDecayConfig()
    exponent = min(16, max(1, int(cfg.fee_exponent)))
    slip = normalize_slippage_bps(orderbook_slippage_bps)
    cap = to_decimal(cfg.max_copy_price, Decimal("0.999")) or Decimal("0.999")
    k = max(_ZERO, to_decimal(inputs.drift_bps_per_sqrt_second, _ZERO) or _ZERO)

    with localcontext(_CTX):
        cost = inputs.closed_cost_basis_usd
        gross = inputs.realized_exit_usd - cost
        headline = gross + inputs.reward_income_usd
        fee_drag = inputs.wallet_fee_drag_usd
        post_fee = headline - fee_drag
        taker_alpha = gross - fee_drag
        pre_roi = (headline / cost * _HUNDRED) if cost > 0 else None
        post_roi = (post_fee / cost * _HUNDRED) if cost > 0 else None
        fee_illusion = headline > 0 and post_fee <= 0

        rebate = max(_ZERO, inputs.maker_rebate_usd)
        income_share = rebate / (rebate + max(_ZERO, taker_alpha)) if rebate > 0 else _ZERO
        structural = (
            inputs.maker_fill_share
            if inputs.maker_fill_share is not None
            else inputs.two_sided_condition_ratio
        )
        weight = _clamp(to_decimal(cfg.income_weight, _ZERO) or _ZERO, _ZERO, _ONE)
        score = _clamp(
            weight * income_share + (_ONE - weight) * _clamp(structural, _ZERO, _ONE),
            _ZERO,
            _ONE,
        )
        score_q = score.quantize(_Q_SCORE)
        threshold = to_decimal(cfg.rebate_dependency_threshold, Decimal("0.5")) or Decimal("0.5")

        copier_fees = inputs.copier_exit_fee_usd + sum(
            (_fee_fraction(e.fee_rate, e.price, exponent) * e.shares * e.price for e in inputs.entries),
            _ZERO,
        )

        def copy_pnl(delay_ms: Any) -> Decimal:
            total_bps = slip + adverse_drift_bps(delay_ms, k)
            return inputs.realized_exit_usd - _copier_entry_cost(inputs.entries, total_bps, cap) - copier_fees

        pnl_0 = copy_pnl(0)
        points: List[Dict[str, Any]] = []
        pnl_by_delay: Dict[int, Decimal] = {}
        for delay in COPY_DELAYS_MS:
            pnl = copy_pnl(delay)
            pnl_by_delay[delay] = pnl
            points.append(
                {
                    "delay_ms": delay,
                    "adverse_drift_bps": _q(adverse_drift_bps(delay, k), _Q_BPS),
                    "total_entry_slippage_bps": _q(slip + adverse_drift_bps(delay, k), _Q_BPS),
                    "copy_pnl_usd": _q(pnl, _Q_USD),
                    "copy_roi_pct": _q_opt((pnl / cost * _HUNDRED) if cost > 0 else None, _Q_PCT),
                }
            )

        half_life = _edge_half_life_ms(pnl_0, k, inputs.entries, copy_pnl, cfg)

    curve = {
        "copy_pnl_0ms_usd": _q(pnl_0, _Q_USD),
        "copy_pnl_100ms_usd": _q(pnl_by_delay[100], _Q_USD),
        "copy_pnl_500ms_usd": _q(pnl_by_delay[500], _Q_USD),
        "copy_pnl_2000ms_usd": _q(pnl_by_delay[2000], _Q_USD),
        "edge_half_life_ms": half_life,
        "survives_500ms": pnl_by_delay[500] > 0,
        "survives_2000ms": pnl_by_delay[2000] > 0,
        "points": points,
    }

    return CopyDecayReport(
        model_version=COPY_DECAY_MODEL_VERSION,
        sample_status="observed" if inputs.closed_conditions_n > 0 else "insufficient_sample",
        closed_conditions_n=inputs.closed_conditions_n,
        open_conditions_n=inputs.open_conditions_n,
        excluded_arb_conditions_n=inputs.excluded_arb_conditions_n,
        skipped_trade_events=inputs.skipped_trade_events,
        closed_cost_basis_usd=_q(cost, _Q_USD),
        gross_trading_pnl_usd=_q(gross, _Q_USD),
        reward_income_usd=_q(inputs.reward_income_usd, _Q_USD),
        maker_rebate_usd=_q(inputs.maker_rebate_usd, _Q_USD),
        headline_pre_fee_pnl_usd=_q(headline, _Q_USD),
        fee_drag_usd=_q(fee_drag, _Q_USD),
        post_fee_net_pnl_usd=_q(post_fee, _Q_USD),
        pre_fee_roi_pct=_q_opt(pre_roi, _Q_PCT),
        post_fee_roi_pct=_q_opt(post_roi, _Q_PCT),
        taker_alpha_net_pnl_usd=_q(taker_alpha, _Q_USD),
        fee_illusion_flag=bool(fee_illusion),
        maker_rebate_dependency_score=float(score_q),
        maker_rebate_dependent=bool(score_q >= threshold),
        maker_fill_share=_q_opt(inputs.maker_fill_share, _Q_SCORE),
        two_sided_condition_ratio=_q(inputs.two_sided_condition_ratio, _Q_SCORE),
        orderbook_slippage_bps=_q(slip, _Q_BPS),
        drift_bps_per_sqrt_second=_q(k, _Q_BPS),
        drift_source=inputs.drift_source,
        drift_pairs_n=inputs.drift_pairs_n,
        copy_decay_curve=curve,
    )


def _edge_half_life_ms(
    pnl_0: Decimal,
    k: Decimal,
    entries: Sequence[ClosedEntry],
    copy_pnl: Any,
    cfg: CopyDecayConfig,
) -> Optional[int]:
    """Smallest integer delay (ms) at which copy PnL falls to <= half its 0ms value.

    0 when there is no positive zero-latency copy edge; None when the edge never
    halves inside ``half_life_search_max_ms`` (e.g. zero drift).
    """
    if pnl_0 <= 0:
        return 0
    if k <= 0 or not entries:
        return None
    half = pnl_0 / 2
    hi = max(1, int(cfg.half_life_search_max_ms))
    if copy_pnl(hi) > half:
        return None
    lo = 0  # copy_pnl(0) == pnl_0 > half
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if copy_pnl(mid) <= half:
            hi = mid
        else:
            lo = mid
    return hi


def compute_copy_decay(
    activity_payload: Any,
    orderbook_slippage_bps: Any = None,
    config: Optional[CopyDecayConfig] = None,
) -> CopyDecayReport:
    """End-to-end: raw Data API v2 activity (+ optional live slippage bps) -> report."""
    cfg = config or CopyDecayConfig()
    inputs = extract_copy_decay_inputs(activity_payload, cfg)
    return compute_copy_decay_from_inputs(inputs, orderbook_slippage_bps=orderbook_slippage_bps, config=cfg)


__all__ = [
    "COPY_DECAY_MODEL_VERSION",
    "COPY_DELAYS_MS",
    "ClosedEntry",
    "CopyDecayConfig",
    "CopyDecayInputs",
    "CopyDecayReport",
    "adverse_drift_bps",
    "compute_copy_decay",
    "compute_copy_decay_from_inputs",
    "extract_copy_decay_inputs",
    "normalize_slippage_bps",
    "slippage_bps_from_execution",
    "to_decimal",
]
