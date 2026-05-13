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


class RecordsDfLen(Filter):
    """Records the length of the df it receives so tests can inspect it."""

    name = "records_df_len"
    description = "test"

    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        return FilterResult(filter_name=self.name, details={"received_len": len(df)})


class SlicesAt(Filter):
    """Returns a df_slice_end of *end* so the pipeline re-slices df for the next filter."""

    def __init__(self, end: int):
        self._end = end

    @property
    def name(self) -> str:
        return "slices_at"

    @property
    def description(self) -> str:
        return "test"

    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        return FilterResult(
            filter_name=self.name,
            details={"df_slice_end": self._end},
            df_slice_end=self._end,
        )


@pytest.fixture
def sample_df():
    dates = pd.bdate_range(end=pd.Timestamp.now(), periods=10)
    return pd.DataFrame({
        "open": [100] * 10,
        "high": [101] * 10,
        "low": [99] * 10,
        "close": [100] * 10,
        "volume": [1000] * 10,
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

    def test_result_includes_breakout_date(self, sample_df, sample_stock):
        """breakout_date is None when no breakout filter is present."""
        pipeline = Pipeline(filters=[AlwaysPass()])
        result = pipeline.evaluate(sample_stock, sample_df, {})
        assert "breakout_date" in result
        assert result["breakout_date"] is None

    def test_df_slice_end_re_anchors_subsequent_filters(self, sample_df, sample_stock):
        """A filter returning df_slice_end=5 makes the next filter see only 5 rows."""
        pipeline = Pipeline(filters=[SlicesAt(5), RecordsDfLen()])
        result = pipeline.evaluate(sample_stock, sample_df, {})
        assert result is not None
        assert result["details"]["records_df_len"]["received_len"] == 5

    def test_close_and_volume_reflect_sliced_df(self, sample_df, sample_stock):
        """close / volume_amount in the result reflect the sliced (breakout-date) df."""
        # Alter close of the last bar so we can distinguish sliced from full df.
        sample_df = sample_df.copy()
        sample_df.loc[sample_df.index[-1], "close"] = 999.0

        # Slice at index 5 → last bar is index 4 with close=100
        pipeline = Pipeline(filters=[SlicesAt(5), AlwaysPass()])
        result = pipeline.evaluate(sample_stock, sample_df, {})
        assert result is not None
        assert result["close"] == pytest.approx(100.0)
