"""Abstract base class for all filters."""
from abc import ABC, abstractmethod

import pandas as pd

from scanner.models import FilterResult


class Filter(ABC):
    """Base class for pipeline filters.

    Subclasses must define `name`, `description`, and implement `apply()`.
    `apply()` returns a FilterResult if the stock passes, or None if it doesn't.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Filter identifier."""

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable filter description."""

    @abstractmethod
    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        """Evaluate a stock's DataFrame against this filter.

        Args:
            df: OHLCV DataFrame with columns: open, high, low, close, volume.
                Index is datetime. Sorted ascending (oldest first).
            params: CLI parameters dict.

        Returns:
            FilterResult if the stock passes this filter, None otherwise.
        """
        ...
