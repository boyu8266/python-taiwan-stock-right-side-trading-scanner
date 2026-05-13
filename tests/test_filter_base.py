"""Tests for filter base class and data models."""
import pandas as pd
import pytest

from scanner.filters.base import Filter, FilterResult
from scanner.models import StockInfo


def test_filter_result_creation():
    result = FilterResult(filter_name="volume", details={"volume_ratio": 2.1})
    assert result.filter_name == "volume"
    assert result.details["volume_ratio"] == 2.1


def test_stock_info_creation():
    info = StockInfo(symbol="2330", name="台積電", exchange="TWSE")
    assert info.symbol == "2330"
    assert info.name == "台積電"
    assert info.exchange == "TWSE"


def test_filter_is_abstract():
    with pytest.raises(TypeError):
        Filter()  # type: ignore


def test_concrete_filter_must_implement_apply():
    class IncompleteFilter(Filter):
        name = "test"
        description = "test filter"

    with pytest.raises(TypeError):
        IncompleteFilter()  # type: ignore


def test_concrete_filter_must_define_name_and_description():
    class MissingNameFilter(Filter):
        description = "missing name"

        def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
            return None

    class MissingDescriptionFilter(Filter):
        name = "missing-description"

        def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
            return None

    with pytest.raises(TypeError):
        MissingNameFilter()  # type: ignore

    with pytest.raises(TypeError):
        MissingDescriptionFilter()  # type: ignore


def test_concrete_filter_works():
    class PassFilter(Filter):
        name = "pass"
        description = "always passes"

        def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
            return FilterResult(filter_name=self.name, details={})

    f = PassFilter()
    assert f.name == "pass"
    result = f.apply(pd.DataFrame(), {})
    assert result is not None
    assert result.filter_name == "pass"
