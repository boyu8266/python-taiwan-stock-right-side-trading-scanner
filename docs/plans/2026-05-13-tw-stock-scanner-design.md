# Taiwan Stock Right-Side Trading Scanner — Design Document

## Overview

This is a Python CLI tool that scans all TWSE and TPEX stocks and identifies candidates that match a high-confidence right-side trading setup that appears to be just starting.

## Data Sources

- **Stock universe**: `twstock` (`twstock.twse` + `twstock.tpex`)
- **Daily candlestick data**: `tvdatafeed` (TradingView), daily interval, 120 bars per stock
- **Trading amount**: estimated as `close × volume`

## Architecture: Pipeline Filters

```
Stock list → twstock coarse filter by trading amount → tvdatafeed daily bars → Filter pipeline → JSON output
```

### Pipeline Behavior

A stock is included only if every enabled filter passes. All four filters are enabled by default.

## Filters

### 1. `volume` — trading amount filter

- Latest trading day `amount` ≥ `--min-amount` (user supplied, no default)
- Breakout-day volume ≥ 20-day average volume × `--volume-ratio` (default 1.5)

### 2. `breakout` — price breakout

- Closing price > highest price over the previous `--breakout-days` (default 60) sessions
- The latest `--confirm-days` (default 2) closes all remain above that level

### 3. `ma_align` — bullish moving average alignment

- `5MA > 20MA > 60MA`
- The 5MA crosses above the 20MA within the latest `--ma-cross-within` (default 5) trading days

### 4. `macd` — MACD confirmation

- MACD line (EMA12 − EMA26) is above the signal line (EMA9 of MACD)
- Histogram flips from negative to positive within the latest `--macd-cross-within` (default 5) trading days

## CLI Interface

```bash
# Default high-conviction scan
python -m scanner --min-amount 100000000

# Custom filter combination
python -m scanner --min-amount 50000000 --disable macd --disable breakout

# List available filters
python -m scanner --list-filters
```

### CLI Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--min-amount` | Minimum daily trading amount (NTD) | Required |
| `--volume-ratio` | Breakout-day volume / 20-day average multiplier | 1.5 |
| `--breakout-days` | Breakout lookback window | 60 |
| `--confirm-days` | Breakout confirmation days | 2 |
| `--ma-cross-within` | Allowed days since MA crossover | 5 |
| `--macd-cross-within` | Allowed days since MACD crossover | 5 |
| `--disable` | Disable a named filter (repeatable) | — |
| `--progress` | Show tqdm progress bar | false |

## Output Format

The CLI prints JSON:

```json
[
  {
    "symbol": "2330",
    "name": "TSMC",
    "exchange": "TWSE",
    "close": 850.0,
    "volume_amount": 35000000000,
    "triggered_filters": ["volume", "breakout", "ma_align", "macd"],
    "details": {
      "volume_ratio": 2.1,
      "breakout_high_days": 60,
      "ma_cross_days_ago": 3,
      "macd_histogram": 1.25
    }
  }
]
```

## Project Structure

```
tw-stock-scanner/
 pyproject.toml
 scanner/
   ├── __init__.py
   ├── __main__.py
   ├── cli.py
   ├── data.py
   ├── filters/
   │   ├── __init__.py
   │   ├── base.py
   │   ├── volume.py
   │   ├── breakout.py
   │   ├── ma_align.py
   │   └── macd.py
   └── pipeline.py
 README.md
```

## Error Handling

- Single-stock download failure → log a warning and skip
- `tvdatafeed` connection failure → retry up to 3 times with increasing delay
- Insufficient data (`< 60` bars) → skip

## Performance Notes

1. Use `twstock` trading amount for a coarse first-pass filter before downloading price history
2. Expect roughly 200-400 stocks to remain after coarse filtering
3. Pause 0.5-1 seconds between requests to reduce the risk of blocking
4. `--progress` displays a tqdm progress bar

## Dependencies

- `tvdatafeed` — TradingView data
- `twstock` — Taiwan stock universe and latest quote data
- `pandas` — data processing
- `tqdm` — optional progress bar
