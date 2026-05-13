"""Data models for the scanner."""
from dataclasses import dataclass, field


@dataclass
class StockInfo:
    """Basic stock metadata."""

    symbol: str
    name: str
    exchange: str


@dataclass
class FilterResult:
    """Result from a filter that passed."""

    filter_name: str
    details: dict = field(default_factory=dict)
    # If set, the Pipeline will slice df to this index (exclusive) for all subsequent filters.
    # This allows time-anchored evaluation (e.g. at the breakout date rather than today).
    df_slice_end: int | None = None
