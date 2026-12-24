# Arena filters, ranking and haircut — implementation spec

**Data facts** (`arena.json`: 2,450 rows, 490 per class, 8 families). Fields: `id, class, family, params, total, cagr, sharpe, sortino, vol, max_dd, calmar, pf, under_water, tail63, sharpe63, score`; `cash_weight` on 20 rows, `series` on 40. No `trades`, `exposure`, `hit` or `turnover` anywhere. 261 weekly marks, 2021-12-19 → 2026-12-13: 260 returns, T = 5.0 years. A control the data cannot support must hide itself, not pass everyone.

## 1. Controls

| Control | Widget | Default | Why |
|---|---|---|---|
| Asset class | multi-select | all 5 | Balanced (490 each), so "top" is always per-class. |
| Family | multi-select | all 8 | Second axis. |
| Min Sharpe | number | **0.6** | p75 is 0.58: top ~21% (514 rows with these defaults) — a shortlist, not a wall. |
| Max drawdown | number % | **25** | Median \|DD\| 12%, p75 24%; keeps 76% of rows, drops the \|DD\| > 52% tail. |
| Min CAGR | number % | **0** | A 5-year loser is not a "top strategy"; costs only 27% of rows. |
| Min vol (activity guard) | number % | **3** | Stands in for min-trades: the bottom decile is under 2.6% vol — flat cash lines whose Sharpe is an artefact of near-zero risk. Drops 355 rows. |
| Min trades | number | **hidden** | `r.trades ?? r.n_trades ?? r.round_trips`; if under half the rows are non-null, hide it and print "the arena does not record trade counts yet". |
| 63-day ≥ | number % | empty | Recent-regime gate. |
| Search | text | empty | Substring over `id + family + JSON.stringify(params)`, 120 ms debounce. |
| Clear the noise bar | checkbox | **off** | Only 4 rows clear it today; defaulting on opens an empty table. |

Reset restores these; counter reads "514 of 2,450".

## 2. Table and quality score

Columns: **# · id · class · family · params · CAGR · Sharpe · 63d · max DD · Calmar · PF · vol · excess over luck bar · p(real)**. Default sort **Q desc**, ties Sharpe desc then id. Header click toggles with `aria-sort`. Render 50 rows plus "show 50 more".

Four terms, each clamped to [0,1]:

- **A** = `p`, deflated-Sharpe probability (§3).
- **D** = `clamp(1 − (|max_dd| − 0.05)/0.25)` — full at 5% drawdown, zero at 30%.
- **R** = `clamp(0.5 + tail63/0.10*0.5)` — zero at −10%, one at +10%.
- **C** = `clamp(vol/0.10)` — zero for a flat line, saturated at 10% vol.

`Q = 100*(0.50*A + 0.20*D + 0.15*R + 0.15*C)`.

A carries half: it is the only term with a null model behind it. D next: a 27% drawdown makes a paper CAGR uninvestable. R covers 63 of 260 observations, so it may adjust a rank, not decide one. C guards the flat-line artefact. Real effect: `EQ-Mome-0379` (Sharpe 1.41, DD 27%) drops from #2 by Sharpe to Q 43; `ET-Mean-0743` (1.15, 4.3% DD, +8.4% 63d) rises to 58.

## 3. Top 3 per class — the haircut

What counts is configurations *searched*. Nominal 2,450, but neighbours inside a family×class cell are near-duplicates: measured correlation among the 40 rows with a `series` is **0.77** within a cell. `N_eff = Σ_cells [1 + (n_c−1)(1−ρ)]` = **594** at ρ=0.77 (402 at 0.85). Bar **1.39** globally, **1.36** per class (490 scanned there). Best Sharpe in the arena is 1.45 — four rows
clear the 1.39 bar, but only at ~55% deflated-Sharpe probability; under the no-haircut bar of 1.77 nothing
clears. 1.39 assumes ρ=0.77 measured on 40 retained series and extrapolated to all 2,450 — a sensitivity
assumption, not a measured N_eff, so the honest interval for the bar is **1.39–1.77**.

```js
const G=0.5772156649, T=260, TY=5, SU=Math.sqrt(52);
const sr0 = n => ((1-G)*invNorm(1-1/n) + G*invNorm(1-1/(n*Math.E)))/Math.sqrt(TY);
const pReal = (r,N) => { const s=r.sharpe/SU, s0=sr0(N)/SU;
  return normCdf((s-s0)*Math.sqrt(T-1)/Math.sqrt(1+0.5*s*s)); };
```

`normCdf`: Φ from Abramowitz–Stegun 7.1.26 (error < 1.5e-7). `invNorm`: Acklam's rational approximation. Ten lines each. Skew/kurt fixed at normal (0, 3) because only 40 rows carry a series — measured +3.2 skew, 27 kurtosis there, so the denominator is **optimistic**; say so in the tooltip. If per-row `skew`/`kurt` scalars are ever embedded, use `1−skew*s+(kurt−1)/4*s*s`.

"Excess over luck bar" = `sharpe − sr0(N)`; negative for every row today. Keep it visible.

Podium: per class rank by Q, then **at most one row per family** while three families have p > 0; else allow repeats, captioned "same family — one idea, three parameterisations". Badge picks: p < 0.50 "not separable from noise", 0.50–0.90 "weak evidence", ≥ 0.90 "clears the bar". Where no pick reaches 0.50, print "No strategy in this class clears the bar — best p = 0.02" (CRYPTO and FOREX today; EQUITY's best is 0.55).

## 4. Empty states

**Filters exclude everything:** "No paper portfolio matches these filters: the binding constraints are usually min Sharpe (0.6) and max drawdown (25%). Widen one and the list refills — nothing is withheld except by the filter you set."

**Noise gate finds nothing:** "Nothing clears the bar, and that is the finding, not a bug. Across 2,450 configurations over five years, pure luck alone produces a best Sharpe near 1.39; the best here is 1.45 at 55% deflated-Sharpe probability. Nothing on this page has passed a 95% test: every row is a hypothesis with no forward record. Read the cohort medians and the 63-day column first."

Never a bare "0 results": state what was hidden and by which threshold.

## 5. Implementation

One `render()` over an in-memory array; precompute `p`, `Q`, `adj` at load (2,450 × a few ops, <10 ms), then filter → sort → `slice(0,50)`. Vanilla `Array` and `Intl.NumberFormat`; no library, no fetch. Escape `<` in `params` (it is JSON). Keep filters in the URL hash so a shortlist survives reload.
