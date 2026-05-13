"""Breakout filter — checks price breaking above N-day high."""
import re

import pandas as pd

from scanner.filters.base import Filter
from scanner.models import FilterResult

_MONTH_RE = re.compile(r"^\d{4}-\d{2}$")


class BreakoutFilter(Filter):
    name = "breakout"
    description = "Price breakout above N-day high with confirmation"

    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        breakout_days = params.get("breakout_days", 60)
        confirm_days = params.get("confirm_days", 2)
        breakout_month: str | None = params.get("breakout_month")

        if breakout_days < 1 or confirm_days < 1:
            return None

        required_bars = breakout_days + confirm_days
        if len(df) < required_bars:
            return None

        for breakout_start in range(len(df) - confirm_days, breakout_days - 1, -1):
            # When a target month is specified, only consider breakout days in that month.
            if breakout_month:
                bar_date = df.index[breakout_start]
                if not hasattr(bar_date, "strftime"):
                    bar_date = pd.Timestamp(bar_date)
                if bar_date.strftime("%Y-%m") != breakout_month:
                    continue

            range_high = df["high"].iloc[breakout_start - breakout_days:breakout_start].max()
            confirm_closes = df["close"].iloc[breakout_start:breakout_start + confirm_days]

            if (confirm_closes > range_high).all():
                bar_date = df.index[breakout_start]
                if not hasattr(bar_date, "strftime"):
                    bar_date = pd.Timestamp(bar_date)
                return FilterResult(
                    filter_name=self.name,
                    details={
                        "breakout_high_days": breakout_days,
                        "range_high": round(float(range_high), 2),
                        "confirm_closes": [round(float(c), 2) for c in confirm_closes],
                        "breakout_date": bar_date.strftime("%Y-%m-%d"),
                        "breakout_index": breakout_start,
                    },
                    df_slice_end=breakout_start + confirm_days,
                )

        return None
