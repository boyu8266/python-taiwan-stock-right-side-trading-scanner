# Taiwan Stock Right-Side Trading Scanner — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Python CLI tool that scans all TWSE/TPEX stocks and identifies right-side trading breakout candidates using a modular filter pipeline.

**Architecture:** Pipeline filter architecture — stock list from twstock, K-line data from tvdatafeed, passed through a chain of independently toggleable filters (volume, breakout, MA alignment, MACD). All enabled filters must pass for a stock to appear in output.

**Tech Stack:** Python 3.11+, tvdatafeed, twstock, pandas, tqdm, pytest

---

## Task 1: Project Scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `scanner/__init__.py`
- Create: `scanner/__main__.py`
- Create: `scanner/filters/__init__.py`

**Step 1: Create `pyproject.toml`**

```toml
[project]
name = "tw-stock-scanner"
version = "0.1.0"
description = "Taiwan stock right-side trading breakout scanner"
requires-python = ">=3.11"
dependencies = [
    "tvdatafeed>=2.1.0",
    "twstock>=1.3.1",
    "pandas>=2.0.0",
    "tqdm>=4.65.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "pytest-cov>=4.0.0",
]

[project.scripts]
tw-scanner = "scanner.cli:main"
```

**Step 2: Create directory structure and init files**

```bash
mkdir -p scanner/filters tests
```

`scanner/__init__.py`:
```python
"""Taiwan stock right-side trading breakout scanner."""
```

`scanner/__main__.py`:
```python
"""Allow running as `python -m scanner`."""
from scanner.cli import main

if __name__ == "__main__":
    main()
```

`scanner/filters/__init__.py`:
```python
"""Modular filter plugins for the scanner pipeline."""
```

**Step 3: Install dependencies**

```bash
pip install -e ".[dev]"
```

Expected: Successful install with all dependencies resolved.

**Step 4: Verify structure**

```bash
python -c "import scanner; print('OK')"
```

Expected: `OK`

**Step 5: Commit**

```bash
git add pyproject.toml scanner/ tests/
git commit -m "feat: scaffold project structure and dependencies"
```

---

## Task 2: Filter Base Class & Data Models

**Files:**
- Create: `scanner/models.py`
- Create: `scanner/filters/base.py`
- Create: `tests/test_filter_base.py`

**Step 1: Write the failing test**

`tests/test_filter_base.py`:
```python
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
    info = StockInfo(symbol="2330", name="TSMC", exchange="TWSE")
    assert info.symbol == "2330"
    assert info.name == "TSMC"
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
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_filter_base.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'scanner.filters.base'`

**Step 3: Write `scanner/models.py`**

```python
"""Data models for the scanner."""
from dataclasses import dataclass, field


@dataclass
class StockInfo:
    """Basic stock metadata."""
    symbol: str
    name: str
    exchange: str  # "TWSE" or "TPEX"


@dataclass
class FilterResult:
    """Result from a filter that passed."""
    filter_name: str
    details: dict = field(default_factory=dict)
```

**Step 4: Write `scanner/filters/base.py`**

```python
"""Abstract base class for all filters."""
from abc import ABC, abstractmethod

import pandas as pd

from scanner.models import FilterResult


class Filter(ABC):
    """Base class for pipeline filters.

    Subclasses must define `name`, `description`, and implement `apply()`.
    `apply()` returns a FilterResult if the stock passes, or None if it doesn't.
    """
    name: str
    description: str

    @abstractmethod
    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        """Evaluate a stock's DataFrame against this filter.

        Args:
            df: OHLCV DataFrame with columns: open, high, low, close, volume.
                Index is datetime. Sorted ascending (oldest first).
            params: CLI parameters dict.

        Returns:
            FilterResult if the stock passes this filter, None otherwise.
        """
        ...
```

**Step 5: Run test to verify it passes**

```bash
pytest tests/test_filter_base.py -v
```

Expected: All 5 tests PASS.

**Step 6: Commit**

```bash
git add scanner/models.py scanner/filters/base.py tests/test_filter_base.py
git commit -m "feat: add filter base class and data models"
```

---

