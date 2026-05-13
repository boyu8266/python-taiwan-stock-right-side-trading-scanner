---
name: tw-stock-scanner
description: Use when analyzing Taiwan stocks for right-side trading breakout candidates, screening TWSE/TPEX stocks with volume, price breakout, moving-average, or MACD conditions. Triggers on requests about Taiwan stock screening, right-side trading, breakout stock picks, price/volume analysis, or technical scans.
---

# Taiwan Stock Right-Side Trading Scanner

## Overview

CLI tool that scans all TWSE and TPEX stocks through a modular filter pipeline to find **high-confidence right-side trading breakout** candidates. All enabled filters must pass — AND logic, not scoring.

## When to Use

- User asks to scan or screen Taiwan stocks for trading opportunities
- User wants breakout candidates with volume confirmation
- User needs right-side (trend-following) entry signals
- User asks about Taiwan stock technical screening, breakout selection, or price/volume breakouts

## Quick Reference

```bash
# Basic scan (all 4 filters, minimum NT$100M daily trading amount)
python -m scanner --min-amount 100000000

# Relaxed scan (volume + MA only)
python -m scanner --min-amount 50000000 --disable macd --disable breakout

# Show progress bar
python -m scanner --min-amount 100000000 --progress

# List available filters
python -m scanner --list-filters
```

## Filters

| Filter | What it checks | Key params |
|--------|----------------|------------|
| `volume` | Daily amount ≥ threshold and volume surge ≥ ratio × 20-day average | `--min-amount`, `--volume-ratio` (default 1.5) |
| `breakout` | Close > N-day high, sustained for M days | `--breakout-days` (60), `--confirm-days` (2) |
| `ma_align` | 5MA > 20MA > 60MA + recent golden cross | `--ma-cross-within` (5 days) |
| `macd` | MACD golden cross + histogram flipped positive | `--macd-cross-within` (5 days) |

## Parameters

| Param | Description | Default |
|-------|-------------|---------|
| `--min-amount` | Minimum daily trading amount (NTD) | **Required** |
| `--volume-ratio` | Volume surge multiplier | 1.5 |
| `--breakout-days` | Lookback window for price high | 60 |
| `--confirm-days` | Days price must hold above breakout | 2 |
| `--ma-cross-within` | Maximum days since MA golden cross | 5 |
| `--macd-cross-within` | Maximum days since MACD histogram flip | 5 |
| `--disable FILTER` | Turn off a filter (repeatable) | — |
| `--progress` | Show tqdm progress bar | off |

## Output

JSON array to stdout. Each entry:

```json
{
  "symbol": "2330",
  "name": "TSMC",
  "exchange": "TWSE",
  "close": 580.0,
  "volume_amount": 2800000000,
  "triggered_filters": ["volume", "breakout", "ma_align", "macd"],
  "details": { "...": "per-filter metrics" }
}
```

## Interpreting Results

- **`volume_ratio > 2.0`** — strong market participation
- **`ma_cross_days_ago = 0-2`** — very fresh bullish crossover
- **`macd_histogram` just turned positive** — early momentum confirmation
- Fewer active filters via `--disable` means broader but lower-confidence results

## Common Usage Patterns

**Conservative (default):** all 4 filters with a high amount threshold — fewer results, higher confidence.

**Discovery mode:** disable breakout + MACD and lower the amount threshold — find stocks entering bullish MA alignment earlier.

**Backtest a single stock:** import the filters directly in Python and apply them to rolling DataFrame windows.

## Common Mistakes

- Setting `--min-amount` too low floods results with illiquid stocks
- `--ma-cross-within 5` is strict; try 10-15 for more candidates
- A full TWSE+TPEX scan may take 5-10 minutes because requests are rate-limited
- Results are point-in-time only; rerun daily for fresh signals
