# AI 使用指南：台股右側交易掃描器

> 本文件供 AI 助手參考，說明如何使用 `tw-stock-scanner` CLI 工具與對應的 `tw-stock-scanner` skill。

## 概述

這是一個 Python CLI 工具，掃描台灣上市+上櫃全部股票，透過 Pipeline 過濾器架構找出「高謹慎右側交易剛啟動」的標的。數據來源為 TradingView（tvdatafeed）和 twstock。

## 何時使用

當使用者提出以下需求時，應使用此工具：

- 「幫我掃描台股有哪些剛突破的」
- 「找出量價齊揚的股票」
- 「右側交易選股」
- 「哪些股票均線剛多頭排列」
- 「技術面篩選台股」
- 任何涉及台股技術面篩選、突破選股、量價分析的請求

## 如何使用 CLI

### 前置條件

```bash
cd /path/to/tw-stock-scanner
pip install -e .
```

### 基本掃描

```bash
# 預設全部四個篩選器，成交額門檻 1 億
python -m scanner --min-amount 100000000
```

### 調整嚴謹度

```bash
# 寬鬆：只用成交額 + 均線（適合探索）
python -m scanner --min-amount 50000000 --disable macd --disable breakout

# 更寬鬆的交叉時間窗口
python -m scanner --min-amount 100000000 --ma-cross-within 10 --macd-cross-within 10

# 嚴格：提高量能要求
python -m scanner --min-amount 500000000 --volume-ratio 2.0
```

### 輸出處理

輸出為 JSON 陣列，直接到 stdout。可以這樣處理：

```bash
# 存檔
python -m scanner --min-amount 100000000 > results.json

# 用 jq 篩選
python -m scanner --min-amount 100000000 | jq '.[].symbol'

# 計算結果數量
python -m scanner --min-amount 100000000 | jq 'length'
```

## 篩選器說明

### 四個篩選器（預設全開，AND 邏輯）

| 篩選器 | 設計理念 | 關鍵參數 |
|--------|---------|---------|
| `volume` | 確認有足夠市場關注和資金進場 | `--min-amount`（必填）, `--volume-ratio`（預設 1.5） |
| `breakout` | 價格突破盤整區間且站穩 | `--breakout-days`（預設 60）, `--confirm-days`（預設 2） |
| `ma_align` | 均線多頭排列代表趨勢確立 | `--ma-cross-within`（預設 5 天） |
| `macd` | MACD 金叉確認動能轉強 | `--macd-cross-within`（預設 5 天） |

### 使用建議

- **高謹慎模式**（預設）：四個篩選器全開 → 結果少但信心高
- **探索模式**：停用 breakout + macd → 找早期均線轉強的股票
- **量能模式**：只用 volume → 找當日爆量股

## 如何為單一股票做回測

如果使用者想知道某檔股票歷史上何時會觸發條件：

```python
import pandas as pd
from tvdatafeed import TvDatafeed, Interval
from scanner.filters.volume import VolumeFilter
from scanner.filters.breakout import BreakoutFilter
from scanner.filters.ma_align import MAAlignFilter
from scanner.filters.macd import MACDFilter

# 下載數據
tv = TvDatafeed()
df = tv.get_hist(symbol="2327", exchange="TWSE",
                 interval=Interval.in_daily, n_bars=500)
df.columns = [c.lower() for c in df.columns]

# 設定篩選器與參數
filters = [VolumeFilter(), BreakoutFilter(), MAAlignFilter(), MACDFilter()]
params = {
    "min_amount": 500_000_000,
    "volume_ratio": 1.5,
    "breakout_days": 60,
    "confirm_days": 2,
    "ma_cross_within": 5,
    "macd_cross_within": 5,
}

# 滑動窗口回測
for end_idx in range(120, len(df)):
    window = df.iloc[end_idx - 119:end_idx + 1]
    all_pass = all(f.apply(window, params) is not None for f in filters)
    if all_pass:
        print(f"觸發日期: {df.index[end_idx]}")
```

## 結果解讀指引

當向使用者呈現結果時，應注意：

1. **volume_ratio 越高越好** — 2.0 以上代表明顯放量，可能有法人進場
2. **ma_cross_days_ago 越小越新** — 0-2 代表剛發生金叉，最早期訊號
3. **macd_histogram 剛轉正** — 代表動能剛啟動，尚未過熱
4. **breakout 的 range_high** — 可作為停損參考點（跌破即出場）

## 風險提醒

每次呈現結果時，務必附上以下提醒：

> ⚠️ 本工具僅供技術面參考，不構成投資建議。
> - 技術指標有滯後性，過去表現不代表未來結果
> - 建議搭配基本面分析、產業趨勢綜合判斷
> - 嚴設停損，控制風險

## 與 Skill 的關係

- **Skill**（`tw-stock-scanner`）：安裝在 `~/.copilot/skills/tw-stock-scanner/`，提供 AI 助手自動判斷何時該使用此工具的觸發條件和快速參考
- **本文件**：提供完整的使用教學、回測方法、結果解讀、風險提醒等詳細指引
- **兩者互補**：Skill 負責「何時觸發」，本文件負責「如何正確使用」
