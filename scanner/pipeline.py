"""Pipeline orchestrator — runs stocks through a chain of filters."""
from typing import Any

import pandas as pd

from scanner.filters.base import Filter
from scanner.models import StockInfo


class Pipeline:
    """Runs a stock's data through all enabled filters.

    All filters must pass for the stock to be included in results.
    """

    def __init__(self, filters: list[Filter]):
        self.filters = filters

    def evaluate(
        self, stock: StockInfo, df: pd.DataFrame, params: dict
    ) -> dict[str, Any] | None:
        """Evaluate a single stock against all filters.

        Returns a result dict if all filters pass, None otherwise.
        """
        triggered = []
        details = {}

        for f in self.filters:
            result = f.apply(df, params)
            if result is None:
                return None
            triggered.append(result.filter_name)
            details[result.filter_name] = result.details

        return {
            "symbol": stock.symbol,
            "name": stock.name,
            "exchange": stock.exchange,
            "close": float(df["close"].iloc[-1]) if len(df) > 0 else None,
            "volume_amount": float(df["close"].iloc[-1] * df["volume"].iloc[-1]) if len(df) > 0 else None,
            "triggered_filters": triggered,
            "details": details,
        }
