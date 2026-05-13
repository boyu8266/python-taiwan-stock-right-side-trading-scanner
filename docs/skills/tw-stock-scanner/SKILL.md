---
name: tw-stock-scanner
description: Use when analyzing Taiwan stocks for right-side trading breakout candidates, screening TWSE/TPEX stocks with volume, price breakout, moving average, or MACD conditions. Triggers on requests about 台股篩選, 右側交易, 突破選股, 量價分析, 技術面掃描.
---

# Taiwan Stock Right-Side Trading Scanner

## Overview

CLI tool that scans all TWSE + TPEX stocks through a modular filter pipeline to find **high-confidence right-side trading breakout** candidates. All enabled filters must pass — AND logic, not scoring.

## When to Use

- User asks to scan/screen Taiwan stocks for trading opportunities
- User wants to find breakout candidates with volume confirmation
- User needs right-side (trend-following) entry signals
- User asks about 台股技術面篩選、右側交易、突破選股、量價突破

## Quick Reference

```bash
# Basic scan (all 4 filters, min 1億 daily amount)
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
|--------|---------------|------------|
| `volume` | Daily amount ≥ threshold AND volume surge ≥ ratio × 20-day avg | `--min-amount`, `--volume-ratio` (default 1.5) |
| `breakout` | Close > N-day high, sustained M days | `--breakout-days` (60), `--confirm-days` (2) |
| `ma_align` | 5MA > 20MA > 60MA + recent golden cross | `--ma-cross-within` (5 days) |
| `macd` | MACD golden cross + histogram flipped positive | `--macd-cross-within` (5 days) |

## Parameters

| Param | Description | Default |
|-------|-------------|---------|
| `--min-amount` | Min daily trading amount (NTD) | **Required** |
| `--volume-ratio` | Volume surge multiplier | 1.5 |
| `--breakout-days` | Lookback window for price high | 60 |
| `--confirm-days` | Days price must hold above breakout | 2 |
| `--ma-cross-within` | Max days since MA golden cross | 5 |
| `--macd-cross-within` | Max days since MACD histogram flip | 5 |
| `--disable FILTER` | Turn off a filter (repeatable) | — |
| `--progress` | Show tqdm progress bar | off |

## Output

JSON array to stdout. Each entry:
```json
{
  "symbol": "2327",
  "name": "國巨",
  "exchange": "TWSE",
  "close": 580.0,
  "volume_amount": 2800000000,
  "triggered_filters": ["volume", "breakout", "ma_align", "macd"],
  "details": { ... per-filter metrics ... }
}
```

## Interpreting Results

- **volume_ratio > 2.0** — strong institutional interest
- **ma_cross_days_ago = 0-2** — very fresh breakout start
- **macd_histogram** just turned positive — earliest confirmation
- Fewer triggered filters with `--disable` = broader but lower confidence

## Common Usage Patterns

**Conservative (default):** All 4 filters, high amount threshold — fewest results, highest confidence.

**Discovery mode:** Disable breakout + MACD, lower amount — find stocks entering bullish MA alignment early.

**Backtest a single stock:** Import filters directly in Python:
```python
from scanner.filters.volume import VolumeFilter
from scanner.filters.ma_align import MAAlignFilter
# Apply to a DataFrame window
```

## Common Mistakes

- Setting `--min-amount` too low floods results with illiquid stocks
- `--ma-cross-within 5` is strict; try 10-15 for more results
- Scanner takes ~5-10 min for full TWSE+TPEX scan (rate-limited)
- Results are point-in-time — re-run daily for fresh signals
