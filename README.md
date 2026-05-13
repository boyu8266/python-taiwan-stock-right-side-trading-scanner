# Taiwan Stock Right-Side Trading Scanner

Scan all TWSE and TPEX stocks to find candidates that match a high-confidence right-side breakout setup that is just getting started.

## Installation

```bash
pip install -e .
```

## Usage

```bash
# Scan stocks with daily trading amount >= NT$100M (all filters enabled by default)
python -m scanner --min-amount 100000000

# Show a progress bar
python -m scanner --min-amount 100000000 --progress

# Disable the MACD filter
python -m scanner --min-amount 100000000 --disable macd

# List all available filters
python -m scanner --list-filters
```

## Filters

| Name | Description |
|------|-------------|
| `volume` | Trading amount threshold + volume surge confirmation |
| `breakout` | Price breakout above N-day high with confirmation |
| `ma_align` | Bullish MA alignment (5MA > 20MA > 60MA) + recent golden cross |
| `macd` | MACD golden cross + histogram flip to positive |

## Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--min-amount` | Minimum daily trading amount (NTD) | Required |
| `--volume-ratio` | Volume surge multiplier | 1.5 |
| `--breakout-days` | Breakout lookback window | 60 |
| `--confirm-days` | Breakout confirmation days | 2 |
| `--ma-cross-within` | Allowed days since the MA crossover | 5 |
| `--macd-cross-within` | Allowed days since the MACD crossover | 5 |
| `--disable` | Disable a filter | — |
| `--progress` | Show a progress bar | false |
