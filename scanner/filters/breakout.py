"""Breakout filter — checks price breaking above N-day high."""
import pandas as pd

from scanner.filters.base import Filter
from scanner.models import FilterResult


class BreakoutFilter(Filter):
    name = "breakout"
    description = "Price breakout above N-day high with confirmation"

    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        breakout_days = params.get("breakout_days", 60)
        confirm_days = params.get("confirm_days", 2)

        if breakout_days < 1 or confirm_days < 1:
            return None

        required_bars = breakout_days + confirm_days
        if len(df) < required_bars:
            return None

        for breakout_start in range(len(df) - confirm_days, breakout_days - 1, -1):
            range_high = df["high"].iloc[breakout_start - breakout_days:breakout_start].max()
            confirm_closes = df["close"].iloc[breakout_start:breakout_start + confirm_days]

            if (confirm_closes > range_high).all():
                return FilterResult(
                    filter_name=self.name,
                    details={
                        "breakout_high_days": breakout_days,
                        "range_high": round(float(range_high), 2),
                        "confirm_closes": [round(float(c), 2) for c in confirm_closes],
                    },
                )

        return None