## Task 3: Volume Filter

**Files:**
- Create: `scanner/filters/volume.py`
- Create: `tests/test_volume_filter.py`
- Create: `tests/helpers.py`

**Step 1: Create test helper for generating OHLCV DataFrames**

`tests/helpers.py`:
```python
"""Test helpers for generating stock DataFrames."""
import pandas as pd
import numpy as np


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

    df = pd.DataFrame({
        "open": close * 0.99,
        "high": close * 1.01,
        "low": close * 0.98,
        "close": close,
        "volume": volume,
    }, index=dates)

    return df
```

**Step 2: Write the failing test**

`tests/test_volume_filter.py`:
```python
"""Tests for volume filter."""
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
        # Base: close=100, volume=1000 → amount=100,000
        # Last day: close=100, volume=3000 → amount=300,000, ratio=3.0
        df = make_ohlcv(n=30, base_close=100.0, base_volume=1000,
                        volume_overrides={-1: 3000})
        params = {"min_amount": 200_000, "volume_ratio": 1.5}
        result = volume_filter.apply(df, params)
        assert result is not None
        assert result.details["volume_ratio"] >= 1.5

    def test_fails_when_amount_below_threshold(self, volume_filter):
        """Amount is below min_amount."""
        df = make_ohlcv(n=30, base_close=10.0, base_volume=100)
        # amount = 10 * 100 = 1,000 — way below threshold
        params = {"min_amount": 100_000, "volume_ratio": 1.5}
        result = volume_filter.apply(df, params)
        assert result is None

    def test_fails_when_volume_ratio_not_met(self, volume_filter):
        """Amount is fine but volume ratio is too low."""
        # Uniform volume — ratio is ~1.0
        df = make_ohlcv(n=30, base_close=100.0, base_volume=10000)
        params = {"min_amount": 100_000, "volume_ratio": 1.5}
        result = volume_filter.apply(df, params)
        assert result is None

    def test_insufficient_data(self, volume_filter):
        """Less than 20 bars — can't compute 20-day avg."""
        df = make_ohlcv(n=5, base_close=100.0, base_volume=10000)
        params = {"min_amount": 100, "volume_ratio": 1.5}
        result = volume_filter.apply(df, params)
        assert result is None
```

**Step 3: Run test to verify it fails**

```bash
pytest tests/test_volume_filter.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'scanner.filters.volume'`

**Step 4: Implement `scanner/filters/volume.py`**

```python
"""Volume filter — checks trading amount and volume surge."""
import pandas as pd

from scanner.filters.base import Filter
from scanner.models import FilterResult


class VolumeFilter(Filter):
    name = "volume"
    description = "Trading amount threshold + volume surge confirmation"

    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        min_amount = params.get("min_amount", 0)
        volume_ratio_threshold = params.get("volume_ratio", 1.5)

        if len(df) < 20:
            return None

        # Estimate amount = close × volume
        df = df.copy()
        df["amount"] = df["close"] * df["volume"]

        last_amount = df["amount"].iloc[-1]
        if last_amount < min_amount:
            return None

        # Volume ratio: last day volume / 20-day average volume
        avg_volume_20 = df["volume"].iloc[-21:-1].mean()
        if avg_volume_20 == 0:
            return None

        volume_ratio = df["volume"].iloc[-1] / avg_volume_20
        if volume_ratio < volume_ratio_threshold:
            return None

        return FilterResult(
            filter_name=self.name,
            details={
                "last_amount": float(last_amount),
                "volume_ratio": round(float(volume_ratio), 2),
            },
        )
```

**Step 5: Run test to verify it passes**

```bash
pytest tests/test_volume_filter.py -v
```

Expected: All 5 tests PASS.

**Step 6: Commit**

```bash
git add scanner/filters/volume.py tests/test_volume_filter.py tests/helpers.py
git commit -m "feat: add volume filter with amount threshold and volume ratio"
```

---

## Task 4: Breakout Filter

**Files:**
- Create: `scanner/filters/breakout.py`
- Create: `tests/test_breakout_filter.py`

**Step 1: Write the failing test**

