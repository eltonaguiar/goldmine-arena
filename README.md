# goldmine-arena

A paper-money strategy lab: 2,450 backtested configurations across five asset classes, a live
$500 book, and a number audit that must pass before anything is published.

- Arena: https://eltonaguiar.github.io/goldmine-arena/
- $500 candlestick book: https://eltonaguiar.github.io/goldmine-arena/simple.html
- Blocker prompts for a web AI: https://eltonaguiar.github.io/goldmine-arena/prompts.html
- Blockers in text: [BLOCKERS.md](BLOCKERS.md)

## Layout

| Path | What it is |
|---|---|
| `index.html` | The arena page (built, 1.4 MB, embeds `arena.json`) |
| `simple.html` | The $500 paper book page |
| `prompts.html` | Copy-a-prompt page for the open blockers |
| `src/engine.py` | Yahoo fetch, strategy signals, next-open fills, costs, metrics |
| `src/arena.py` | Parameter grids, 2,450 portfolios, composite score, `arena.json` |
| `src/live_book.py` | The $500 book: entry/exit rules, marks, closed trades |
| `src/ledger.py` | Backtest round-trip ledger |
| `src/verify_numbers.py` | Number audit: every published figure recomputed from source |
| `src/build_page.py`, `src/simple.py`, `src/mk_simple_page.py` | Page builders |
| `src/refresh.sh` | One refresh: refetch -> rebuild -> audit -> lint -> publish |
| `src/ci/js_lint.py` | Same JS syntax gate the Pages build runs |
| `research/audit.md` | Engine correctness audit (severity, file:line, fix) |
| `research/families.md` | 12 strategy families with exact rules and grids |
| `research/filters.md` | Filter/ranking/haircut spec |
| `research/QUEUE.md` | Work queue, one family per day |
| `data/schema.md` | Price CSV schema and known data residue |
| `samples/` | Real rows: `arena_top20.json`, `live.json`, `ledger_sample.json`, `gates.json` |
| `src/samples_top20.py` | Rebuilds `samples/arena_top20.json` + `gates_summary.json` from `arena.json` + `research/gates.json` |

## Where the gate numbers come from

`samples/gates_summary.json` (built from `research/gates.json` on the refresh VM) holds every gate reading —
per-family PBO, DSR, 5-of-6 folds, the 20 bps re-price, plus PBO by class — computed by
`src/validate.py` and `src/cv_validate.py` on this snapshot:

- `series_all.npz` (4,107,283 bytes, sha256 `9947349846f1b998307a90575d948de70b05f99f31f5c6ef3f8c1ac196f6b554`)
  is the return/turnover cache written by `src/arena.py`. It is **not** committed because it is
  rebuilt from the committed `data/*.json` on every refresh: `python3 src/arena.py` regenerates
  it, and `research/gates.json` records the readings taken from this build.
- So a reader without the binary can still see the PBO the page quotes: per class and per family,
  8 CSCV blocks. There is no per-portfolio PBO in this build — `samples/arena_top20.json` carries
  `pbo_class` and `pbo_family_mean` per row, named for the granularity they are measured at.

## Rules that do not change

- Signals from **closed** bars only; the forming candle is never used.
- Fills at the **next bar's open**; 5 bps charged per side.
- Out-of-sample = bars after 2024-12-31; a family is never promoted on in-sample numbers.
- `verify_numbers.py` must pass before any push. No pass, no publish.

## Current headline numbers (2026-12-23 19:13Z refresh)

2,450 portfolios, 5 classes x 490, 8 families. Best Sharpe 1.407, 75th percentile 0.543,
median 0.279. Three rows clear the multiple-testing bar of 1.39. Live book: 8 open, 2 closed
(10 opened), 12 on watch, $53.51 realized. Backtest ledger: 178 round trips across 12 portfolios.
1 of 8 families clears all four gates (Trend, PBO 0.4771); 0 PROVEN_T2.

## Daily bar dates are exchange-local dates (fixed 2026-12-23)

`src/engine.py::bar_dates` converts each Yahoo timestamp (epoch seconds at exchange-local midnight)
to the exchange's own timezone (`meta.exchangeTimezoneName`) before taking the calendar date.
FX (Europe/London) is quoted at 00:00Z in winter but at 23:00Z of the previous UTC day during
British Summer Time, so the old `pd.to_datetime(ts, unit="s").normalize()` labelled every BST FX bar
one day early: EURUSD/GBPUSD/USDJPY/AUDUSD carried Sunday rows and lost Fridays. With exchange-local
dates:

- FX: 1,298 rows per pair, 0 weekend rows (weekday counts Mon 260, Tue 261, Wed 260, Thu 258, Fri 259);
- EQUITY / ETF / CRYPTO / COMMODITY dates unchanged on the current 5y window (SPY 1,253, BTC-USD 1,825, GC=F 1,257 rows);
- tests: `src/test_bar_dates.py` (8 tests, offline + one live check).

Cache files written before the fix keep the old labels until they are refetched (the cache is
re-aged on every `refresh.sh` run).
