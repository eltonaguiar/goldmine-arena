# Price data schema

The backtest reads daily bars from CSV files written by `src/engine.py` (`yahoo()`, line 18).
The CSVs themselves are not in this repo (25 files, about 2 MB); this page describes them so a
reader can tell whether a finding is a data artefact.

## Files

One file per symbol, 25 in total, named after the Yahoo ticker with `=` replaced by `_`
(`EURUSD_X.csv`, `GC_F.csv`, `BTC_USD.csv`).

| Class | Symbols | Bars per file (2026-12-23 21:25Z cache) |
|---|---|---|
| EQUITY | AAPL MSFT NVDA AMZN JPM XOM | 1,253 |
| ETF | SPY QQQ IWM TLT GLD EEM | 1,253 |
| CRYPTO | BTC-USD ETH-USD SOL-USD ADA-USD | 1,825 |
| FOREX | EURUSD=X GBPUSD=X USDJPY=X AUDUSD=X | 1,298 |
| COMMODITY | GC=F CL=F NG=F ZC=F SI=F | 1,255-1,257 |

Range: 2021-12-27 to 2026-12-23 on the 2026-12-23 21:25Z cache (crypto starts 2021-12-25; FX rows are exchange-local dates, weekdays only). The arena drops the forming bar, so arena.json ends on the last closed bar of each class: EQUITY and ETF 2026-12-21, CRYPTO, FOREX and COMMODITY 2026-12-22.

## Columns

`,open,high,low,close,volume,adjclose` - the first column is the date, the rest are floats.

- `close` is the **adjusted** close (`adjclose` from Yahoo), because every family in the arena that
  uses a close uses total-return prices.
- `open`, `high`, `low` are raw prices multiplied by `adjclose / close`, so the bar is internally
  consistent: `low <= close <= high` and the intraday shape is preserved after dividend adjustment.
  Without that scaling, 1,097 of SPY's 1,254 bars had `close < low` (AAPL 645), which silently
  corrupts every range-based family.
- `adjclose` repeats `close` so a reader can see the factor.
- Futures are Yahoo front-month continuous series, **not** roll-adjusted: a contract switch appears
  as a price jump. COMEX gold on 2026-01-30 prints -10.8%, which is the open question in
  `BLOCKERS.md` N1.

## Known residue

Spot FX has no dividends, yet Yahoo's `adjclose` differs from `close` by a few bp on some bars.
After the scaling above, 87 of about 5,200 FX bars still sit marginally outside their own
high-low range (USD/JPY 33, EUR/USD 25, GBP/USD 17, AUD/USD 12). Equities, ETFs and futures have
none. See `BLOCKERS.md` N2.