`tests/test_breakout_filter.py`:
```python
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
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_breakout_filter.py -v
```

Expected: FAIL — `ModuleNotFoundError`

**Step 3: Implement `scanner/filters/breakout.py`**

```python
"""Breakout filter — checks price breaking above N-day high."""
import pandas as pd

from scanner.filters.base import Filter
from scanner.models import FilterResult


class BreakoutFilter(Filter):
    name = "breakout"
    description = "Price breakout above N-day high with confirmation"

    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        breakout_days = params.get("breakout_days", 60)
        confirm_days = params.get("confirm_days", 2)

        required_bars = breakout_days + confirm_days
        if len(df) < required_bars:
            return None

        # The "range" is the breakout_days bars BEFORE the confirm window
        confirm_start = len(df) - confirm_days
        range_end = confirm_start
        range_start = range_end - breakout_days

        range_high = df["high"].iloc[range_start:range_end].max()

        # All bars in the confirm window must close above range_high
        confirm_closes = df["close"].iloc[confirm_start:]
        if (confirm_closes > range_high).all():
            return FilterResult(
                filter_name=self.name,
                details={
                    "breakout_high_days": breakout_days,
                    "range_high": round(float(range_high), 2),
                    "confirm_closes": [round(float(c), 2) for c in confirm_closes],
                },
            )

        return None
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/test_breakout_filter.py -v
```

Expected: All 5 tests PASS.

**Step 5: Commit**

```bash
git add scanner/filters/breakout.py tests/test_breakout_filter.py
git commit -m "feat: add breakout filter with N-day high and confirmation"
```

---

## Task 5: Moving Average Alignment Filter

**Files:**
- Create: `scanner/filters/ma_align.py`
- Create: `tests/test_ma_align_filter.py`

**Step 1: Write the failing test**

`tests/test_ma_align_filter.py`:
```python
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
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_ma_align_filter.py -v
```

Expected: FAIL — `ModuleNotFoundError`

**Step 3: Implement `scanner/filters/ma_align.py`**

```python
"""Moving average alignment filter — checks bullish MA arrangement."""
import pandas as pd

from scanner.filters.base import Filter
from scanner.models import FilterResult


class MAAlignFilter(Filter):
    name = "ma_align"
    description = "Bullish MA alignment (5MA > 20MA > 60MA) + recent golden cross"

    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        ma_cross_within = params.get("ma_cross_within", 5)

        if len(df) < 60:
            return None

        df = df.copy()
        df["ma5"] = df["close"].rolling(5).mean()
        df["ma20"] = df["close"].rolling(20).mean()
        df["ma60"] = df["close"].rolling(60).mean()

        # Drop NaN rows from rolling
        df = df.dropna(subset=["ma5", "ma20", "ma60"])
        if len(df) < 2:
            return None

        last = df.iloc[-1]

        # Check bullish alignment: 5MA > 20MA > 60MA
        if not (last["ma5"] > last["ma20"] > last["ma60"]):
            return None

        # Check 5MA crossed above 20MA within recent N days
        # Find the most recent crossover: where ma5 went from <= ma20 to > ma20
        recent = df.iloc[-(ma_cross_within + 1):]
        if len(recent) < 2:
            return None

        cross_found = False
        cross_days_ago = None
        for i in range(1, len(recent)):
            prev = recent.iloc[i - 1]
            curr = recent.iloc[i]
            if prev["ma5"] <= prev["ma20"] and curr["ma5"] > curr["ma20"]:
                cross_days_ago = len(recent) - 1 - i
                cross_found = True

        if not cross_found:
            return None

        return FilterResult(
            filter_name=self.name,
            details={
                "ma5": round(float(last["ma5"]), 2),
                "ma20": round(float(last["ma20"]), 2),
                "ma60": round(float(last["ma60"]), 2),
                "ma_cross_days_ago": cross_days_ago,
            },
        )
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/test_ma_align_filter.py -v
```

Expected: All 5 tests PASS.

**Step 5: Commit**

```bash
git add scanner/filters/ma_align.py tests/test_ma_align_filter.py
git commit -m "feat: add MA alignment filter with bullish crossover detection"
```

