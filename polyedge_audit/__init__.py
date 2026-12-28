"""Read-only Polymarket wallet eligibility and CLOB L2 orderbook audit toolkit."""

from .client import PolymarketAuditClient
from .eligibility import (
    REWARD_EVENT_TYPES,
    EligibilityThresholds,
    extract_v2_rows,
    score_wallet_eligibility,
)
from .models import (
    FeeCalculation,
    MarketFeeMetadata,
    OrderBookLevel,
    OrderBookSnapshot,
    VwapExecutionResult,
    WalletEligibilityReport,
)
from .orderbook import (
    compute_clob_v2_taker_fee,
    evaluate_copy_execution,
    normalize_clob_book,
    resolve_category_fee_rate,
    walk_orderbook_vwap,
)

__version__ = "0.1.1"

__all__ = [
    "EligibilityThresholds",
    "FeeCalculation",
    "MarketFeeMetadata",
    "OrderBookLevel",
    "OrderBookSnapshot",
    "PolymarketAuditClient",
    "REWARD_EVENT_TYPES",
    "VwapExecutionResult",
    "WalletEligibilityReport",
    "__version__",
    "compute_clob_v2_taker_fee",
    "evaluate_copy_execution",
    "extract_v2_rows",
    "normalize_clob_book",
    "resolve_category_fee_rate",
    "score_wallet_eligibility",
    "walk_orderbook_vwap",
]
