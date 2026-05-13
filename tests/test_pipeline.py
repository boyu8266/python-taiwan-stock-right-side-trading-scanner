"""Tests for the pipeline orchestrator."""
import pandas as pd
import pytest

from scanner.filters.base import Filter
from scanner.models import FilterResult, StockInfo
from scanner.pipeline import Pipeline


class AlwaysPass(Filter):
    name = "always_pass"
    description = "test"

    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        return FilterResult(filter_name=self.name, details={"test": True})


class AlwaysFail(Filter):
    name = "always_fail"
    description = "test"

    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        return None


@pytest.fixture
def sample_df():
    dates = pd.bdate_range(end=pd.Timestamp.now(), periods=5)
    return pd.DataFrame({
        "open": [100] * 5,
        "high": [101] * 5,
        "low": [99] * 5,
        "close": [100] * 5,
        "volume": [1000] * 5,
    }, index=dates)


@pytest.fixture
def sample_stock():
    return StockInfo(symbol="2330", name="台積電", exchange="TWSE")


class TestPipeline:
    def test_all_pass(self, sample_df, sample_stock):
        pipeline = Pipeline(filters=[AlwaysPass(), AlwaysPass()])
        result = pipeline.evaluate(sample_stock, sample_df, {})
        assert result is not None
        assert result["symbol"] == "2330"
        assert len(result["triggered_filters"]) == 2

    def test_one_fails(self, sample_df, sample_stock):
        pipeline = Pipeline(filters=[AlwaysPass(), AlwaysFail()])
        result = pipeline.evaluate(sample_stock, sample_df, {})
        assert result is None

    def test_empty_pipeline_passes(self, sample_df, sample_stock):
        pipeline = Pipeline(filters=[])
        result = pipeline.evaluate(sample_stock, sample_df, {})
        assert result is not None

    def test_result_includes_details(self, sample_df, sample_stock):
        pipeline = Pipeline(filters=[AlwaysPass()])
        result = pipeline.evaluate(sample_stock, sample_df, {})
        assert "details" in result
        assert "always_pass" in result["details"]
