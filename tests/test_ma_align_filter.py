"""Tests for MA alignment filter."""
import numpy as np
import pandas as pd
import pytest

from scanner.filters.ma_align import MAAlignFilter
from tests.helpers import make_ohlcv


@pytest.fixture
def ma_filter():
    return MAAlignFilter()


def make_uptrend_df(n: int = 120) -> pd.DataFrame:
    """Create a DataFrame with a clear uptrend in the last ~30 days.

    First 90 days: flat at 100. Last 30 days: linearly rising to 130.
    This ensures 5MA > 20MA > 60MA and a recent 5MA/20MA crossover.
    """
    dates = pd.bdate_range(end=pd.Timestamp.now(), periods=n)
    close = np.concatenate([
        np.full(90, 100.0),
        np.linspace(100, 140, 30),
    ])
    volume = np.full(n, 1000)
    return pd.DataFrame({
        "open": close * 0.99,
        "high": close * 1.01,
        "low": close * 0.98,
        "close": close,
        "volume": volume,
    }, index=dates)


class TestMAAlignFilter:
    def test_name(self, ma_filter):
        assert ma_filter.name == "ma_align"

    def test_passes_on_uptrend(self, ma_filter):
        df = make_uptrend_df()
        params = {"ma_cross_within": 30}
        result = ma_filter.apply(df, params)
        assert result is not None
        assert "ma_cross_days_ago" in result.details

    def test_fails_on_flat(self, ma_filter):
        """Flat price — MAs are equal, no crossover."""
        df = make_ohlcv(n=120, base_close=100.0)
        params = {"ma_cross_within": 5}
        result = ma_filter.apply(df, params)
        assert result is None

    def test_fails_on_downtrend(self, ma_filter):
        """Downtrend — 5MA < 20MA."""
        dates = pd.bdate_range(end=pd.Timestamp.now(), periods=120)
        close = np.linspace(200, 100, 120)
        df = pd.DataFrame({
            "open": close * 1.01,
            "high": close * 1.02,
            "low": close * 0.99,
            "close": close,
            "volume": np.full(120, 1000),
        }, index=dates)
        params = {"ma_cross_within": 5}
        result = ma_filter.apply(df, params)
        assert result is None

    def test_insufficient_data(self, ma_filter):
        df = make_ohlcv(n=30, base_close=100.0)
        params = {"ma_cross_within": 5}
        result = ma_filter.apply(df, params)
        assert result is None
