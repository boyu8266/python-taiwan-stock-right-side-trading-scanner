"""CLI interface for the Taiwan stock scanner."""
import argparse
import json
import logging
import sys

from scanner.data import download_kline, get_stock_list
from scanner.filters import ALL_FILTERS
from scanner.models import StockInfo
from scanner.pipeline import Pipeline

try:
    from tvdatafeed import TvDatafeed
except ImportError:  # pragma: no cover - dependency should exist in production
    TvDatafeed = None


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


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="tw-scanner",
        description="台股右側交易掃描器 — 找出剛啟動的右側突破標的",
    )

    parser.add_argument(
        "--min-amount",
        type=_positive_float,
        help="最低日成交額 (NTD)，例如 100000000 代表 1 億",
    )
    parser.add_argument(
        "--volume-ratio",
        type=_positive_float,
        default=1.5,
        help="突破日量 / 20日均量 最低倍數 (預設: 1.5)",
    )
    parser.add_argument(
        "--breakout-days",
        type=_positive_int,
        default=60,
        help="突破區間天數 (預設: 60)",
    )
    parser.add_argument(
        "--confirm-days",
        type=_positive_int,
        default=2,
        help="突破後站穩確認天數 (預設: 2)",
    )
    parser.add_argument(
        "--ma-cross-within",
        type=_positive_int,
        default=5,
        help="均線交叉須在幾個交易日內發生 (預設: 5)",
    )
    parser.add_argument(
        "--macd-cross-within",
        type=_positive_int,
        default=5,
        help="MACD 交叉須在幾個交易日內發生 (預設: 5)",
    )
    parser.add_argument(
        "--disable",
        action="append",
        default=[],
        help="停用指定篩選器 (可多次使用，例如 --disable macd --disable breakout)",
    )
    parser.add_argument(
        "--list-filters",
        action="store_true",
        help="列出所有可用篩選器",
    )
    parser.add_argument(
        "--progress",
        action="store_true",
        help="顯示掃描進度條",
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
    }

    disabled = set(args.disable)
    filters = [filter_plugin for filter_plugin in ALL_FILTERS if filter_plugin.name not in disabled]

    if not filters:
        print("⚠️  所有篩選器都被停用了，沒有篩選條件。", file=sys.stderr)
        return

    pipeline = Pipeline(filters=filters)

    logging.info("啟用篩選器: %s", ", ".join(filter_plugin.name for filter_plugin in filters))

    stocks = get_stock_list()
    logging.info("取得 %d 檔股票", len(stocks))

    if TvDatafeed is None:
        raise RuntimeError("tvdatafeed is required to run the scanner")
    tv = TvDatafeed()

    iterator = stocks
    if args.progress:
        try:
            from tqdm import tqdm

            iterator = tqdm(stocks, desc="掃描中", unit="股")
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
            logging.info("✅ %s %s 通過所有篩選", stock.symbol, stock.name)

    print(json.dumps(results, ensure_ascii=False, indent=2))
    logging.info("掃描完成，共 %d 檔通過篩選", len(results))


if __name__ == "__main__":
    main()