---

## Task 6: MACD Filter

**Files:**
- Create: `scanner/filters/macd.py`
- Create: `tests/test_macd_filter.py`

**Step 1: Write the failing test**

`tests/test_macd_filter.py`:
```python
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
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_macd_filter.py -v
```

Expected: FAIL — `ModuleNotFoundError`

**Step 3: Implement `scanner/filters/macd.py`**

```python
"""MACD filter — checks for golden cross and histogram flip."""
import pandas as pd

from scanner.filters.base import Filter
from scanner.models import FilterResult


class MACDFilter(Filter):
    name = "macd"
    description = "MACD golden cross + histogram flip to positive"

    def apply(self, df: pd.DataFrame, params: dict) -> FilterResult | None:
        macd_cross_within = params.get("macd_cross_within", 5)

        # Need at least 35 bars for EMA26 + signal to stabilize
        if len(df) < 35:
            return None

        df = df.copy()
        df["ema12"] = df["close"].ewm(span=12, adjust=False).mean()
        df["ema26"] = df["close"].ewm(span=26, adjust=False).mean()
        df["macd_line"] = df["ema12"] - df["ema26"]
        df["signal"] = df["macd_line"].ewm(span=9, adjust=False).mean()
        df["histogram"] = df["macd_line"] - df["signal"]

        last = df.iloc[-1]

        # MACD line must be above signal line
        if last["macd_line"] <= last["signal"]:
            return None

        # Histogram must be positive
        if last["histogram"] <= 0:
            return None

        # Check histogram flipped from negative to positive within N days
        recent = df.iloc[-(macd_cross_within + 1):]
        if len(recent) < 2:
            return None

        flip_found = False
        for i in range(1, len(recent)):
            prev_hist = recent["histogram"].iloc[i - 1]
            curr_hist = recent["histogram"].iloc[i]
            if prev_hist <= 0 < curr_hist:
                flip_found = True
                break

        if not flip_found:
            return None

        return FilterResult(
            filter_name=self.name,
            details={
                "macd_line": round(float(last["macd_line"]), 4),
                "signal_line": round(float(last["signal"]), 4),
                "macd_histogram": round(float(last["histogram"]), 4),
            },
        )
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/test_macd_filter.py -v
```

Expected: All 5 tests PASS.

**Step 5: Commit**

```bash
git add scanner/filters/macd.py tests/test_macd_filter.py
git commit -m "feat: add MACD filter with golden cross and histogram flip"
```

---

## Task 7: Filter Registry

**Files:**
- Modify: `scanner/filters/__init__.py`
- Create: `tests/test_filter_registry.py`

**Step 1: Write the failing test**

`tests/test_filter_registry.py`:
```python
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
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_filter_registry.py -v
```

Expected: FAIL — `ImportError`

**Step 3: Update `scanner/filters/__init__.py`**

```python
"""Modular filter plugins for the scanner pipeline."""
from scanner.filters.base import Filter
from scanner.filters.volume import VolumeFilter
from scanner.filters.breakout import BreakoutFilter
from scanner.filters.ma_align import MAAlignFilter
from scanner.filters.macd import MACDFilter

ALL_FILTERS: list[Filter] = [
    VolumeFilter(),
    BreakoutFilter(),
    MAAlignFilter(),
    MACDFilter(),
]


def get_filter(name: str) -> Filter | None:
    """Look up a filter by name."""
    for f in ALL_FILTERS:
        if f.name == name:
            return f
    return None
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/test_filter_registry.py -v
```

Expected: All 4 tests PASS.

**Step 5: Commit**

```bash
git add scanner/filters/__init__.py tests/test_filter_registry.py
git commit -m "feat: add filter registry with lookup by name"
```

---

## Task 8: Pipeline Orchestrator

**Files:**
- Create: `scanner/pipeline.py`
- Create: `tests/test_pipeline.py`

**Step 1: Write the failing test**

`tests/test_pipeline.py`:
```python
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
    return StockInfo(symbol="2330", name="TSMC", exchange="TWSE")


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
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_pipeline.py -v
```

Expected: FAIL — `ModuleNotFoundError`

