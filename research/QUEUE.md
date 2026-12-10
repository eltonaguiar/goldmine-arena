# Arena improvement queue

One family per daily run. A family is only DONE when it is in `arena.py`, the
number audit passes, and it has an out-of-sample reading.

Status legend: TODO | IN PROGRESS | DONE | DROP (with reason)

## Paper book — closed trade log
- closed trades at last review: **0** (opened 8, open 8)
- a trade counts as closed only when an exit rule fired on a *closed* bar

## Queue (source of rules & grids: research/families.md)

| # | Family | Rule one-liner | Portfolios | Status | IS Sharpe | OOS Sharpe | Verdict |
|---|---|---|---|---|---|---|---|
| 1 | AbsMom | rank by lb-day return, hold top-N that are also above SMA | 300 | TODO | | | |
| 2 | High52 | close within p% of L-day high and above fast SMA | 360 | TODO | | | |
| 3 | Keltner | close > EMA(n) + k·ATR(m), exit below EMA − xk·ATR | 450 | TODO | | | |
| 4 | IBS | (close−low)/(high−low) < t, exit when IBS > e | ~180 | TODO | | | |
| 5 | TSMOM | sign of lb-day return, vol-targeted weight | ~200 | TODO | | | |
| 6 | Pullback | uptrend + close at d-bar low + RSI(2)<b | ~300 | TODO | | | |
| 7 | GapFade | open g% below prior close, exit same day or h bars | ~60 | TODO | | | |
| 8 | Chandelier | breakout above entry_n high, exit peak − m·ATR | ~180 | TODO | | | |
| 9 | StochRev | %K crosses above %D while oversold | ~120 | TODO | | | |
| 10 | PairsZ | z-score of log(a/b) < −z, long weak leg | ~120 | TODO | | | |
| 11 | VolRegime | long only while realised vol is in its low percentile | ~90 | TODO | | | |
| 12 | InvVol | always long, weight ∝ 1/σ, weekly/monthly rebalance | ~48 | TODO | | | |

## Rules that do not change
- signals from **closed** bars only; the forming candle is never used
- fills at the **next bar's open**; 5 bps per side
- out-of-sample = bars after **2024-12-31**; never promote on in-sample
- `verify_numbers.py` must pass before any push

## Log
- 2026-12-10 · queue created from research/families.md; 8 paper positions open, 0 closed
