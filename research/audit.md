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
| LOW | data/GC_F.csv | 2026-01-30 −10.8% single-day move is not a plausible gold print; front-month futures rolls are unadjusted. | Repair/drop the bar; use a roll-adjusted series. |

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
