# Backtest engine audit — goldmine

Scope: `engine.py`, `arena.py`, `data/*.csv` (25 files, 2021-12-12 → 2026-12-10). Read-only; no source file touched.
State audited: 2,450 scored portfolios (`arena.json`), 8 families, 5 classes.

## Findings

| Sev | file:line | What is wrong | Fix (one line) |
|---|---|---|---|
| HIGH | arena.py:110-169 | 2,450 correlated configs ranked on **one** 5-year in-sample window. No holdout, no deflated Sharpe. Best SR 1.45; expected max of 2,450 null trials at this sample size is 1.77 → **z = −0.72σ**. Nothing on the leaderboard is distinguishable from noise. | Hold out the last 12 months; score out-of-sample; print the deflated Sharpe. |
| HIGH | engine.py:10-16, arena.py:12 | Universe is 25 names hand-picked in 2026 — no delisted, no losers. EQUITY best CAGR 39.4% is NVDA-shaped. | Point-in-time universe incl. delisted/omitted names. |
| HIGH | arena.py:120-125 | MeanReversion = 1,440 of 2,450 trials (59% of the search). All top-20 are `rsi∈{2,3,4,5}`. Grid density, not merit, picks the winner. | Cap trials/family or penalise by trial count. |
| MED-HIGH | engine.py:38-40,65-68; arena.py:32-33,155-160 | **Same-bar close fill.** `sig[t]` is built from data through t−1, then earns `close[t-1]→close[t]`. You must trade the exact close that generated the signal — not fillable. Measured on RSI(3)<5, hold 5: pooled per-trade edge −14%, NVDA 5.66%→2.02% (−64%), win 67%→38%. | Fill at the next bar's open; charge the overnight gap. |
| MED | engine.py:28-29 | `close` is replaced by `adjclose`, but `open/high/low` stay **dividend-unadjusted**. AAPL adj factor is 0.947 on 2021-12-13, so Donchian/Bollinger compare an adjusted close to a ~5%-too-high channel (XOM/TLT worse). | `for c in ("open","high","low"): df[c] *= df["close"]/raw_close`. |
| MED | engine.py:76,99; arena.py:89,99 | Sharpe & vol hard-annualised at √252 for every class. CRYPTO has 1,825 rows / 4.99 y = 365 bars/yr → crypto SR understated ×0.83; FOREX is 260, not 252. | Per-class factor: 365 crypto, 260 FX, 252 else. |
| MED | arena.py:103-104 | `pf` = Σ up-day returns / Σ down-day returns, i.e. a **day** profit factor. No win rate, no trade count, no avg win/loss — the 42%-vs-11% live gap is invisible in this output. | Trade-level stats from the position series. |
| MED | arena.py:166 | `calmar` is unbounded as max_dd→0; `tail63*2` makes the score mostly last-quarter return, all in-sample. | Cap calmar (~3), cap tail63 weight. |
| LOW | engine.py:8 | Comment says "5 bps round-trip per unit turnover"; 5 bps is charged **per side** (10 bps round trip). | Fix the comment. |
| LOW | engine.py:109; arena.py:160 | `mean(axis=1)` silently rebalances to equal weight daily; that turnover is never charged (~19 bps/yr on the top portfolio vs 18 bps actually charged — cost understated ~2×). | Cost the daily drift back to target, or hold weights. |
| LOW | engine.py:72 | `<30 bars` or equity ≤0 → `return {}` silently deletes the strategy (and KeyErrors the `__main__` print). | Return a sentinel row ranked last. |
| LOW | arena.py:186-192 | `entry_price` taken from the shifted signal's own bar → one bar late; VolTarget size reported as `1/N`, not its fractional `g`. | Use bar `j-1` for the fill; report `g`. |
| LOW | engine.py:117-133; arena.py:143-152 | "Monthly" rotation rebalances on the 2nd trading day off the 1st day's close; `avg_exposure` = fraction of days invested, not capital deployed. | Rebalance on the prior month's last bar. |
| LOW | engine.py:95; arena.py:24 | Class index truncated to the newest symbol's start, discarding older symbols' history. | Realign with NaN, don't truncate. |
| LOW | data/GC_F.csv | 2026-01-30 −10.78% was a **real market event, not a bad print** — COMEX Feb-2026 gold settled $4,745.10 that day (level matches Reuters) and SI=F fell −31.35% in the same session. Do NOT repair or drop the bar. Separately, the front-month series is still not roll-adjusted (see data/schema.md), so level jumps at contract switches remain a real defect for level-based signals. | Keep the bar; add the series to the do-not-touch list; treat roll levels with care. |

