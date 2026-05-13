"""CLI interface for the Taiwan stock scanner."""
import argparse
import json
import logging
import re
import sys

from scanner.data import download_kline, get_stock_list
from scanner.filters import ALL_FILTERS
from scanner.models import StockInfo
from scanner.pipeline import Pipeline

try:
    from tvdatafeed import TvDatafeed
except ImportError:  # pragma: no cover - dependency should exist in production
    TvDatafeed = None

_MONTH_RE = re.compile(r"^\d{4}-\d{2}$")


def _positive_float(value: str) -> float:
    parsed = float(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return parsed


def _positive_int(value: str) -> int:
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return parsed


def _month(value: str) -> str:
    if not _MONTH_RE.match(value):
        raise argparse.ArgumentTypeError("must be in YYYY-MM format, e.g. 2026-05")
    return value


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="tw-scanner",
        description="Taiwan stock right-side trading scanner — find breakout candidates just starting to move",
    )

    parser.add_argument(
        "--min-amount",
        type=_positive_float,
        help="Minimum daily trading amount (NTD), e.g. 100000000 = NT$100M",
    )
    parser.add_argument(
        "--volume-ratio",
        type=_positive_float,
        default=1.5,
        help="Minimum breakout-day volume / 20-day average volume ratio (default: 1.5)",
    )
    parser.add_argument(
        "--breakout-days",
        type=_positive_int,
        default=60,
        help="Lookback window for breakout highs (default: 60)",
    )
    parser.add_argument(
        "--confirm-days",
        type=_positive_int,
        default=2,
        help="Days the price must hold above the breakout level (default: 2)",
    )
    parser.add_argument(
        "--ma-cross-within",
        type=_positive_int,
        default=5,
        help="Maximum trading days since the MA crossover (default: 5)",
    )
    parser.add_argument(
        "--macd-cross-within",
        type=_positive_int,
        default=5,
        help="Maximum trading days since the MACD crossover (default: 5)",
    )
    parser.add_argument(
        "--month",
        type=_month,
        default=None,
        help="Only report breakouts that occurred in this month, e.g. 2026-05",
    )
    parser.add_argument(
        "--disable",
        action="append",
        default=[],
        help="Disable a specific filter (repeatable, e.g. --disable macd --disable breakout)",
    )
    parser.add_argument(
        "--list-filters",
        action="store_true",
        help="List all available filters",
    )
    parser.add_argument(
        "--progress",
        action="store_true",
        help="Show a scan progress bar",
    )

    args = parser.parse_args(argv)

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
        for filter_plugin in ALL_FILTERS:
            print(f"  {filter_plugin.name:12s} — {filter_plugin.description}")
        return

    params = {
        "min_amount": args.min_amount,
        "volume_ratio": args.volume_ratio,
        "breakout_days": args.breakout_days,
        "confirm_days": args.confirm_days,
        "ma_cross_within": args.ma_cross_within,
        "macd_cross_within": args.macd_cross_within,
        "breakout_month": args.month,
    }

    disabled = set(args.disable)
    filters = [filter_plugin for filter_plugin in ALL_FILTERS if filter_plugin.name not in disabled]

    if not filters:
        print("⚠️  All filters are disabled; no screening criteria remain.", file=sys.stderr)
        return

    pipeline = Pipeline(filters=filters)

    logging.info("Enabled filters: %s", ", ".join(filter_plugin.name for filter_plugin in filters))
    if args.month:
        logging.info("Scanning for breakouts in month: %s", args.month)

    stocks = get_stock_list()
    logging.info("Found %d stocks", len(stocks))

    if TvDatafeed is None:
        raise RuntimeError("tvdatafeed is required to run the scanner")
    tv = TvDatafeed()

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

    print(json.dumps(results, ensure_ascii=False, indent=2))
    logging.info("Scan complete, %d stocks passed", len(results))


if __name__ == "__main__":
    main()
