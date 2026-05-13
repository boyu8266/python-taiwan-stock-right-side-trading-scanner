"""Tests for breakout filter."""
import numpy as np
import pandas as pd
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

    def test_result_includes_breakout_date_and_index(self, breakout_filter):
        """FilterResult details must carry breakout_date and breakout_index."""
        n = 70
        overrides = {i: 110.0 for i in range(60, n)}
        df = make_ohlcv(n=n, base_close=100.0, close_overrides=overrides)
        params = {"breakout_days": 60, "confirm_days": 2}
        result = breakout_filter.apply(df, params)
        assert result is not None
        assert "breakout_date" in result.details
        assert "breakout_index" in result.details
        # df_slice_end should be breakout_index + confirm_days
        assert result.df_slice_end == result.details["breakout_index"] + 2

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

    # --- Month filtering ---

    def _make_df_with_breakout_in_month(self, month: str) -> pd.DataFrame:
        """Return a 120-bar df whose breakout (days 60-69 at 110) lands in *month*."""
        n = 120
        # Anchor the last bar to the last business day of the given month
        year, mo = int(month[:4]), int(month[5:])
        end_date = pd.Timestamp(year=year, month=mo, day=28)  # always a valid day
        dates = pd.bdate_range(end=end_date, periods=n)
        close = np.full(n, 100.0)
        # Make bars 60-69 (relative to the 120-bar window) break out above 101.
        for i in range(60, 70):
            close[i] = 110.0
        high = close * 1.01
        return pd.DataFrame(
            {
                "open": close * 0.99,
                "high": high,
                "low": close * 0.98,
                "close": close,
                "volume": np.full(n, 1000),
            },
            index=dates,
        )

    def test_passes_when_breakout_in_target_month(self, breakout_filter):
        """Filter accepts a breakout whose date falls within breakout_month."""
        df = self._make_df_with_breakout_in_month("2026-05")
        # The breakout bar at index 60 should be in 2026-05 (or earlier depending on
        # calendar); confirm the filter still returns a result when the month matches.
        breakout_date_month = pd.Timestamp(df.index[60]).strftime("%Y-%m")
        params = {
            "breakout_days": 60,
            "confirm_days": 2,
            "breakout_month": breakout_date_month,
        }
        result = breakout_filter.apply(df, params)
        assert result is not None
        assert result.details["breakout_date"].startswith(breakout_date_month)

    def test_fails_when_breakout_not_in_target_month(self, breakout_filter):
        """Filter rejects a breakout whose date is outside the requested month."""
        df = self._make_df_with_breakout_in_month("2026-05")
        breakout_date_month = pd.Timestamp(df.index[60]).strftime("%Y-%m")
        # Request a *different* month — should not find a breakout.
        other_month = "2025-01" if breakout_date_month != "2025-01" else "2025-02"
        params = {
            "breakout_days": 60,
            "confirm_days": 2,
            "breakout_month": other_month,
        }
        result = breakout_filter.apply(df, params)
        assert result is None