**Step 3: Implement `scanner/pipeline.py`**

```python
"""Pipeline orchestrator — runs stocks through a chain of filters."""
from typing import Any

import pandas as pd

from scanner.filters.base import Filter
from scanner.models import StockInfo


class Pipeline:
    """Runs a stock's data through all enabled filters.

    All filters must pass for the stock to be included in results.
    """

    def __init__(self, filters: list[Filter]):
        self.filters = filters

    def evaluate(
        self, stock: StockInfo, df: pd.DataFrame, params: dict
    ) -> dict[str, Any] | None:
        """Evaluate a single stock against all filters.

        Returns a result dict if all filters pass, None otherwise.
        """
        triggered = []
        details = {}

        for f in self.filters:
            result = f.apply(df, params)
            if result is None:
                return None
            triggered.append(result.filter_name)
            details[result.filter_name] = result.details

        return {
            "symbol": stock.symbol,
            "name": stock.name,
            "exchange": stock.exchange,
            "close": float(df["close"].iloc[-1]) if len(df) > 0 else None,
            "volume_amount": float(df["close"].iloc[-1] * df["volume"].iloc[-1]) if len(df) > 0 else None,
            "triggered_filters": triggered,
            "details": details,
        }
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/test_pipeline.py -v
```

Expected: All 4 tests PASS.

**Step 5: Commit**

```bash
git add scanner/pipeline.py tests/test_pipeline.py
git commit -m "feat: add pipeline orchestrator"
```

---

## Task 9: Data Layer

**Files:**
- Create: `scanner/data.py`

**Step 1: Implement `scanner/data.py`**

This task does not use TDD because it wraps external APIs (tvdatafeed, twstock) which require network access. We test it via integration in Task 11.

```python
"""Data layer — stock list from twstock, K-line from tvdatafeed."""
import logging
import time

import pandas as pd

logger = logging.getLogger(__name__)


def get_stock_list() -> list[dict]:
    """Get all TWSE + TPEX stock symbols and names from twstock.

    Returns a list of dicts: {"symbol": "2330", "name": "TSMC", "exchange": "TWSE"}
    """
    import twstock

    stocks = []
    for code, info in twstock.codes.items():
        # info is a named tuple with fields: type, code, name, ISIN, start, market, group, CFI
        # twstock uses the literal value "股票" for common stocks.
        if info.type != "股票":
            continue
        exchange = "TWSE" if info.market == "上市" else "TPEX"  # "上市" means TWSE-listed in twstock data.
        stocks.append({
            "symbol": code,
            "name": info.name,
            "exchange": exchange,
        })

    logger.info("Found %d stocks (TWSE + TPEX)", len(stocks))
    return stocks


def download_kline(
    symbol: str,
    exchange: str,
    n_bars: int = 120,
    tv=None,
    retry: int = 3,
    delay: float = 0.5,
) -> pd.DataFrame | None:
    """Download daily K-line data from TradingView via tvdatafeed.

    Args:
        symbol: Stock code, e.g. "2330"
        exchange: "TWSE" or "TPEX"
        n_bars: Number of bars to fetch
        tv: TvDatafeed instance (created if None)
        retry: Number of retries on failure
        delay: Seconds to wait between requests

    Returns:
        OHLCV DataFrame or None on failure.
    """
    if tv is None:
        from tvdatafeed import TvDatafeed
        tv = TvDatafeed()

    from tvdatafeed import Interval

    for attempt in range(retry):
        try:
            time.sleep(delay)
            df = tv.get_hist(
                symbol=symbol,
                exchange=exchange,
                interval=Interval.in_daily,
                n_bars=n_bars,
            )
            if df is not None and not df.empty:
                # Normalize column names to lowercase
                df.columns = [c.lower() for c in df.columns]
                return df
            logger.warning("%s.%s: empty data returned", symbol, exchange)
            return None
        except Exception as e:
            wait = delay * (attempt + 1)
            logger.warning(
                "%s.%s: attempt %d failed (%s), retrying in %.1fs",
                symbol, exchange, attempt + 1, e, wait,
            )
            time.sleep(wait)

    logger.error("%s.%s: all %d attempts failed", symbol, exchange, retry)
    return None
```