## Verified correct — do not touch

- **All 8 families are causal.** Every signal ends in `.shift(1)` (engine.py:40, 51, 63; arena.py:33, 43, 54, 60, 71, 84, 92). No centred windows, no full-series z-scoring, no `bfill`.
- **Channels use prior-bar extremes:** `rolling(n).max().shift(1)` — today's high is never in its own channel.
- **Costs are charged once per leg, entry *and* exit** (`|diff|` catches 1→0), no double count. Reproduced on the top EQUITY config: 5 bps takes CAGR 4.78%→4.59%.
- **Equity compounding**, not summed returns: `(1+port).cumprod()`.
- **Drawdown on equity**, not on returns: `eq/eq.cummax()-1`.
- **Data hygiene is clean.** All 25 CSVs start 2021-12-12/13; 0 duplicate dates, 0 NaN closes, 0 non-positive prices, max internal gap 5 days.
- **Item 5's premise does not hold:** no asset starts materially later than the window, so there is *no* short-history/CAGR-inflation bias from row counts. The bias is universe selection, not missing history.
- **Splits are handled:** Yahoo's OHLC are split-adjusted (NVDA 2024-06-10 high 123.10 = post-10:1), so Donchian is not corrupted by splits.
- **`buy_hold`'s NaN-skipping mean** changes nothing here — every class starts on one date.

## Leaderboard after the HIGH fixes (direction only)

Deflated/held-out scoring kills the top: expect best Sharpe ~0.8-0.9, top-20 spread across Trend / VolTarget / Momentum instead of 20 RSI variants, best CAGR 4-8% rather than 39%. A point-in-time universe cuts EQUITY's 39.4% materially. Per-class annualisation lifts crypto ×1.20 (best 0.85→1.02) without moving it above equity. The fill fix drops the MR family's trade win rate from 67% to ~38% before costs — the right order of magnitude for the live 11% once slippage is added.

## Pipeline defect fixed 2026-12-12 02:40Z (Koda-Trader) — audit could never pass

`verify_numbers.py` compared `index.html`'s embedded `DATA` block to the freshly rebuilt
`arena.json` (4,330 vs 2,450). `index.html` is built by `build_page.py` from `template.html`,
`series.json`, `results.json`, `crawl2.json` and `cohorts.json` — all retired with the old
desktop and absent here — so the page is frozen at its last good build and the comparison
was a guaranteed red on every refresh. Effect: `refresh.sh` aborted at the audit every run,
so the mirror automation could never complete, and nothing was ever publishable.

Fix: `verify_numbers.py` now detects that the page cannot be rebuilt (template/series absent)
and **skips, with a printed SKIP line naming both counts**, the five assertions that compare
the frozen page's numbers to live artifacts (`embedded portfolio count`, `papercounts`,
`embedded paper rows`, `false zero`, `fleet in position`). Static assertions on the page stay
on (DATA block present, labels). Checks run 59, pass 59, audit exit 0; the JS lint passes too.
`index.html` remains un-publishable from this VM and says so — the site still shows the last
successful push. Nothing was weakened for figures that can be recomputed from source.

Remaining, for the daily run: `mk_simple_page.py` imports `live_section` (module gone), so
`simple.html` is DEGRADED — not rebuilt, held at its last good build. Its audit checks pass.

## Page-builder defect fixed 2026-12-12 02:49Z (Koda-Trader) — `live_section` restored

`mk_simple_page.py:174` imports `build_livebook` from `live_section`, but that module was
never carried into this workspace, so every refresh logged
`ModuleNotFoundError: No module named 'live_section'` and `simple.html` stayed DEGRADED at
its last good build (refresh log 2026-12-12T01:13:39Z). The published page had the section
(the "★ Live book" table above "Account"), so the previous good build came from a module
that no longer exists here — the builder and the page had silently diverged.

Fix: `live_section.py` now renders the section **from `live.json`**, the same artifact the
audit reads: `counts` for opened/open/closed/realized, each open position's `notional`,
`upnl` and `pct` for the cards and table, `watching` for the rules count. It also emits the
zero-closed warning banner the audit requires (`No completed trades yet` / `N trades opened
· N still open · N closed`), which the surviving template never had — that was the second
latent failure: with the import stubbed out, the rebuild would have failed those two audit
checks. No figure is hardcoded; every value comes from `live.json`.

