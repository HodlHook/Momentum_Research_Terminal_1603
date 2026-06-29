"""Optional, persistence-only Hyperliquid market-data collectors.

The collectors in this package are deliberately separate from evidence
evaluation.  They may perform network I/O and write normalized observations to
an :class:`~qualla.evidence.storage.EvidenceStore`; evaluators only read those
persisted observations through repositories.
"""

from .asset_contexts import AssetContextCollector, AssetContextCollectionResult
from .books import BookCollectionResult, BookSnapshotCollector
from .funding import FundingCollectionResult, FundingCollector
from .trades_ws import TradeCollectionResult, TradesWebSocketCollector


__all__ = [
    "AssetContextCollector",
    "AssetContextCollectionResult",
    "BookCollectionResult",
    "BookSnapshotCollector",
    "FundingCollectionResult",
    "FundingCollector",
    "TradeCollectionResult",
    "TradesWebSocketCollector",
]