**Step 2: Commit**

```bash
git add scanner/data.py
git commit -m "feat: add data layer (twstock stock list + tvdatafeed K-line)"
```

---

## Task 10: CLI Interface

**Files:**
- Create: `scanner/cli.py`
- Create: `tests/test_cli.py`

**Step 1: Write the failing test**

`tests/test_cli.py`:
```python
"""Tests for CLI argument parsing."""
import pytest

from scanner.cli import parse_args


class TestParseArgs:
    def test_min_amount_required(self):
        with pytest.raises(SystemExit):
            parse_args([])

    def test_basic_args(self):
        args = parse_args(["--min-amount", "100000000"])
        assert args.min_amount == 100_000_000

    def test_defaults(self):
        args = parse_args(["--min-amount", "1"])
        assert args.volume_ratio == 1.5
        assert args.breakout_days == 60
        assert args.confirm_days == 2
        assert args.ma_cross_within == 5
        assert args.macd_cross_within == 5
        assert args.disable == []
        assert args.progress is False

    def test_disable_filters(self):
        args = parse_args(["--min-amount", "1", "--disable", "macd", "--disable", "breakout"])
        assert args.disable == ["macd", "breakout"]

    def test_list_filters(self):
        args = parse_args(["--list-filters"])
        assert args.list_filters is True

    def test_custom_params(self):
        args = parse_args([
            "--min-amount", "500000000",
            "--volume-ratio", "2.0",
            "--breakout-days", "90",
            "--confirm-days", "3",
            "--ma-cross-within", "10",
            "--macd-cross-within", "7",
            "--progress",
        ])
        assert args.min_amount == 500_000_000
        assert args.volume_ratio == 2.0
        assert args.breakout_days == 90
        assert args.confirm_days == 3
        assert args.ma_cross_within == 10
        assert args.macd_cross_within == 7
        assert args.progress is True
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_cli.py -v
```

Expected: FAIL — `ModuleNotFoundError`

**Step 3: Implement `scanner/cli.py`**

```python
"""CLI interface for the Taiwan stock scanner."""
import argparse
import json
import logging
import sys

from scanner.data import download_kline, get_stock_list
from scanner.filters import ALL_FILTERS
from scanner.models import StockInfo
from scanner.pipeline import Pipeline


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="tw-scanner",
        description="Taiwan stock right-side trading scanner — find breakout candidates just starting to move",
    )

    parser.add_argument(
        "--min-amount", type=float,
        help="Minimum daily trading amount (NTD), e.g. 100000000 = NT$100M",
    )
    parser.add_argument(
        "--volume-ratio", type=float, default=1.5,
        help="Minimum breakout-day volume / 20-day average volume ratio (default: 1.5)",
    )
    parser.add_argument(
        "--breakout-days", type=int, default=60,
        help="Lookback window for breakout highs (default: 60)",
    )
    parser.add_argument(
        "--confirm-days", type=int, default=2,
        help="Days the price must hold above the breakout level (default: 2)",
    )
    parser.add_argument(
        "--ma-cross-within", type=int, default=5,
        help="Maximum trading days since the MA crossover (default: 5)",
    )
    parser.add_argument(
        "--macd-cross-within", type=int, default=5,
        help="Maximum trading days since the MACD crossover (default: 5)",
    )
    parser.add_argument(
        "--disable", action="append", default=[],
        help="Disable a specific filter (repeatable, e.g. --disable macd --disable breakout)",
    )
    parser.add_argument(
        "--list-filters", action="store_true",
        help="List all available filters",
    )
    parser.add_argument(
        "--progress", action="store_true",
        help="Show a scan progress bar",
    )

    args = parser.parse_args(argv)

    # --min-amount is required unless --list-filters is used
    if not args.list_filters and args.min_amount is None:
        parser.error("--min-amount is required")

    return args


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    if args.list_filters:
        for f in ALL_FILTERS:
            print(f"  {f.name:12s} — {f.description}")
        return

    # Build params dict from args
    params = {
        "min_amount": args.min_amount,
        "volume_ratio": args.volume_ratio,
        "breakout_days": args.breakout_days,
        "confirm_days": args.confirm_days,
        "ma_cross_within": args.ma_cross_within,
        "macd_cross_within": args.macd_cross_within,
    }

    # Build filter list (exclude disabled)
    disabled = set(args.disable)
    filters = [f for f in ALL_FILTERS if f.name not in disabled]

    if not filters:
        print("⚠️  All filters are disabled; no screening criteria remain.", file=sys.stderr)
        return

    pipeline = Pipeline(filters=filters)

    logging.info(
        "Enabled filters: %s", ", ".join(f.name for f in filters)
    )

    # Get stock list
    stocks = get_stock_list()
    logging.info("Found %d stocks", len(stocks))

    # Initialize tvdatafeed once
    from tvdatafeed import TvDatafeed
    tv = TvDatafeed()

    # Optionally use tqdm
    iterator = stocks
    if args.progress:
        try:
            from tqdm import tqdm
            iterator = tqdm(stocks, desc="Scanning", unit="stock")
        except ImportError:
            logging.warning("tqdm not installed, progress bar disabled")

    results = []
    for stock_dict in iterator:
        stock = StockInfo(**stock_dict)

        df = download_kline(stock.symbol, stock.exchange, n_bars=120, tv=tv)
        if df is None:
            continue

        result = pipeline.evaluate(stock, df, params)
        if result is not None:
            results.append(result)
            logging.info("✅ %s %s passed all filters", stock.symbol, stock.name)

    # Output JSON
    print(json.dumps(results, ensure_ascii=False, indent=2))
    logging.info("Scan complete, %d stocks passed", len(results))


if __name__ == "__main__":
    main()
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/test_cli.py -v
```

