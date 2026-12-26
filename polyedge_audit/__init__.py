"""Read-only Polymarket wallet eligibility and CLOB L2 orderbook audit toolkit."""

from .client import PolymarketAuditClient
from .eligibility import (
    REWARD_EVENT_TYPES,
    EligibilityThresholds,
    extract_v2_rows,
    score_wallet_eligibility,
)
from .latency_decay import (
    COPY_DELAYS_MS,
    CopyDecayConfig,
    CopyDecayInputs,
    CopyDecayReport,
    compute_copy_decay,
    compute_copy_decay_from_inputs,
    extract_copy_decay_inputs,
    slippage_bps_from_execution,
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

__version__ = "0.2.0"

__all__ = [
    "COPY_DELAYS_MS",
    "CopyDecayConfig",
    "CopyDecayInputs",
    "CopyDecayReport",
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
    "compute_copy_decay",
    "compute_copy_decay_from_inputs",
    "evaluate_copy_execution",
    "extract_copy_decay_inputs",
    "extract_v2_rows",
    "normalize_clob_book",
    "resolve_category_fee_rate",
    "score_wallet_eligibility",
    "slippage_bps_from_execution",
    "walk_orderbook_vwap",
]
