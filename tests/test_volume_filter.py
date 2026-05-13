"""Tests for volume filter."""
import math

import pytest

from scanner.filters.volume import VolumeFilter
from tests.helpers import make_ohlcv


@pytest.fixture
def volume_filter():
    return VolumeFilter()


class TestVolumeFilter:
    def test_name(self, volume_filter):
        assert volume_filter.name == "volume"

    def test_passes_when_amount_and_ratio_met(self, volume_filter):
        """Last day has high volume and amount exceeds threshold."""
        df = make_ohlcv(
            n=30,
            base_close=100.0,
            base_volume=1000,
            volume_overrides={-1: 3000},
        )
        params = {"min_amount": 200_000, "volume_ratio": 1.5}
        result = volume_filter.apply(df, params)
        assert result is not None
        assert result.details["volume_ratio"] >= 1.5

    def test_fails_when_amount_below_threshold(self, volume_filter):
        """Amount is below min_amount."""
        df = make_ohlcv(n=30, base_close=10.0, base_volume=100)
        params = {"min_amount": 100_000, "volume_ratio": 1.5}
        result = volume_filter.apply(df, params)
        assert result is None

    def test_fails_when_volume_ratio_not_met(self, volume_filter):
        """Amount is fine but volume ratio is too low."""
        df = make_ohlcv(n=30, base_close=100.0, base_volume=10000)
        params = {"min_amount": 100_000, "volume_ratio": 1.5}
        result = volume_filter.apply(df, params)
        assert result is None

    def test_insufficient_data(self, volume_filter):
        """Very short history should not attempt a volume average."""
        df = make_ohlcv(n=5, base_close=100.0, base_volume=10000)
        params = {"min_amount": 100, "volume_ratio": 1.5}
        result = volume_filter.apply(df, params)
        assert result is None

    def test_requires_21_bars_for_20_day_average(self, volume_filter):
        """Need 20 prior bars plus the latest bar to compute the ratio."""
        params = {"min_amount": 100_000, "volume_ratio": 1.5}

        df_20 = make_ohlcv(
            n=20,
            base_close=100.0,
            base_volume=1000,
            volume_overrides={-1: 3000},
        )
        df_21 = make_ohlcv(
            n=21,
            base_close=100.0,
            base_volume=1000,
            volume_overrides={-1: 3000},
        )

        assert volume_filter.apply(df_20, params) is None
        assert volume_filter.apply(df_21, params) is not None

    def test_fails_when_average_volume_is_zero(self, volume_filter):
        """A zero 20-day average volume cannot produce a valid ratio."""
        df = make_ohlcv(
            n=21,
            base_close=100.0,
            base_volume=0,
            volume_overrides={-1: 5000},
        )
        params = {"min_amount": 100_000, "volume_ratio": 1.5}

        assert volume_filter.apply(df, params) is None

    def test_fails_when_last_bar_volume_is_nan(self, volume_filter):
        """Non-finite values should not produce a passing result."""
        df = make_ohlcv(n=21, base_close=100.0, base_volume=1000)
        df.loc[df.index[-1], "volume"] = math.nan
        params = {"min_amount": 100_000, "volume_ratio": 1.5}

        assert volume_filter.apply(df, params) is None

    def test_fails_when_last_bar_close_is_infinite(self, volume_filter):
        """Infinite values should not produce a passing result."""
        df = make_ohlcv(
            n=21,
            base_close=100.0,
            base_volume=1000,
            volume_overrides={-1: 3000},
        )
        df.loc[df.index[-1], "close"] = math.inf
        params = {"min_amount": 100_000, "volume_ratio": 1.5}

        assert volume_filter.apply(df, params) is None

    def test_fails_when_recent_history_contains_negative_volume(self, volume_filter):
        """Corrupt negative volume history should be rejected."""
        df = make_ohlcv(
            n=21,
            base_close=100.0,
            base_volume=1100,
            volume_overrides={-1: 3000},
        )
        df.loc[df.index[:10], "volume"] = -1000
        params = {"min_amount": 100_000, "volume_ratio": 1.5}

        assert volume_filter.apply(df, params) is None
