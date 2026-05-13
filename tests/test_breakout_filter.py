"""Tests for breakout filter."""
import numpy as np
import pytest

from scanner.filters.breakout import BreakoutFilter
from tests.helpers import make_ohlcv


@pytest.fixture
def breakout_filter():
    return BreakoutFilter()


class TestBreakoutFilter:
    def test_name(self, breakout_filter):
        assert breakout_filter.name == "breakout"

    def test_passes_when_price_breaks_above_range(self, breakout_filter):
        """Price in last 2 days is above the previous 60-day high."""
        n = 70
        # First 60 days: close at 100 (high at 101). Days 60-69: close at 110.
        overrides = {i: 110.0 for i in range(60, n)}
        df = make_ohlcv(n=n, base_close=100.0, close_overrides=overrides)
        params = {"breakout_days": 60, "confirm_days": 2}
        result = breakout_filter.apply(df, params)
        assert result is not None
        assert result.details["breakout_high_days"] == 60

    def test_fails_when_price_below_range_high(self, breakout_filter):
        """Price hasn't broken above the range."""
        df = make_ohlcv(n=70, base_close=100.0)
        params = {"breakout_days": 60, "confirm_days": 2}
        result = breakout_filter.apply(df, params)
        assert result is None

    def test_fails_when_not_sustained(self, breakout_filter):
        """Price broke out but didn't sustain for confirm_days."""
        n = 70
        # Only the very last day breaks out, not the day before
        overrides = {-1: 110.0}
        df = make_ohlcv(n=n, base_close=100.0, close_overrides=overrides)
        params = {"breakout_days": 60, "confirm_days": 2}
        result = breakout_filter.apply(df, params)
        assert result is None

    def test_insufficient_data(self, breakout_filter):
        df = make_ohlcv(n=10, base_close=100.0)
        params = {"breakout_days": 60, "confirm_days": 2}
        result = breakout_filter.apply(df, params)
        assert result is None

    def test_fails_when_confirm_days_is_not_positive(self, breakout_filter):
        df = make_ohlcv(n=70, base_close=100.0)
        params = {"breakout_days": 60, "confirm_days": 0}
        result = breakout_filter.apply(df, params)
        assert result is None