Expected: All 6 tests PASS.

**Step 5: Commit**

```bash
git add scanner/cli.py scanner/__main__.py tests/test_cli.py
git commit -m "feat: add CLI interface with argparse"
```

---

## Task 11: Integration Smoke Test

**Files:**
- Create: `tests/test_integration.py`

**Step 1: Write integration test (mocked external APIs)**

`tests/test_integration.py`:
```python
"""Integration test — full pipeline with mocked data sources."""
import json
from unittest.mock import patch, MagicMock

import numpy as np
import pandas as pd
import pytest

from scanner.cli import main


def make_bullish_df(n: int = 120) -> pd.DataFrame:
    """Stock with strong bullish breakout — should pass all filters."""
    dates = pd.bdate_range(end=pd.Timestamp.now(), periods=n)

    # Flat for 80 days at 100, then rises to 140 over 40 days
    close = np.concatenate([np.full(80, 100.0), np.linspace(100, 140, 40)])
    # Volume is moderate, but spikes at the end
    volume = np.concatenate([np.full(110, 100_000), np.full(10, 500_000)])

    return pd.DataFrame({
        "open": close * 0.99,
        "high": close * 1.01,
        "low": close * 0.98,
        "close": close,
        "volume": volume,
    }, index=dates)


def make_flat_df(n: int = 120) -> pd.DataFrame:
    """Flat stock — should fail filters."""
    dates = pd.bdate_range(end=pd.Timestamp.now(), periods=n)
    close = np.full(n, 100.0)
    return pd.DataFrame({
        "open": close,
        "high": close * 1.001,
        "low": close * 0.999,
        "close": close,
        "volume": np.full(n, 1000),
    }, index=dates)


MOCK_STOCKS = [
    {"symbol": "9999", "name": "Test Bullish Stock", "exchange": "TWSE"},
    {"symbol": "8888", "name": "Test Flat Stock", "exchange": "TWSE"},
]


@patch("scanner.cli.TvDatafeed")
@patch("scanner.cli.get_stock_list")
def test_full_pipeline_finds_bullish_stock(mock_stock_list, mock_tv_cls, capsys):
    mock_stock_list.return_value = MOCK_STOCKS

    bullish_df = make_bullish_df()
    flat_df = make_flat_df()

    mock_tv = MagicMock()
    mock_tv_cls.return_value = mock_tv

    def fake_download(symbol, exchange, n_bars=120, tv=None, **kwargs):
        if symbol == "9999":
            return bullish_df
        return flat_df

    with patch("scanner.cli.download_kline", side_effect=fake_download):
        main([
            "--min-amount", "1000000",
            "--volume-ratio", "1.5",
            "--ma-cross-within", "30",
            "--macd-cross-within", "20",
        ])

    captured = capsys.readouterr()
    results = json.loads(captured.out)

    # The bullish stock should pass; the flat stock should not
    symbols = [r["symbol"] for r in results]
    assert "9999" in symbols
    assert "8888" not in symbols


@patch("scanner.cli.TvDatafeed")
@patch("scanner.cli.get_stock_list")
def test_disable_filters(mock_stock_list, mock_tv_cls, capsys):
    mock_stock_list.return_value = MOCK_STOCKS

    flat_df = make_flat_df()
    flat_df_high_vol = flat_df.copy()
    flat_df_high_vol["volume"] = 10_000_000

    mock_tv = MagicMock()
    mock_tv_cls.return_value = mock_tv

    def fake_download(symbol, exchange, n_bars=120, tv=None, **kwargs):
        return flat_df_high_vol

    with patch("scanner.cli.download_kline", side_effect=fake_download):
        main([
            "--min-amount", "1",
            "--disable", "breakout",
            "--disable", "ma_align",
            "--disable", "macd",
        ])

    captured = capsys.readouterr()
    results = json.loads(captured.out)
    # With only volume filter, both high-volume stocks pass
    assert len(results) == 2
```

