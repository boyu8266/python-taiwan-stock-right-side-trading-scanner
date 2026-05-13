"""Pipeline orchestrator — runs stocks through a chain of filters."""
from typing import Any

import pandas as pd

from scanner.filters.base import Filter
from scanner.models import StockInfo


class Pipeline:
    """Runs a stock's data through all enabled filters.

    All filters must pass for the stock to be included in results.

    If a filter returns a ``FilterResult`` with ``df_slice_end`` set, all
    subsequent filters receive ``df.iloc[:df_slice_end]`` instead of the full
    DataFrame.  This is used by ``BreakoutFilter`` so that volume, MA, and
    MACD are evaluated as-of the breakout date rather than today.
    """

    def __init__(self, filters: list[Filter]):
        self.filters = filters

    def evaluate(
        self, stock: StockInfo, df: pd.DataFrame, params: dict
    ) -> dict[str, Any] | None:
        """Evaluate a single stock against all filters.

        Returns a result dict if all filters pass, None otherwise.
        """
        active_df = df
        triggered = []
        details = {}

        for f in self.filters:
            result = f.apply(active_df, params)
            if result is None:
                return None
            triggered.append(result.filter_name)
            details[result.filter_name] = result.details

            if result.df_slice_end is not None:
                # Re-anchor subsequent filters to the breakout date.
                # df_slice_end is an absolute index into the *original* df
                # (BreakoutFilter is always first, so active_df == df here).
                active_df = df.iloc[: result.df_slice_end]

        breakout_date = details.get("breakout", {}).get("breakout_date")
        last_close = float(active_df["close"].iloc[-1]) if len(active_df) > 0 else None
        last_amount = (
            float(active_df["close"].iloc[-1] * active_df["volume"].iloc[-1])
            if len(active_df) > 0
            else None
        )

        return {
            "symbol": stock.symbol,
            "name": stock.name,
            "exchange": stock.exchange,
            "breakout_date": breakout_date,
            "close": last_close,
            "volume_amount": last_amount,
            "triggered_filters": triggered,
            "details": details,
        }
