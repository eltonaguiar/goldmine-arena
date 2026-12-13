# Survivorship sensitivity — how much of the arena's edge is one name?

Run 2026-12-13 14:0xZ by Koda-Trader. Roster unchanged (2,450 configs, 5 classes,
8 families, FROZEN). No parameter re-selected anywhere: same grid, same rules, fills at
the next open, 5 bps/side, OOS = bars after 2024-12-31, Sharpe annualised per class
(365 crypto, 260 FX, 252 otherwise).

`audit.md` HIGH: the universe is 25 names hand-picked in 2026, so an EQUITY leaderboard
can be NVDA-shaped. This measures the narrow, testable part of that: **delete the class's
best-performing symbol and rebuild the whole roster.**

Method. `arena.py` gained two env hooks (`GM_EXCLUDE`, `GM_SUFFIX`); the roster was rebuilt
once per deleted winner, writing `arena_ex*.json` / `series_all_ex*.npz` and leaving the
baseline artifacts untouched. `survivor.py` scores every config from the gross-returns and
turnover matrices, so configs are matched by (class, family, params), not by id.
Symbols deleted = largest full-period return in each class: NVDA +321%, GLD +105%,
BTC-USD −2.5% (best of four, all negative), USDJPY=X +42%, GC=F +112%.

## Family-level out-of-sample median Sharpe, with and without the class winner

| dropped | class | configs | OOS median | without it | delta | configs flipping + → − |
|---|---|---|---|---|---|---|
| — (baseline) | all | 2,438 | **+0.332** | — | — | — |
| NVDA | EQUITY | 482 | +0.467 | +0.393 | **−0.073** | 33 |
| GLD | ETF | 490 | +0.765 | +0.669 | **−0.096** | 27 |
| BTC-USD | CRYPTO | 490 | −0.251 | −0.201 | +0.049 | 8 |
| USDJPY=X | FOREX | 490 | +0.090 | +0.061 | −0.029 | 38 |
| GC=F | COMMODITY | 478 | +0.425 | +0.365 | −0.060 | 15 |

Roster-wide OOS median without each winner: NVDA 0.324, GLD 0.316, BTC 0.344, USDJPY 0.322,
GC 0.315 — against 0.332 baseline. **Worst single-name hit: −0.016 Sharpe (−4.9%).**
71.5% of configs are OOS-positive at baseline; 70.4–72.6% with any one winner gone.

## What the reader would actually have picked

Best-by-IS config per class, then the same config with the class winner deleted:

| class | config | IS | OOS | OOS without winner | delta |
|---|---|---|---|---|---|
| EQUITY | Trend fast10/200 | 2.03 | +0.468 | +0.504 (no NVDA) | +0.036 |
| ETF | MR rsi5 buy20 exit50 hold10 | 1.35 | +1.032 | +1.019 (no GLD) | −0.013 |
| CRYPTO | Breakout entry80 exit5 | 1.54 | −0.415 | −0.298 (no BTC) | +0.117 |
| FOREX | MR rsi4 buy10 exit50 hold5 | 1.00 | **+0.121** | **−0.174** (no USDJPY) | **−0.295** |
| COMMODITY | MR rsi4 buy10 exit60 hold10 | 1.08 | +0.991 | +1.041 (no GC) | +0.050 |

One genuine fragility: the FOREX pick (the only positive point estimate in its class)
**changes sign** when USDJPY is removed from a four-pair universe. Everything else holds.

## The one family that clears all four gates today, checked for stability

Trend: folds 5/6 ✓ · DSR p 0.564, margin **+0.073** annualised Sharpe above the null bar ✓ ·
20 bps/side SR 1.405 (OOS 0.435) ✓ · PBO **0.4914** ✓ against a 0.50 cut-off.

That PBO margin is 0.0086. Recomputing CSCV at different block counts (`pbo_stability.py`):

| S blocks | 4 | 6 | 8 | 10 | 12 |
|---|---|---|---|---|---|
| PBO | 0.467 | 0.460 | **0.491** | 0.471 | **0.521** |

Below the line in 4 of 5 block counts, above it at S=12. A verdict that flips with the block
count is a boundary artefact, not evidence. **Trend is not promoted on this.**

## What this does and does not settle

- Does settle: the roster's *median* out-of-sample Sharpe does not depend on any single
  winner (worst case −0.016), so the "NVDA-shaped" charge does not explain the median.
- Does not settle: the universe is still 25 names chosen in 2026. No delisted names, no
  S&P/ETF membership history. Single-name deletion is a weak proxy for that; a
  point-in-time universe remains the open HIGH item and the condition for unfreezing
  QUEUE 1–12.

Artifacts: `survivor.py`, `pbo_stability.py`, `research/survivorship.json`,
`research/pbo-stability.json`, `series_all_ex*.npz`, `arena_ex*.json`.