**Step 2: Run integration test**

```bash
pytest tests/test_integration.py -v
```

Expected: All 2 tests PASS.

**Step 3: Run full test suite**

```bash
pytest --tb=short -q
```

Expected: All tests pass (approximately 25 tests).

**Step 4: Commit**

```bash
git add tests/test_integration.py
git commit -m "test: add integration smoke tests with mocked data"
```

---

## Task 12: README

**Files:**
- Create: `README.md`

**Step 1: Write README**

```markdown
# Taiwan Stock Right-Side Trading Scanner

Scan all TWSE and TPEX stocks to find candidates that match a high-confidence right-side breakout setup that is just getting started.

## Installation

```bash
pip install -e .
```

## Usage

```bash
# Scan stocks with daily trading amount >= NT$100M (all filters enabled by default)
python -m scanner --min-amount 100000000

# Show a progress bar
python -m scanner --min-amount 100000000 --progress

# Disable the MACD filter
python -m scanner --min-amount 100000000 --disable macd

# List all available filters
python -m scanner --list-filters
```

## Filters

| Name | Description |
|------|------|
| `volume` | Trading amount threshold + volume surge confirmation |
| `breakout` | Price breakout above N-day high with confirmation |
| `ma_align` | Bullish MA alignment + recent golden cross |
| `macd` | MACD golden cross + histogram flip positive |

## Parameters

| Parameter | Description | Default |
|------|------|------|
| `--min-amount` | Minimum daily trading amount (NTD) | Required |
| `--volume-ratio` | Volume surge multiplier | 1.5 |
| `--breakout-days` | Breakout lookback window | 60 |
| `--confirm-days` | Breakout confirmation days | 2 |
| `--ma-cross-within` | Allowed days since the MA crossover | 5 |
| `--macd-cross-within` | Allowed days since the MACD crossover | 5 |
| `--disable` | Disable a filter | — |
| `--progress` | Show a progress bar | false |
```

**Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add README with usage instructions"
```

---

## Summary

| Task | Description | Tests |
|------|-------------|-------|
| 1 | Project scaffolding | — |
| 2 | Filter base class & data models | 5 |
| 3 | Volume filter | 5 |
| 4 | Breakout filter | 5 |
| 5 | MA alignment filter | 5 |
| 6 | MACD filter | 5 |
| 7 | Filter registry | 4 |
| 8 | Pipeline orchestrator | 4 |
| 9 | Data layer | — |
| 10 | CLI interface | 6 |
| 11 | Integration smoke test | 2 |
| 12 | README | — |
