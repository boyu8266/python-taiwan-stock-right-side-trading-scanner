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
