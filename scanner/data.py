"""Data layer — stock list from twstock, K-line from yfinance."""
import logging

import pandas as pd

logger = logging.getLogger(__name__)

_EXCHANGE_SUFFIX = {
    "TWSE": ".TW",
    "TPEX": ".TWO",
}


def get_stock_list() -> list[dict]:
    """Get all TWSE + TPEX stock symbols and names from twstock.

    Returns a list of dicts: {"symbol": "2330", "name": "TSMC", "exchange": "TWSE"}
    """
    import twstock

    stocks = []
    for code, info in twstock.codes.items():
        if info.type != "股票":  # "股票" is the twstock API value for common stocks.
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
    tv=None,  # kept for API compatibility; unused
    retry: int = 3,
    delay: float = 0.5,
) -> pd.DataFrame | None:
    """Download daily K-line data from Yahoo Finance via yfinance.

    Args:
        symbol: Stock code, e.g. "2330"
        exchange: "TWSE" (→ suffix .TW) or "TPEX" (→ suffix .TWO)
        n_bars: Approximate number of bars to fetch (mapped to a yfinance period)
        tv: Unused — kept so callers don't need updating.
        retry: Number of retries on failure
        delay: Seconds to wait between retries

    Returns:
        OHLCV DataFrame or None on failure.
        Columns: open, high, low, close, volume (all lowercase).
        Index: timezone-naive DatetimeIndex, sorted ascending.
    """
    import time
    import yfinance as yf

    suffix = _EXCHANGE_SUFFIX.get(exchange, ".TW")
    ticker_str = f"{symbol}{suffix}"

    # Map n_bars to a yfinance period string (daily bars ≈ trading days).
    if n_bars <= 60:
        period = "3mo"
    elif n_bars <= 120:
        period = "6mo"
    else:
        period = "1y"

    for attempt in range(retry):
        try:
            if attempt > 0:
                time.sleep(delay * attempt)
            t = yf.Ticker(ticker_str)
            df = t.history(period=period, interval="1d", auto_adjust=True)
            if df is None or df.empty:
                logger.warning("%s: empty data returned", ticker_str)
                return None

            # Normalise columns and drop dividend/split columns.
            df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
            df.columns = ["open", "high", "low", "close", "volume"]

            # Strip timezone so the rest of the pipeline works with plain dates.
            if df.index.tz is not None:
                df.index = df.index.tz_localize(None)

            df = df.sort_index()
            return df.iloc[-n_bars:]  # keep only the last n_bars rows
        except Exception as e:
            logger.warning(
                "%s: attempt %d failed (%s)",
                ticker_str, attempt + 1, e,
            )

    logger.error("%s: all %d attempts failed", ticker_str, retry)
    return None
