# Survivorship sensitivity — how much of the arena's edge is one name?

Generated **2026-12-27T14:05:40+00:00** by `survivor.py` (-> `research/survivorship.json`, this file). Roster unchanged (2,450 configs, 5 classes, 8 families, FROZEN). No parameter re-selected anywhere: same grid, same rules, fills at the next open, 5 bps/side, OOS = bars after 2024-12-31, Sharpe annualised per class (365 crypto, 260 FX, 252 otherwise).

`audit.md` HIGH: the universe is 25 names hand-picked in 2026, so an EQUITY leaderboard can be NVDA-shaped. This measures the narrow, testable part of that: **delete the class's best-performing symbol and rebuild the whole roster.**

Method. `arena.py` has two env hooks (`GM_EXCLUDE`, `GM_SUFFIX`); the roster is rebuilt once per deleted winner, writing `arena_ex*.json` / `series_all_ex*.npz` and leaving the baseline artifacts untouched. `survivor_refresh.py` rebuilds any ex panel whose last closed date is behind the baseline, then runs `survivor.py`, which scores every config from the gross-returns and turnover matrices (configs matched by (class, family, params), not by id).

Panel last closed bars (baseline): COMMODITY 2026-12-24, CRYPTO 2026-12-26, EQUITY 2026-12-24, ETF 2026-12-24, FOREX 2026-12-24.
Leave-one-out panels rebuilt on the same bars: **yes** (arena generated 2026-12-27T14:05:08+00:00).

## Family-level out-of-sample median Sharpe, with and without the class winner

| dropped | class | configs | OOS median | without it | delta | configs flipping + → − |
|---|---|---|---|---|---|---|
| — (baseline) | all | 2438 | **+0.320** | — | — | — |
| NVDA | EQUITY | 482 | +0.521 | +0.456 | **-0.065** | 28 |
| GLD | ETF | 490 | +0.793 | +0.657 | **-0.136** | 29 |
| BTC-USD | CRYPTO | 490 | -0.204 | -0.173 | **+0.031** | 6 |
| USDJPY=X | FOREX | 490 | +0.056 | +0.035 | **-0.021** | 38 |
| GC=F | COMMODITY | 478 | +0.384 | +0.311 | **-0.072** | 32 |

Roster-wide OOS median without each winner:
- without NVDA: n 2430, OOS median +0.308, 72.1% positive
- without GLD: n 2438, OOS median +0.306, 70.6% positive
- without BTC-USD: n 2438, OOS median +0.328, 72.7% positive
- without USDJPY=X: n 2438, OOS median +0.309, 71.9% positive
- without GC=F: n 2438, OOS median +0.302, 70.6% positive
- baseline: n 2438, OOS median +0.320, 71.8% positive

## What the reader would actually have picked

Best-by-IS config per class, then the same config with the class winner deleted:

| class | config | IS | OOS | OOS without winner | delta |
|---|---|---|---|---|---|
| EQUITY | Trend {"fast": 10, "slow": 200} | +1.976 | +0.511 | +0.557 (no NVDA) | +0.046 |
| ETF | MomentumRotation {"lookback": 252, "top": 3} | +1.207 | +0.916 | +0.732 (no GLD) | -0.184 |
| CRYPTO | Breakout {"entry": 80, "exit": 5} | +1.552 | -0.411 | -0.295 (no BTC-USD) | +0.116 |
| FOREX | MeanReversion {"buy": 10, "exit": 50, "hold": 5, "rsi": 4} | +1.006 | +0.120 | -0.173 (no USDJPY=X) | -0.293 |
| COMMODITY | MeanReversion {"buy": 10, "exit": 70, "hold": 10, "rsi": 4} | +1.313 | +0.731 | +0.838 (no GC=F) | +0.107 |

## What this does and does not settle

- Does settle: whether the roster's out-of-sample median Sharpe, or the best-by-IS pick, depends on any single symbol. The per-class deltas above are the worst-case single-name hits.
- Does not settle: the universe is still 25 names chosen in 2026. No delisted names, no S&P/ETF membership history. A point-in-time universe remains the open HIGH item and the condition for unfreezing QUEUE 1–12 (`research/pit-feasibility.md`).

Artifacts: `survivor_refresh.py`, `survivor.py`, `research/survivorship.json`, `research/survivorship.md`, `series_all_ex*.npz`, `arena_ex*.json`.
