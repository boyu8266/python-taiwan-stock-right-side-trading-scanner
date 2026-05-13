# 台股右側交易掃描器

掃描全台上市+上櫃股票，找出符合「高謹慎右側交易剛啟動」條件的標的。

## 安裝

```bash
pip install -e .
```

## 使用

```bash
# 掃描成交額 ≥ 1 億的股票（預設全部篩選器開啟）
python -m scanner --min-amount 100000000

# 顯示進度條
python -m scanner --min-amount 100000000 --progress

# 停用 MACD 篩選
python -m scanner --min-amount 100000000 --disable macd

# 列出所有篩選器
python -m scanner --list-filters
```

## 篩選器

| 名稱 | 說明 |
|------|------|
| `volume` | 成交額門檻 + 量能放大確認 |
| `breakout` | 價格突破近N日高點並站穩 |
| `ma_align` | 均線多頭排列 (5MA > 20MA > 60MA) + 近期金叉 |
| `macd` | MACD 金叉 + 柱狀體由負轉正 |

## 參數

| 參數 | 說明 | 預設 |
|------|------|------|
| `--min-amount` | 最低日成交額 (NTD) | 必填 |
| `--volume-ratio` | 量能放大倍數 | 1.5 |
| `--breakout-days` | 突破區間天數 | 60 |
| `--confirm-days` | 站穩確認天數 | 2 |
| `--ma-cross-within` | MA交叉容許天數 | 5 |
| `--macd-cross-within` | MACD交叉容許天數 | 5 |
| `--disable` | 停用篩選器 | — |
| `--progress` | 顯示進度條 | false |
