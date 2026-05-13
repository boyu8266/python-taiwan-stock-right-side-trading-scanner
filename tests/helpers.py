"""Test helpers for generating stock DataFrames."""
import numpy as np
import pandas as pd


def make_ohlcv(
    n: int = 120,
    base_close: float = 100.0,
    base_volume: int = 1000,
    close_overrides: dict[int, float] | None = None,
    volume_overrides: dict[int, int] | None = None,
) -> pd.DataFrame:
    """Generate a synthetic OHLCV DataFrame.

    Args:
        n: Number of bars.
        base_close: Base closing price (flat).
        base_volume: Base volume per bar.
        close_overrides: {index: price} overrides for specific bars.
        volume_overrides: {index: volume} overrides for specific bars.

    Returns:
        DataFrame with columns: open, high, low, close, volume.
        Index is DatetimeIndex, sorted ascending.
    """
    dates = pd.bdate_range(end=pd.Timestamp.now(), periods=n)
    close = np.full(n, base_close)
    volume = np.full(n, base_volume)

    if close_overrides:
        for idx, val in close_overrides.items():
            close[idx] = val
    if volume_overrides:
        for idx, val in volume_overrides.items():
            volume[idx] = val

    df = pd.DataFrame(
        {
            "open": close * 0.99,
            "high": close * 1.01,
            "low": close * 0.98,
            "close": close,
            "volume": volume,
        },
        index=dates,
    )

    return df
