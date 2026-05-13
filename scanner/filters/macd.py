"""MACD filter — checks for golden cross and histogram flip."""
import pandas as pd

from scanner.filters.base import Filter
from scanner.models import FilterResult


class MACDFilter(Filter):
    name = "macd"
    description = "MACD golden cross + histogram flip to positive"

    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        macd_cross_within = params.get("macd_cross_within", 5)

        if len(df) < 35:
            return None

        df = df.copy()
        df["ema12"] = df["close"].ewm(span=12, adjust=False).mean()
        df["ema26"] = df["close"].ewm(span=26, adjust=False).mean()
        df["macd_line"] = df["ema12"] - df["ema26"]
        df["signal"] = df["macd_line"].ewm(span=9, adjust=False).mean()
        df["histogram"] = df["macd_line"] - df["signal"]

        last = df.iloc[-1]

        if last["macd_line"] <= last["signal"]:
            return None

        if last["histogram"] <= 0:
            return None

        recent = df.iloc[-(macd_cross_within + 1) :]
        if len(recent) < 2:
            return None

        flip_found = False
        for i in range(1, len(recent)):
            prev_hist = recent["histogram"].iloc[i - 1]
            curr_hist = recent["histogram"].iloc[i]
            if prev_hist <= 0 < curr_hist:
                flip_found = True
                break

        if not flip_found:
            return None

        return FilterResult(
            filter_name=self.name,
            details={
                "macd_line": round(float(last["macd_line"]), 4),
                "signal_line": round(float(last["signal"]), 4),
                "macd_histogram": round(float(last["histogram"]), 4),
            },
        )
