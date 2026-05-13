# 台股右側交易掃描器 — 設計文件

## 概述

Python CLI 工具，掃描全台上市+上櫃股票，找出符合「高謹慎右側交易剛啟動」條件的標的。

## 數據來源

- **股票清單**：`twstock`（上市 `twstock.twse` + 上櫃 `twstock.tpex`）
- **K 線數據**：`tvdatafeed`（TradingView），日 K，每檔取 120 根
- **成交額**：`close × volume` 估算

## 架構：Pipeline 過濾器

```
股票清單 → twstock 粗篩成交額 → tvdatafeed 下載 K 線 → Filter Pipeline → JSON 輸出
```

### Pipeline 運作

所有啟用的 Filter 必須全部通過，才列入結果。預設啟用全部四個。

## 篩選器

### ① volume — 成交額篩選

- 最近交易日 `amount` ≥ `--min-amount`（用戶指定，無預設）
- 突破日成交量 ≥ 近 20 日均量 × `--volume-ratio`（預設 1.5）

### ② breakout — 價格突破

- 收盤價 > 過去 `--breakout-days`（預設 60）日最高價
- 近 `--confirm-days`（預設 2）日皆站穩在該高點之上

### ③ ma_align — 均線多頭排列

- 5MA > 20MA > 60MA
- 5MA 上穿 20MA 發生在最近 `--ma-cross-within`（預設 5）個交易日內

### ④ macd — MACD 確認

- MACD 線（EMA12 − EMA26）在 Signal 線（MACD 的 EMA9）之上
- 柱狀體由負轉正，發生在最近 `--macd-cross-within`（預設 5）日內

## CLI 介面

```bash
# 預設三重確認
python -m scanner --min-amount 100000000

# 自訂篩選器組合
python -m scanner --min-amount 50000000 --disable macd --disable breakout

# 列出可用篩選器
python -m scanner --list-filters
```

### CLI 參數

| 參數 | 說明 | 預設 |
|------|------|------|
| `--min-amount` | 最低日成交額（NTD） | 必填 |
| `--volume-ratio` | 突破日量/20日均量倍數 | 1.5 |
| `--breakout-days` | 突破區間天數 | 60 |
| `--confirm-days` | 站穩確認天數 | 2 |
| `--ma-cross-within` | MA 交叉容許天數 | 5 |
| `--macd-cross-within` | MACD 交叉容許天數 | 5 |
| `--disable` | 停用指定篩選器（可多次使用） | — |
| `--progress` | 顯示進度條 | false |

## 輸出格式

CLI 輸出 JSON：

```json
[
  {
    "symbol": "2330",
    "name": "台積電",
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

## 專案結構

```
tw-stock-scanner/
├── pyproject.toml
├── scanner/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── data.py
│   ├── filters/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── volume.py
│   │   ├── breakout.py
│   │   ├── ma_align.py
│   │   └── macd.py
│   └── pipeline.py
└── README.md
```

## 錯誤處理

- 單股下載失敗 → log warning，skip
- tvdatafeed 連線失敗 → 重試 3 次，間隔遞增
- 數據不足（< 60 根 K 棒）→ skip

## 效能優化

1. 先用 twstock 取當日成交額粗篩（不通過的不下載 K 線）
2. 預估粗篩後約 200-400 檔需下載 K 線
3. 每次請求間隔 0.5-1 秒避免封鎖
4. `--progress` 顯示 tqdm 進度條

## 依賴

- `tvdatafeed` — TradingView 數據
- `twstock` — 台股清單與當日行情
- `pandas` — 數據處理
- `tqdm` — 進度條（選用）
