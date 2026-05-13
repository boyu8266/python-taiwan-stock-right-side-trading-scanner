"""Volume filter — checks trading amount and volume surge."""
import math

import pandas as pd

from scanner.filters.base import Filter
from scanner.models import FilterResult


class VolumeFilter(Filter):
    name = "volume"
    description = "Trading amount threshold + volume surge confirmation"

    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        min_amount = params.get("min_amount", 0)
        volume_ratio_threshold = params.get("volume_ratio", 1.5)

        if len(df) < 21:
            return None

        recent_volume = df["volume"].iloc[-21:]
        if (recent_volume < 0).any():
            return None

        df = df.copy()
        df["amount"] = df["close"] * df["volume"]

        last_amount = df["amount"].iloc[-1]
        if not math.isfinite(float(last_amount)) or last_amount < min_amount:
            return None

        avg_volume_20 = df["volume"].iloc[-21:-1].mean()
        if not math.isfinite(float(avg_volume_20)) or avg_volume_20 == 0:
            return None

        volume_ratio = df["volume"].iloc[-1] / avg_volume_20
        if not math.isfinite(float(volume_ratio)) or volume_ratio < volume_ratio_threshold:
            return None

        return FilterResult(
            filter_name=self.name,
            details={
                "last_amount": float(last_amount),
                "volume_ratio": round(float(volume_ratio), 2),
            },
        )
