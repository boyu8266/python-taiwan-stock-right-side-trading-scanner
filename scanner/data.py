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
