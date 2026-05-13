# AI Usage Guide: Taiwan Stock Right-Side Trading Scanner

> This document is for AI assistants. It explains how to use the `tw-stock-scanner` CLI tool and the related `tw-stock-scanner` skill.

## Overview

This is a Python CLI tool that scans all TWSE and TPEX stocks and uses a pipeline-based filter architecture to identify candidates where a high-confidence right-side trading move may be starting. Data comes from TradingView (`tvdatafeed`) and `twstock`.

## When to Use It

Use this tool when the user asks for any of the following:

- Scan Taiwan stocks for recent breakouts
- Find stocks with strong price and volume action
- Screen Taiwan stocks for right-side trading setups
- Find stocks whose moving averages just turned bullish
- Run a technical-analysis screen on Taiwan stocks
- Any request involving Taiwan stock technical screening, breakout ideas, or price/volume analysis

## How to Use the CLI

### Prerequisites

```bash
cd /path/to/tw-stock-scanner
pip install -e .
```

### Basic Scan

```bash
# Default: all four filters enabled, NT$100M trading amount threshold
python -m scanner --min-amount 100000000
```

### Adjusting Strictness

```bash
# Relaxed: only trading amount + moving averages (good for exploration)
python -m scanner --min-amount 50000000 --disable macd --disable breakout

# Wider crossover windows
python -m scanner --min-amount 100000000 --ma-cross-within 10 --macd-cross-within 10

# Stricter: require stronger volume expansion
python -m scanner --min-amount 500000000 --volume-ratio 2.0
```

### Working with Output

The CLI prints a JSON array to stdout. Common patterns:

```bash
# Save results to a file
python -m scanner --min-amount 100000000 > results.json

# Extract symbols with jq
python -m scanner --min-amount 100000000 | jq '.[].symbol'

# Count results
python -m scanner --min-amount 100000000 | jq 'length'
```

## Filter Reference

### Four Filters (all enabled by default, AND logic)

| Filter | Purpose | Key parameters |
|--------|---------|----------------|
| `volume` | Confirms meaningful market attention and capital inflow | `--min-amount` (required), `--volume-ratio` (default 1.5) |
| `breakout` | Confirms price breaking out of a trading range and holding above it | `--breakout-days` (default 60), `--confirm-days` (default 2) |
| `ma_align` | Bullish moving average alignment as a trend confirmation | `--ma-cross-within` (default 5 days) |
| `macd` | MACD confirmation that momentum is improving | `--macd-cross-within` (default 5 days) |

### Suggested Modes

- **High-conviction mode** (default): all four filters enabled → fewer results, higher confidence
- **Exploration mode**: disable `breakout` + `macd` → find earlier MA-based setups
- **Volume mode**: use only `volume` → find heavy-volume movers for the day

## How to Backtest a Single Stock

If the user wants to know when a single stock would have triggered historically:

```python
import pandas as pd
from tvdatafeed import TvDatafeed, Interval
from scanner.filters.volume import VolumeFilter
from scanner.filters.breakout import BreakoutFilter
from scanner.filters.ma_align import MAAlignFilter
from scanner.filters.macd import MACDFilter

# Download data
tv = TvDatafeed()
df = tv.get_hist(symbol="2327", exchange="TWSE",
                 interval=Interval.in_daily, n_bars=500)
df.columns = [c.lower() for c in df.columns]

# Configure filters and parameters
filters = [VolumeFilter(), BreakoutFilter(), MAAlignFilter(), MACDFilter()]
params = {
    "min_amount": 500_000_000,
    "volume_ratio": 1.5,
    "breakout_days": 60,
    "confirm_days": 2,
    "ma_cross_within": 5,
    "macd_cross_within": 5,
}

# Rolling-window backtest
for end_idx in range(120, len(df)):
    window = df.iloc[end_idx - 119:end_idx + 1]
    all_pass = all(f.apply(window, params) is not None for f in filters)
    if all_pass:
        print(f"Trigger date: {df.index[end_idx]}")
```

## Result Interpretation Guide

When presenting results, keep these points in mind:

1. **Higher `volume_ratio` is better** — values above 2.0 suggest unusually strong participation, possibly institutional
2. **Smaller `ma_cross_days_ago` is fresher** — 0-2 means the golden cross just happened
3. **`macd_histogram` just turned positive** — momentum may be starting rather than already overextended
4. **`range_high` from `breakout`** — can serve as a reference support or stop-loss level

## Risk Reminder

Always include a reminder like this when presenting results:

> ⚠️ This tool is for technical-analysis reference only and is not investment advice.
> - Technical indicators are lagging and past performance does not guarantee future results
> - Combine these signals with fundamental analysis and industry context
> - Use strict risk management and stop-loss discipline

## Relationship to the Skill

- **Skill** (`tw-stock-scanner`): installed at `~/.copilot/skills/tw-stock-scanner/`; helps the AI assistant decide when to use this tool and provides a quick reference
- **This document**: provides the full usage guide, backtesting workflow, result interpretation, and risk reminders
- **Together**: the skill answers “when should I use it?”, and this guide answers “how should I use it correctly?”