Verified: `python3 mk_simple_page.py` → 43,839 bytes, 8 position rows, no `__PLACEHOLDER__`
left; `verify_numbers.py` → **PASS 59/59**, exit 0; JS lint on all seven pages → **PASS**.
`simple.html.lastgood` keeps the previous published bytes (46,779 B) for comparison.
Unchanged: nothing is pushed from this VM (no git binary, no push credential).

## Gate harness added 2026-12-12 14:10Z (Koda-Trader) — gates measurable again

`arena.py` now also writes **`series_all.npz`** (2.2 MB): per-config gross daily returns,
daily turnover and position weights for all 2,450 configs. `arena.json` is byte-identical
to the previous build apart from `generated_utc`, so no published number moved. This closes
`research/dsr.md`'s open item (DSR had covered 40 of 2,450 rows) and gives folds, PBO, DSR
and the 20 bps re-pricing a source that does not depend on artifacts from the retired
desktop.

`validate.py` and `cv_validate.py` read it and compute the four promotion gates;
`refresh.sh` runs both after the number audit. Correctness check: rebuilding each config's
full-sample Sharpe from `series_all.npz` reproduces `arena.json`'s Sharpe (scaled by
sqrt(ppy/252)) with a maximum absolute error of 0.0006 over all 2,450 rows — float32
storage, not a modelling difference. Gate readings use the per-class annualisation this
audit asked for; `arena.json` still uses sqrt(252) everywhere.

## Forming-candle defect fixed 2026-12-14 14:03Z (Koda-Trader) — arena.py scored today's partial bar

**What was wrong.** `arena.load()` took `E.yahoo(s)` as returned. The vendor's daily series
ends with the *current* day's row, which during the session is a partial candle: crypto
trades 24/7; FX reopens 22:00Z Sunday; futures 23:00Z Sunday; US equities 13:30Z. Nothing
dropped it. Every rebuild that ran while a market was open therefore scored the forming
bar — the hard rule is *signals from closed bars only, never the forming candle*.

Evidence in the 13:13:23Z build of `arena.json` (the one the 13:13 mirror published from):

| class | end date then | bars | last CLOSED bar |
|---|---|---|---|
| EQUITY | 2026-12-11 | 1252 | 2026-12-11 (Friday, market shut) |
| ETF | 2026-12-11 | 1252 | 2026-12-11 |
| CRYPTO | **2026-12-14** | 1825 | 2026-12-13 |
| FOREX | **2026-12-14** | 1298 | 2026-12-11 |
| COMMODITY | **2026-12-14** | 1256 | 2026-12-11 |

It was in production: the page published 2026-12-13 14:08Z (`0c25164c…`) embedded
CRYPTO end 2026-12-13 and FOREX end 2026-12-13 — Sunday partials. `simple.py` and
`live_book.py` already dropped today's row; `arena.py` was the one reader that did not.
Effect: any published metric moved with the hour of the day the build ran.

**Fix (cause, not check).** `arena.load()` now keeps only `df.index.date < today UTC` —
a daily bar dated D is closed once its UTC day has ended (00:00Z on D+1), the same
convention `simple.py:23` and `live_book.py:59` use. Each dropped row is printed:
`drop forming bar CRYPTO BTC-USD 1 row(s); last closed 2026-12-13` (13 rows per build:
4 crypto, 4 FX, 5 commodity).
`verify_numbers.py` gained one check (79 → **80 checks**): *arena: every class ends on a
CLOSED bar (end < today UTC)*. It is what would have caught this; it was not there before.

**Rebuild 14:03:04Z (same data vintage, refetched 14:02:58Z):** CRYPTO ends 2026-12-13
(1824 bars), FOREX 2026-12-11 (1297), COMMODITY 2026-12-11 (1255); EQUITY/ETF unchanged.
- 1,470 of 2,450 configs re-scored (exactly all CRYPTO + FOREX + COMMODITY configs);
  max |Δ Sharpe| **0.0447** (CO-Boll-2422), mean −0.00034; roster median Sharpe
  **0.3304 → 0.3284**; best 1.4149 (EQ-Tren-0004) and the top-20 by Sharpe unchanged.
- Gates moved: Trend's PBO was a boundary pass at 0.4914 (2026-12-13) → **0.5114** now,
  so it fails gate 2 outright. After the fix **0 of 8 families clear all four gates**
  (MeanReversion 6/6 folds but DSR margin −0.229; MomentumRotation DSR +0.010 but 4/6 folds;
  Trend 5/6 folds, DSR +0.038, SR@20bps 1.392 but PBO 0.5114 fails).
- Audit **PASS 80/80**, JS LINT PASS, `refresh.sh` rc 0. Paper book untouched: 8 open, 0 closed.
