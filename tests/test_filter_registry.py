"""Tests for filter registry."""
from scanner.filters import ALL_FILTERS, get_filter


def test_all_filters_has_four():
    assert len(ALL_FILTERS) == 4


def test_all_filter_names():
    names = {f.name for f in ALL_FILTERS}
    assert names == {"volume", "breakout", "ma_align", "macd"}


def test_get_filter_by_name():
    f = get_filter("volume")
    assert f.name == "volume"


def test_get_filter_unknown_returns_none():
    f = get_filter("nonexistent")
    assert f is None
