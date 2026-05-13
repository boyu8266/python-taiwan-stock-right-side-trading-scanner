# Taiwan Stock Right-Side Trading Scanner

Scan TWSE and TPEX stocks to find candidates that match a high-confidence right-side breakout setup that is just getting started.

## How It Works

1. **Pre-filter** — A single API call to the TradingView Screener returns only stocks that exceed the `--min-amount` trading threshold (~50 stocks at NT$5B), eliminating ~97% of the universe before any K-line data is downloaded.
2. **K-line download** — Daily OHLCV data is fetched from Yahoo Finance (via `yfinance`) for each pre-filtered stock.
3. **Pipeline filters** — Each stock is evaluated against a chain of technical filters (breakout, MA alignment, MACD, volume surge). All filters must pass.

If the TradingView Screener API is unavailable, the scanner falls back to the full TWSE+TPEX stock list from `twstock`.

## Installation

```bash
pip install -e .
```

## Usage

```bash
# Recommended: NT$5B threshold yields ~50 liquid stocks to scan
python -m scanner --min-amount 5000000000

# Show a progress bar
python -m scanner --min-amount 5000000000 --progress

# Disable the MACD filter
python -m scanner --min-amount 5000000000 --disable macd

# Only report breakouts that occurred in a specific month
python -m scanner --min-amount 5000000000 --month 2026-05

# List all available filters
python -m scanner --list-filters
```

## Filters

| Name | Description |
|------|-------------|
| `breakout` | Price breakout above N-day high with confirmation hold |
| `volume` | Trading amount threshold + volume surge on breakout day |
| `ma_align` | Bullish MA alignment (5MA > 20MA > 60MA) + recent golden cross |
| `macd` | MACD golden cross + histogram flip to positive |

## Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--min-amount` | Minimum daily trading amount in NTD | Required |
| `--volume-ratio` | Volume surge multiplier vs 20-day average | 1.5 |
| `--breakout-days` | Lookback window for breakout high | 60 |
| `--confirm-days` | Days price must hold above breakout level | 2 |
| `--ma-cross-within` | Max trading days since the MA golden cross | 5 |
| `--macd-cross-within` | Max trading days since the MACD golden cross | 5 |
| `--month` | Only report breakouts in this month (YYYY-MM) | — |
| `--disable` | Disable a named filter (repeatable) | — |
| `--progress` | Show a progress bar | false |

## Choosing `--min-amount`

The TradingView Screener pre-filter uses `--min-amount` to cut the universe before downloading any K-line data. Approximate stock counts based on recent data:

| Threshold | Approx. stocks passing |
|-----------|------------------------|
| NT$1B | ~170 |
| NT$3B | ~80 |
| NT$5B | ~50 ✅ recommended |
| NT$10B | ~20 |

Daily trading volumes fluctuate, so exact counts vary day to day.

