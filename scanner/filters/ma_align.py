"""Moving average alignment filter — checks bullish MA arrangement."""
import pandas as pd

from scanner.filters.base import Filter
from scanner.models import FilterResult


class MAAlignFilter(Filter):
    name = "ma_align"
    description = "Bullish MA alignment (5MA > 20MA > 60MA) + recent golden cross"

    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        ma_cross_within = params.get("ma_cross_within", 5)

        if len(df) < 60:
            return None

        df = df.copy()
        df["ma5"] = df["close"].rolling(5).mean()
        df["ma20"] = df["close"].rolling(20).mean()
        df["ma60"] = df["close"].rolling(60).mean()

        df = df.dropna(subset=["ma5", "ma20", "ma60"])
        if len(df) < 2:
            return None

        last = df.iloc[-1]
        if not (last["ma5"] > last["ma20"] > last["ma60"]):
            return None

        recent = df.iloc[-(ma_cross_within + 1) :]
        if len(recent) < 2:
            return None

        cross_found = False
        cross_days_ago = None
        for i in range(1, len(recent)):
            prev = recent.iloc[i - 1]
            curr = recent.iloc[i]
            if prev["ma5"] <= prev["ma20"] and curr["ma5"] > curr["ma20"]:
                cross_days_ago = len(recent) - 1 - i
                cross_found = True

        if not cross_found:
            return None

        return FilterResult(
            filter_name=self.name,
            details={
                "ma5": round(float(last["ma5"]), 2),
                "ma20": round(float(last["ma20"]), 2),
                "ma60": round(float(last["ma60"]), 2),
                "ma_cross_days_ago": cross_days_ago,
            },
        )
