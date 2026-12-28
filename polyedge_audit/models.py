"""Immutable domain models for read-only Polymarket wallet and orderbook auditing."""

from __future__ import annotations

import sys
from dataclasses import asdict, dataclass, field
from typing import Any

# dataclasses(slots=True) was added in Python 3.10; guard for Python 3.9 compatibility.
_SLOTS: dict[str, bool] = {"slots": True} if sys.version_info >= (3, 10) else {}


@dataclass(frozen=True, **_SLOTS)
class OrderBookLevel:
    price: float
    size: float

    @property
    def notional_usd(self) -> float:
        return self.price * self.size


@dataclass(frozen=True, **_SLOTS)
class OrderBookSnapshot:
    """Normalized CLOB L2 orderbook with ascending asks and descending bids."""

    token_id: str
    asks: tuple[OrderBookLevel, ...]  # Strictly ascending by price: asks[0] == best_ask
    bids: tuple[OrderBookLevel, ...]  # Strictly descending by price: bids[0] == best_bid
    raw_asks_descending_trap: bool    # Raw API asks arrived descending (0.99 -> best_ask)
    raw_bids_ascending_note: bool     # Raw API bids arrived ascending (0.01 -> best_bid)
    best_ask: float
    best_bid: float
    spread_abs: float
    spread_pct: float | None
    total_ask_depth_usd: float
    total_bid_depth_usd: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "token_id": self.token_id,
            "raw_asks_descending_trap": self.raw_asks_descending_trap,
            "raw_bids_ascending_note": self.raw_bids_ascending_note,
            "best_ask": self.best_ask,
            "best_bid": self.best_bid,
            "spread_abs": self.spread_abs,
            "spread_pct": self.spread_pct,
            "total_ask_depth_usd": self.total_ask_depth_usd,
            "total_bid_depth_usd": self.total_bid_depth_usd,
            "ask_levels_count": len(self.asks),
            "bid_levels_count": len(self.bids),
        }


@dataclass(frozen=True, **_SLOTS)
class MarketFeeMetadata:
    """Gamma market metadata used to compute the CLOB V2 dynamic taker fee."""

    token_id: str
    market_slug: str = "unknown-market"
    condition_id: str = ""
    category: str = ""
    fees_enabled: bool = True
    fee_type: str | None = None
    schedule_rate: float | None = None
    schedule_exponent: int = 1
    taker_only: bool = True
    neg_risk: bool = False
    legacy_base_fee_flag: int | None = None  # Deprecated GET /fee-rate flag; ignored for bps


@dataclass(frozen=True, **_SLOTS)
class FeeCalculation:
    """CLOB V2 dynamic taker fee result: feeRate * ((1 - price) ** exponent)."""

    fees_enabled: bool
    effective_fee_rate: float
    exponent: int
    reference_price: float
    taker_fee_pct: float       # Percentage points, e.g. 0.558 means 0.558%
    taker_fee_bps: float       # Basis points, e.g. 55.8 bps
    taker_fee_usd: float       # Dollar fee on filled notional
    fee_source: str            # "gamma_schedule", "category_fallback", or "fees_disabled"


@dataclass(frozen=True, **_SLOTS)
class VwapExecutionResult:
    """Simulated market-order L2 book sweep result for a target USD notional."""

    side: str                              # "BUY" (walks asks) or "SELL" (walks bids)
    target_usd: float
    filled_usd: float
    unfilled_usd: float
    fully_filled: bool
    shares_executed: float
    levels_walked: int
    top_of_book_price: float               # best_ask for BUY, best_bid for SELL
    vwap_price: float
    whale_fill_price: float | None
    depth_slippage_pct: float | None       # Pure L2 depth impact vs best_ask / best_bid (%)
    entry_drift_and_slippage_pct: float | None  # Total price degradation vs whale_fill_price (%)
    fee: FeeCalculation
    total_friction_vs_top_pct: float | None     # depth_slippage_pct + taker_fee_pct
    total_friction_vs_whale_pct: float | None   # max(0, entry_drift_and_slippage_pct) + taker_fee_pct

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, **_SLOTS)
class WalletEligibilityReport:
    """Wallet smart-money eligibility and arb/market-maker noise audit."""

    wallet: str
    user_name: str | None
    leaderboard_rank: int | None
    reported_pnl_usd: float
    total_events: int
    directional_trade_events: int
    split_events: int
    merge_events: int
    conversion_events: int
    redeem_events: int
    reward_events: int                     # REWARD, MAKER_REBATE, TAKER_REBATE, YIELD, REFERRAL_REWARD
    other_events: int
    arb_noise_events: int                  # SPLIT + MERGE + CONVERSION
    arb_noise_ratio: float                 # (SPLIT + MERGE + CONVERSION) / (total_events - reward_events)
    unique_traded_conditions: int
    two_sided_conditions: int
    two_sided_condition_ratio: float       # two_sided_conditions / unique_traded_conditions
    closed_positions_n: int                # Non-MM directional conditions with realized SELL/REDEEM exit
    median_hold_seconds: float | None      # None if only single-fill entries observed
    estimate_status: str                   # "observed" or "insufficient_sample"
    estimated_directional_win_rate: float | None   # Observed win rate when closed_positions_n >= threshold; else None
    historical_directional_edge_pct: float | None  # Observed shrunk edge (%) when closed_positions_n >= threshold; else None
    edge_capped: bool                      # True if observed edge hit the +/-25% bound
    edge_source: str                       # "closed_conditions" or "none"
    copy_eligible: bool
    disqualification_reasons: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["disqualification_reasons"] = list(self.disqualification_reasons)
        return d
