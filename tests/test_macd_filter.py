"""Tests for MACD filter."""
import numpy as np
import pandas as pd
import pytest

from scanner.filters.macd import MACDFilter
from tests.helpers import make_ohlcv


@pytest.fixture
def macd_filter():
    return MACDFilter()


def make_macd_bullish_df(n: int = 120) -> pd.DataFrame:
    """Create DataFrame where MACD just turned bullish.

    Long flat period then sharp uptick — causes MACD golden cross.
    """
    dates = pd.bdate_range(end=pd.Timestamp.now(), periods=n)
    close = np.concatenate([
        np.full(100, 100.0),
        np.linspace(100, 120, 20),
    ])
    volume = np.full(n, 1000)
    return pd.DataFrame({
        "open": close * 0.99,
        "high": close * 1.01,
        "low": close * 0.98,
        "close": close,
        "volume": volume,
    }, index=dates)


class TestMACDFilter:
    def test_name(self, macd_filter):
        assert macd_filter.name == "macd"

    def test_passes_on_bullish_macd(self, macd_filter):
        df = make_macd_bullish_df()
        params = {"macd_cross_within": 20}
        result = macd_filter.apply(df, params)
        assert result is not None
        assert "macd_histogram" in result.details

    def test_fails_on_flat(self, macd_filter):
        """Flat price — MACD is near zero, no crossover."""
        df = make_ohlcv(n=120, base_close=100.0)
        params = {"macd_cross_within": 5}
        result = macd_filter.apply(df, params)
        assert result is None

    def test_fails_on_downtrend(self, macd_filter):
        dates = pd.bdate_range(end=pd.Timestamp.now(), periods=120)
        close = np.linspace(200, 100, 120)
        df = pd.DataFrame({
            "open": close * 1.01,
            "high": close * 1.02,
            "low": close * 0.99,
            "close": close,
            "volume": np.full(120, 1000),
        }, index=dates)
        params = {"macd_cross_within": 5}
        result = macd_filter.apply(df, params)
        assert result is None

    def test_insufficient_data(self, macd_filter):
        df = make_ohlcv(n=20, base_close=100.0)
        params = {"macd_cross_within": 5}
        result = macd_filter.apply(df, params)
        assert result is None
