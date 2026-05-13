"""Integration test — full pipeline with mocked data sources."""
import json
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

from scanner.cli import main


def make_bullish_df(n: int = 120) -> pd.DataFrame:
    """Stock with a recent breakout and momentum confirmation."""
    dates = pd.bdate_range(end=pd.Timestamp.now(), periods=n)

    close = np.concatenate([np.full(100, 100.0), np.linspace(100, 140, 20)])
    volume = np.concatenate([np.full(n - 1, 100_000), [500_000]])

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


def make_bullish_df_for_month(month: str, n: int = 120) -> pd.DataFrame:
    """Bullish df whose breakout falls inside *month*.

    The df ends at the last business day of *month*.  The breakout happens in
    the final 10 bars so that the breakout date is guaranteed to land in the
    target month, regardless of ``n``.
    """
    year, mo = int(month[:4]), int(month[5:])
    end_date = pd.Timestamp(year=year, month=mo, day=28)
    dates = pd.bdate_range(end=end_date, periods=n)

    # Flat base for first (n-10) bars then break out in last 10 bars.
    # This ensures the breakout bars land in the target month.
    close = np.concatenate([np.full(n - 10, 100.0), np.full(10, 110.0)])
    volume = np.full(n, 100_000)

    return pd.DataFrame(
        {
            "open": close * 0.99,
            "high": close * 1.01,
            "low": close * 0.98,
            "close": close,
            "volume": volume,
        },
        index=dates,
    )


MOCK_STOCKS = [
    {"symbol": "9999", "name": "Test Bullish Stock", "exchange": "TWSE"},
    {"symbol": "8888", "name": "Test Flat Stock", "exchange": "TWSE"},
]


@patch("scanner.cli.get_stock_list_from_tv")
def test_full_pipeline_finds_bullish_stock(mock_stock_list_tv, capsys):
    mock_stock_list_tv.return_value = MOCK_STOCKS

    bullish_df = make_bullish_df()
    flat_df = make_flat_df()

    def fake_download(symbol, exchange, n_bars=120, **kwargs):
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

    symbols = [r["symbol"] for r in results]
    assert "9999" in symbols
    assert "8888" not in symbols
    # Result must carry breakout_date from the breakout filter
    bullish_result = next(r for r in results if r["symbol"] == "9999")
    assert bullish_result["breakout_date"] is not None


@patch("scanner.cli.get_stock_list_from_tv")
def test_disable_filters(mock_stock_list_tv, capsys):
    mock_stock_list_tv.return_value = MOCK_STOCKS

    flat_df = make_flat_df()
    flat_df_high_vol = flat_df.copy()
    flat_df_high_vol["volume"] = 10_000_000
    flat_df_high_vol.loc[flat_df_high_vol.index[-1], "volume"] = 20_000_000

    def fake_download(symbol, exchange, n_bars=120, **kwargs):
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
    assert len(results) == 2


@patch("scanner.cli.get_stock_list_from_tv")
def test_month_filter_returns_breakout_in_target_month(mock_stock_list_tv, capsys):
    """--month restricts results to stocks that broke out in that calendar month."""
    target_month = "2026-01"
    mock_stock_list_tv.return_value = [
        {"symbol": "7777", "name": "In-Month Breakout", "exchange": "TWSE"},
        {"symbol": "6666", "name": "Wrong Month", "exchange": "TWSE"},
    ]

    in_month_df = make_bullish_df_for_month(target_month)
    wrong_month_df = make_bullish_df_for_month("2025-06")

    def fake_download(symbol, exchange, n_bars=120, **kwargs):
        if symbol == "7777":
            return in_month_df
        return wrong_month_df

    with patch("scanner.cli.download_kline", side_effect=fake_download):
        main([
            "--min-amount", "1",
            "--volume-ratio", "1.0",
            "--month", target_month,
            "--disable", "ma_align",
            "--disable", "macd",
        ])

    captured = capsys.readouterr()
    results = json.loads(captured.out)

    symbols = [r["symbol"] for r in results]
    assert "7777" in symbols
    assert "6666" not in symbols

    # Verify breakout_date is inside the target month
    in_month_result = next(r for r in results if r["symbol"] == "7777")
    assert in_month_result["breakout_date"].startswith(target_month)


@patch("scanner.cli.get_stock_list")
@patch("scanner.cli.get_stock_list_from_tv")
def test_fallback_to_get_stock_list_when_tv_fails(mock_tv, mock_fallback, capsys):
    """When TradingView pre-filter returns empty, cli falls back to get_stock_list."""
    mock_tv.return_value = []  # simulate TV API failure
    mock_fallback.return_value = MOCK_STOCKS

    flat_df = make_flat_df()
    flat_df_high_vol = flat_df.copy()
    flat_df_high_vol["volume"] = 10_000_000
    flat_df_high_vol.loc[flat_df_high_vol.index[-1], "volume"] = 20_000_000

    with patch("scanner.cli.download_kline", return_value=flat_df_high_vol):
        main([
            "--min-amount", "1",
            "--disable", "breakout",
            "--disable", "ma_align",
            "--disable", "macd",
        ])

    mock_tv.assert_called_once_with(1.0)
    mock_fallback.assert_called_once()
    results = json.loads(capsys.readouterr().out)
    assert len(results) == 2
