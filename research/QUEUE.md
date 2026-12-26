# Arena improvement queue

One family per daily run. A family is only DONE when it is in `arena.py`, the
number audit passes, and it has an out-of-sample reading.

Status legend: TODO | IN PROGRESS | DONE | DROP (with reason) | FROZEN

**All twelve rows are FROZEN as of 2026-12-11** (decision recorded in the log below):
no new family until a point-in-time universe exists, because parameter selection
carries no out-of-sample information on this roster. The daily routine still asks for
"the next TODO row"; there is none until that decision is reversed.

## Paper book — closed trade log
- closed trades at last review: **2** (opened 10, open 8, closed 2, realized $53.51)
- a trade counts as closed only when an exit rule fired on a *closed* bar

## Queue (source of rules & grids: research/families.md)

| # | Family | Rule one-liner | Portfolios | Status | IS Sharpe | OOS Sharpe | Verdict |
|---|---|---|---|---|---|---|---|
| 1 | AbsMom | rank by lb-day return, hold top-N that are also above SMA | 300 | FROZEN | | | |
| 2 | High52 | close within p% of L-day high and above fast SMA | 360 | FROZEN | | | |
| 3 | Keltner | close > EMA(n) + k·ATR(m), exit below EMA − xk·ATR | 450 | FROZEN | | | |
| 4 | IBS | (close−low)/(high−low) < t, exit when IBS > e | ~180 | FROZEN | | | |
| 5 | TSMOM | sign of lb-day return, vol-targeted weight | ~200 | FROZEN | | | |
| 6 | Pullback | uptrend + close at d-bar low + RSI(2)<b | ~300 | FROZEN | | | |
| 7 | GapFade | open g% below prior close, exit same day or h bars | ~60 | FROZEN | | | |
| 8 | Chandelier | breakout above entry_n high, exit peak − m·ATR | ~180 | FROZEN | | | |
| 9 | StochRev | %K crosses above %D while oversold | ~120 | FROZEN | | | |
| 10 | PairsZ | z-score of log(a/b) < −z, long weak leg | ~120 | FROZEN | | | |
| 11 | VolRegime | long only while realised vol is in its low percentile | ~90 | FROZEN | | | |
| 12 | InvVol | always long, weight ∝ 1/σ, weekly/monthly rebalance | ~48 | FROZEN | | | |

## Rules that do not change
- signals from **closed** bars only; the forming candle is never used
- fills at the **next bar's open**; 5 bps per side
- out-of-sample = bars after **2024-12-31**; never promote on in-sample
- `verify_numbers.py` must pass before any push

## Log
- 2026-12-10 · queue created from research/families.md; 8 paper positions open, 0 closed
- 2026-12-11 · zero-selection test (research/selection.md, cohort.json, book.json, rc.json, alpha.json, regime.json): rank IC IS→OOS **−0.025** over 2,450 configs, PBO **0.496**, selection premium **−0.057** (cohort average beats the IS-best in 24/40 cells), no cohort has alpha t > 1.5 vs its class buy-hold, Reality Check p **0.31** on the best of 40. An exploratory median-robustness screen (chosen after seeing the panel) measured OOS SR **−0.34**; DSR is not measured on that harness (published-grid deflated p 0.53, 0 rows ≥0.95), and the 779/4,330 fold figure belongs to the other harness. Families 1–12 frozen pending a point-in-time universe; gates unchanged.
- 2026-12-11 21:36Z · mirror pipeline diagnosed. `refresh.sh` had a swallowed exit code (`if ! python3 "$f"; then local rc=$?` always captured 0, so every abort logged "exited 0"); now the real status is reported and a 3-exit test is confirmed. Page builders are marked optional so a broken one no longer hides the number audit: `build_page.py` needs `results.json`/`crawl2.json`/`cohorts.json` and `mk_simple_page.py` needs `live_section.py` - all four retired with the old desktop. With that fixed the audit runs and fails on exactly **one** check: `index.html: embedded portfolio count = arena.json (4330 vs 2450)`. The published index is the old 4,330-config roster; the frozen arena is 2,450. Correct state is NOT PUBLISHED. Next daily run: rebuild index.html from arena.json alone (drop the results.json buy-hold, crawl2 broken-link and cohort sections), restore or reimplement `live_section.build_livebook(simple.json)` for simple.html, then re-audit.
## 2026-12-12 03:05Z — replacement candidate FAILED preregistered replication
`research/replication.md`: XS 21-day reversal bottom decile 0.84 Sharpe vs EW
buy-hold of the same 96 names at 1.01. Excess −0.17, bootstrap 5th pct −0.20,
P(excess≤0)=0.14. Verdict: insufficient data, point estimate negative. Costs are
NOT the issue (10 bps costs 0.04 Sharpe). The own-universe EW basket (12.3%/1.01)
is the new control arm: no family promotes unless it beats that OOS.

## 2026-12-12 14:15Z — gate harness restored; no family passes all four gates
The routine asks for one new family per day. **No family was added**: the 2026-12-11
decision froze QUEUE 1–12 pending a point-in-time universe (rank IC −0.025, PBO 0.496,
selection premium −0.057 on Run B), and adding Pullback would contradict it. The day's
improvement instead closed the blocker behind every future add: **the gate readings could
not be computed at all** — `validate.py` / `cv_validate.py` were never on this VM, PBO and
folds existed only for Run B (4,330, artifacts gone), and DSR covered 40 of 2,450 configs
(`research/dsr.md` open item).

What changed:
- `arena.py` now also writes `series_all.npz` (2.2 MB): per-config **gross daily returns,
  daily turnover and position weights** for all 2,450 configs. `arena.json` is unchanged
  — verified identical to the previous build apart from its timestamp, all 2,450 rows.
- `validate.py` (IS/OOS panel + purged 6 folds + entry counts) and `cv_validate.py`
  (CSCV PBO, DSR via `src/dsr.py`, 20 bps re-pricing) compute all four gates from it.
  Cross-check: full-sample Sharpe rebuilt from `series_all.npz` matches `arena.json`'s
  Sharpe (scaled per class) to a maximum absolute error of 0.0006 across all 2,450 rows.

Readings (Run A, 2,450 configs, next-open fills, 5 bps/side, OOS = bars after 2024-12-31,
Sharpe annualised per class — 365 crypto, 260 FX, 252 else):

| family | n | IS med | OOS med | best-by-IS | IS / OOS | folds | PBO | DSR (margin) | SR @20bps | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| BollBreak | 80 | 0.38 | 0.32 | EQ-Boll-0446 | 1.44 / 0.74 | 4/6 | 61.7% | 0.325 (-0.20) | 1.12 | HOLD |
| BollRev | 135 | -0.05 | 0.34 | EQ-Boll-0464 | 1.26 / 0.52 | 5/6 | 42.0% | 0.122 (-0.43) | 0.78 | HOLD |
| Breakout | 175 | 0.41 | 0.22 | CR-Brea-1055 | 1.54 / -0.42 | 2/6 | 57.7% | 0.089 (-0.58) | 0.98 | HOLD |
| MACD | 240 | 0.27 | -0.08 | CR-MACD-1375 | 1.26 / -0.35 | 4/6 | 43.1% | 0.017 (-0.94) | 0.54 | HOLD |
| MeanReversion | 1440 | 0.27 | 0.41 | EQ-Mean-0313 | 1.80 / 0.47 | 6/6 | 37.7% | 0.169 (-0.33) | 0.93 | HOLD |
| MomentumRotation | 75 | 0.29 | 0.44 | EQ-Mome-0379 | 1.95 / 0.41 | 4/6 | 44.0% | 0.545 (+0.05) | 1.35 | HOLD |
| Trend | 225 | 0.60 | 0.29 | EQ-Tren-0004 | 2.02 / 0.47 | 5/6 | 50.9% | 0.577 (+0.09) | 1.40 | HOLD |
| VolTarget | 80 | 0.50 | 0.33 | EQ-VolT-0481 | 1.74 / 0.33 | 4/6 | 37.4% | 0.366 (-0.16) | 1.13 | HOLD |

Roster-wide: IS median 0.30, OOS median 0.33, rank IC IS→OOS **+0.061** (Run A; Run B
measured −0.025 on a different roster), 71% of configs positive out-of-sample. PBO by
class 0.39–0.46 (mean 0.43); mean pairwise correlation 0.32–0.46, N_eff 1,446 of 2,450.

Gate verdict: **no family clears all four**. Trend and MomentumRotation clear three each
(Trend fails PBO at 51%, Momentum fails fold survival at 4/6); MeanReversion and BollRev
fail only the deflated-Sharpe gate. Nothing is promotable; nothing on the page may be
called proven. Freeze stands: next family still needs a point-in-time universe.

## 2026-12-12 16:5xZ — roster-wide no-selection ensemble: no positive edge, negatives are the only defensible findings
`research/ensemble.md` (+ `ensemble_test.py`, `ensemble_bench.py`, `ensemble_costsym.py`,
`ensemble.json`, `ensemble_bench.json`, `ensemble_costsym.json`). The 2026-12-11 decision closed
*selection*; this closes the larger question — does the roster beat simply holding?
Equal-weight ensemble of every config in a cell, net 5 bps/side, vs three benchmark definitions
(buy-and-hold, EW daily-rebalanced, EW monthly-rebalanced), 90% block bootstrap on the OOS Sharpe
difference, 46 cells × 3 = 138 comparisons:

- **zero** cells with a positive Sharpe advantage whose CI excludes zero; nothing survives BH at 10%;
- 16 comparisons significantly worse, all negative; after charging the rebalanced benchmark its own
  turnover (0.02–0.09 bps/day) five remain: EQUITY/Trend −0.52, EQUITY/MACD −0.94, FOREX/BollBreak
  −0.71, FOREX/MACD −0.89, FOREX/ALL −0.39;
- minimum detectable effect 0.70 Sharpe (median bootstrap SD 0.425) — the design cannot see less;
- the first pass's strongest positive, COMMODITY/VolTarget +0.60 vs buy-and-hold, is +0.26 vs EW-daily:
  benchmark-dependent, so not a candidate.

Consequence: **no family or ensemble is promotable and none is added to the queue**. Frozen status of
QUEUE 1–12 unchanged. The ensemble is a diagnostic, not a tradeable book (288 configs = 288 books).
Next family still requires a point-in-time universe, and this evidence says the roster's families will
need a different universe or horizon, not another parameter grid, before anything can clear a gate.

## 2026-12-12 17:45Z — entry scan made explicit, persisted and audited
The 2-hourly refresh already scanned the 20-symbol live universe and opened/closed
$500 paper books, but nothing recorded *why* a symbol was not eligible and the page
showed only open positions. `live_book.py` now writes a `scan` block (one row per
symbol: decision NEW_ENTRY / HOLD / NO_SIGNAL / EXIT / ERROR, live price, last closed
bar, reason) and keeps `scan_history` (last 200 runs) inside `live.json`.
`build_index.py` renders an "Entry scan" table with every reason printed;
`verify_numbers.py` gained 15 checks (64 → 79): decisions partition the rows, active
rows are exactly the open positions, counts match, as-of equals `generated_utc`,
history is persisted, and the page's embedded scan equals `live.json`.
Verified this run: 20 symbols, latest closed bar 2026-12-11, 8 long signals (all already
held), 0 new entries, 0 exits, 12 no-signal, 0 quote errors, NUMBER AUDIT PASS 79/79,
JS LINT PASS. New-entry and exit paths exercised in a throwaway copy (`/tmp`): a removed
SPY book re-opened at the live quote stamped 2026-12-12 17:45:43Z (new_entries=1), and a
mean-rev book on TLT closed on its RSI(2)=94.7 exit with realised +$10.60 — the real
book was not touched. Gates unchanged; still paper only, 0 closed trades.

## 2026-12-12 18:00Z — paper P/L read + three index-benchmark tests (nothing promoted)
`research/neweval-2026-12-12.md`, `beta_alpha.py/.json`, `blend_vs_spy.py/.json`,
`overnight_gap.py/.json`.
Live forward books (live.json 2026-12-12 17:45:27Z, marks = Fri 2026-12-11 21:00Z close,
entries 2026-12-11 20:50:40Z = 10 minutes of market time): 8 open, 0 closed, sum unrealized
−$4.31 = −0.108% of $3,998 notional, book equity $3,993.69 of $4,000 = −0.158% (incl. 5 bps
entry cost); top CL=F +0.299%; simple average across books −0.0575%; 2 winners / 6 losers.
Same ten minutes SPY buy-and-hold −0.102%: the book is its own cost behind the index, which is
the arithmetic identity of eight 100%-long single-name books.
Historical OOS vs SPY buy-and-hold (cum +22.7%, CAGR 11.1%, SR 0.68, MDD −18.8%):
CAPM alpha on 45 frozen cells (net, 90% block bootstrap, BH 10%) → **0 of 45 positive with CI
excluding zero**; Sharpe difference vs SPY → **0 of 45 with CI excluding zero**; one
pre-specified no-selection test (EW of all 2,450 configs across the five classes, union
calendar, OOS 711 bars) → cum +0.6%, SR 0.08 vs SPY 0.59.
New idea tested, single hypothesis, no grid: overnight close→open basket +27.9% gross (t 1.58)
vs intraday +1.3%; at 10 bps/day round trip it is −21.4%, at 1 bp/day +21.9% ≈ SPY. Not viable
here; delivery-cost problem, not a signal.
No forward test preregistered: the only positive point estimates (COMMODITY momentum/trend) are
OOS-selected with CIs spanning zero, so any decision rule would be fit to the same sample.
QUEUE 1–12 stay FROZEN, gates unchanged, nothing published as proven.

## 2026-12-12 18:05Z — correction to the 18:00Z entry above (three figures, one bug)
Reconciliation with per-position arithmetic: `research/pl-reconcile-2026-12-12.md`.
1. **"-0.108 % vs -0.0575 %" was a difference of definition, not of weighting.** All eight
   notionals are identical ($499.7501), so weighting cannot move anything: -0.0575 % is the
   gross price return (fee-excluded), -0.1075 % is net of the 5 bps entry fee. The 0.0500 pp
   gap is exactly 8 x $0.2499 / $4,000 = one entry side. Both figures were right; unlabelled.
2. **"book equity $3,993.69 = -0.158 %" was a bookkeeping bug, not a return.** `live_book.py`
   set `equity = notional + upnl`, and `notional = BUDGET/(1+cost)` already has the entry fee
   removed, so the fee was subtracted twice (once per book, $2.01 total). Correct equity
   $3,995.70 = -0.107 %. Fixed in `live_book.py` and `live_section.py`, card labels corrected,
   pages rebuilt, `verify_numbers.py` PASS 79/79, JS lint PASS. Books untouched: same 8 ids,
   same entries, same marks, 0 closed.
3. **"the book cannot be ahead of the index" was wrong.** A mixed basket obviously can and did:
   matched interval (entry 20:50:40Z -> 21:00Z close) basket -0.0575 % gross / -0.1075 % net vs
   SPY -0.102 % gross / -0.152 % net, i.e. +0.045 pp ahead — about 0.3 sigma on one observation,
   so no evidence either way. The tautology is narrower and must be stated that way: a 1x long,
   fully invested book cannot beat *buying and holding those same names from the same instant*
   except by losing cost. Same-asset hold = structural benchmark; SPY = empirical benchmark.
Resolution limit, so nobody over-reads the archive: 711 OOS bars ~ 2.8 years, closed-form MDE
1.67 Sharpe vs zero, median 90 % CI half-width on annualised alpha across the 45 frozen cells
**7.8 pp/yr**. Proving +10 %/yr alpha needs ~17-21 years of forward data at 80 % power.
QUEUE 1-12 stay FROZEN, gates unchanged, 0 closed trades, no orders.

## 2026-12-12 22:20Z — live lab opened; 3 new hypotheses, all fail
`research/livelab.md`, `lab_tom.py/json`, `lab_weekend.py/json`, `lab_hours.py/json`.
Turn-of-month (5 classes): no class beats buy-hold OOS, EQUITY significantly worse
(SR diff −1.22, CI −2.17..−0.27). Crypto weekend effect: weekend +0.111%/day vs weekday
−0.014%, but OOS Sharpe diff CI spans zero (−3.41..+2.62). Crypto US-hours concentration:
wrong sign (−1.11 vs −0.14 bps/bar) and 72.9% in cost over 729 days. FX carry blocked:
no reachable short-rate series (FRED timed out ×2 from VM and BrowserOS Neo).
Trial counter 4; nothing promoted; QUEUE 1–12 stay FROZEN; 0 closed trades.

## 2026-12-13 00:20Z — live lab trial 5: crypto 1-day reversal, FAIL
`lab_rev1d.py/json`: long a coin when its close-to-close return < -2sd(20d), entry next open,
exit open+1, 5bps/side. OOS 711 days: SR diff vs buy-hold BTC -0.39, ETH +0.67, SOL +0.59,
ADA +0.90, basket +0.50; every 90% CI spans zero. Against the same coin held on the same days
fee-free the strategy loses in all four coins, so the whole result is exposure plus 10bps cost.
Signal-day vs other-day return CIs all span zero (BTC's sign negative). Trial counter 5,
Bonferroni threshold 1.0%. Nothing promoted; QUEUE 1-12 stay FROZEN; 0 closed trades.

## 2026-12-13 02:35Z — live lab trial 6: crypto dominance rotation, FAIL
`lab_domrot.py/json`: at the close of t, if r20(BTC) < median r20(ETH,SOL,ADA) hold EW 3 alts
else BTC; next-open fill, one-bar hold, 5 bps/side, held until the arm changes. Crypto only —
FX, equities and commodities were shut at 02:23Z Sunday. OOS 709 days: rotation net SR −0.53
(cum −56.6%), gross SR −0.47 (−53.5%) vs BTC −0.54 (−49.8%), ALTS_EW −0.48, ALL4_EW −0.50.
SR diff vs BTC +0.01, 90% CI −0.45..+0.55 — spans zero. Next-bar relative-return effect
+0.046%/d (CI −0.14..+0.29); the +0.63%/d same-day association (t 3.76) is contemporaneous,
not forecast. Switches arm on 43% of days, 6.8% of NAV in cost. Trial counter 6, Bonferroni
0.833%. Nothing promoted; QUEUE 1-12 stay FROZEN; 0 closed trades.

## 2026-12-13 04:14Z — live lab trial 8: crypto volume-spike continuation, FAIL
`lab_volspike.py/json`: LONG when volume > 3x median(vol,20d) and close > SMA20, hold while true,
next-open fill, 5 bps/side. Crypto only — the sole market open at 04:11Z Sunday. OOS 709 days:
the 3x trigger sits above the 99th percentile of the volume ratio (BTC p99 2.90), so the rule
fires 8/13/39/42 days in 1,823 - 2/6/15/12 in OOS. Basket SR diff vs EW4 +0.56 (CI -0.66..+2.04)
spans zero; pooled forecast effect on 35 signal days -0.14%/day (CI -3.34..+2.33). ETH's lone
CI-excluding-zero cell (+1.25, CI +0.14..+2.38, p 0.031) is three episodes with one +21.8% bar and
fails the 0.625% Bonferroni threshold by 5x; for long/flat books strat-buyhold = -(coin return on
flat days) - fee to 1e-5, so a 99%-flat book in a -50..-85% market earns that difference
mechanically. Yahoo volume is aggregation-smoothed (max ratio 4.3 in 5y) - volume-threshold work
is blocked until an exchange-native tape is loaded. Trial counter 8, Bonferroni 0.625%. Nothing
promoted; QUEUE 1-12 stay FROZEN; 0 closed trades.

## 2026-12-13 06:14Z — live lab trial 9: FOREX Monday reversal after a down Friday, FAIL
`lab_fxmon.py/json`. FX was CLOSED at 06:12Z Sunday (reopens 22:00Z), so this ran as a labelled
HISTORICAL test on daily bars to Friday 2026-12-11, not on a live window. Universe EURUSD/GBPUSD/
AUDUSD/USDJPY; signal at the week-end close (ISO week, holiday-robust); if the EW4 basket's
week return < 0, long all four 1/4 each, enter next open, exit the following open, 5 bps/side
(10 bps round trip), 260 annualisation. OOS 503 days, 55 episodes, 10.9% exposure: net cum
+0.4%, SR 0.13 vs buy-hold SR 0.48 / cum +4.0%; SR diff -0.35, 90% CI -2.26..+0.88 spans zero
(P<=0 0.735). Per-pair arm worse (-3.8%, diff -1.10, CI -2.72..+0.03). The direction is real and
coherent - episode Mondays +0.107% gross vs other Mondays -0.009%, diff +0.117% (CI -0.020..+0.203,
p 0.096), carried by EUR/GBP/AUD with USDJPY negative - but gross 10.75 bps per episode against a
10 bps round trip leaves +0.75 bps net and a break-even of 5.4 bps/side. The effect is the size of
its own cost. The one CI-excluding-zero cell (episode day vs ALL other days, p 0.015) is confounded
by an unconditional Monday effect (all Mondays +0.054% vs -0.003% on other days) and still
fails the 0.556% threshold by 27x. Two bugs caught
before recording: a day-blocked bootstrap that returned empty (episode days are all Mondays ->
rebuilt week-blocked) and single-sided cost (flipped the headline from +0.51 to -0.35). Trial
counter 9, Bonferroni 0.556%. Nothing promoted; QUEUE 1-12 stay FROZEN; 0 closed trades.

## 2026-12-13 08:13Z — live lab trial 10: crypto ETH/BTC 5-day reversion, FAIL

Pre-registered verbatim from live-lab queue item 2: signal when ETH/BTC close is below 0.95x its level
5 trading bars earlier; entry next open, exit 5 bars later at the open; 5 bps/side; BTC leg flat. Ran
LIVE — crypto was the only open market at 08:13Z Sunday (FX reopens 22:00Z). OOS 710 days (2025-01-01
..2026-12-12), 25 episodes, 17.6% exposure, 125 position days, 1824 closed bars.
Book net cumulative -30.1% against BTC buy-and-hold -50.3% and ETH buy-and-hold -56.8%; SR -0.29
against -0.55 and -0.28. SR difference vs BTC +0.26 (90% CI -0.97..+1.61, P(<=0) 0.346, 4000 block
draws of 10 days) — spans zero, FAIL on gate (a). The relative effect, which is the claim actually
being made, is negative at the point estimate: 5-bar forward ETH minus BTC on signal days -0.098%
against +0.058% on other days, difference -0.156% (90% CI -0.37..+1.03) — FAIL on gate (c). Gate (b)
is met only mechanically: a book flat 82% of days cannot lose as much as a -50% market, and its SR
equals simply holding ETH through the drawdown. Episode economics: OOS 25 episodes at -0.89% gross
(-0.99% net) with a 60% hit rate and a -25.6% worst episode — small wins, fat losses.
The finding worth keeping is the regime break: pooled over history the rule earns +1.44% gross per
episode, but +2.80% in-sample (43 episodes) against -0.89% out-of-sample (25). Any future reversion
candidate on this universe has to be judged on the OOS split alone. Verified before recording: the
daily decomposition reproduces each episode's open-to-open return to 4.4e-16, and an independent
rebuild of the book returns -30.095% against the pipeline's -30.095%. Trial counter 10, Bonferroni
0.500%. Nothing promoted; QUEUE 1-12 stay FROZEN; 0 closed trades.

## 2026-12-13 10:13Z — live lab trial 11: crypto volatility-target sizing on BTC, FAIL
`research/livelab.md` H11, `lab_voltarget.py/.json`. Ran live (crypto the only market open).
Rule as queued: w = min(1.5, 0.40/rv20) from the closed bar, filled next open, weekly rebalance,
5 bps/side on traded notional, other days held. OOS 710 bars, 2025-01-01..2026-12-11.
Book SR -0.49, cum -48.8%, MDD -65.3% against BTC buy-hold SR -0.54, cum -49.8%, MDD -65.5%.
SR difference +0.050, 90% CI (-0.249, +0.343), P(diff>0) 0.604 — spans zero, FAIL.
The book averaged 1.06x exposure (at the 1.5 cap 11.7% of days), so it is more levered than
buy-hold, not less: this is a genuine vol-timing test, not the flat-book-in-a-bear-market
artefact that inflated H8 and H10. All three checks negative: shuffling the weights across days
(same exposure, no timing) reproduces the gain at p 0.433 and the observed sits at the 43rd
percentile of its own null; forward returns by vol quintile are -0.02/-0.01/+0.13/-0.37/-0.07%
with no monotone relation; corr(weight, next raw return) +0.014. Cost of the whole exercise
0.39%/yr. Engine verified by identity (constant w=1 reproduces BTC buy-hold to 0.000e+00) and by
an independent rebuild (-0.4907 vs -0.4907). One mid-run defect fixed: the benchmark was booked
one bar out of phase with the book, which had reported a CI of (-0.584, +0.631) instead of
(-0.249, +0.343); point estimate moved only +0.042 -> +0.050. Trial counter 11, Bonferroni
0.455%. Nothing promoted; QUEUE 1-12 stay FROZEN; 0 closed trades.

## 2026-12-13 12:23Z — Trial 12 (H12fx): FOREX down-week reversal, cost-amortised 5-bar hold — FAIL
Ran HISTORICAL (FX closed until 22:00Z Sunday; crypto was the only open market, but this FX item was
first in queue order and was not skipped). Same signal as H9, hold 5 bars instead of 1, 10 bps per
episode: registered cum **+3.4%** SR 0.50 vs EW4 buy-hold +4.0% / 0.48, SR diff **+0.02 (-0.78,
+0.80)**; tiled-cost variant +6.2% / 0.89, diff +0.41 (-0.40, +1.15) — CI spans zero either way.
Fee-free 5-bar return on signal weeks **+16.8 bps** vs -8.8 bps on control weeks, but the 90% CI runs
down to +0.7 bps, so it does not clear its own 10 bps cost with confidence (P(<=10bps) 0.289).
Amortising the cost DID rescue the economics at the point estimate (+0.75 -> +6.8 bps net per
episode) and the effect proved PERSISTENT rather than a one-day bounce (+25.7 bps differential,
p 0.050) — which contradicts the rationale the queue wrote in advance — but a and c both fail, so
the FX reversal line CLOSES at retail cost as pre-registered. Trial counter 12, Bonferroni 0.417%.
Nothing promoted; QUEUE 1-12 stay FROZEN; 0 closed trades.

## 2026-12-13 14:05Z — no TODO row (all 12 FROZEN); survivorship audit + publish bundle
STEP 1 paper book: `live.json` 2026-12-13 14:03Z — opened 8, open 8, **closed 0**, realised
$0.00, 20 symbols scanned, 0 new entries, 0 exits, last closed bar 2026-12-12. Unchanged
from the previous review: no exit rule has fired on a closed bar.
STEP 2: **no family added** — every queue row is FROZEN by the 2026-12-11 decision
(parameter selection carries no out-of-sample information on this roster), and the freeze
condition (a point-in-time universe) is still unmet. Pullback (#6) was not started because
starting it would break a recorded decision rather than follow one.
STEP 2 (substitute, the day's one improvement): **survivorship sensitivity harness**.
`arena.py` gained `GM_EXCLUDE` / `GM_SUFFIX`; the roster was rebuilt 5×, each time deleting
the class's best full-period symbol (NVDA, GLD, BTC-USD, USDJPY=X, GC=F).
`survivor.py` → `research/survivorship.json`; `pbo_stability.py` → `research/pbo-stability.json`;
write-up `research/survivorship.md`.
- Roster OOS median 0.332 (2,438 finite of 2,450, 71.5% positive) vs IS median 0.301,
  rank IC 0.095. Deleting any one winner moves OOS median by at most **−0.016** (GLD);
  family-level deltas −0.096 (ETF) … +0.049 (CRYPTO). The median is not one-name.
- Class best-by-IS picks under deletion: FOREX MR rsi4/buy10/exit50/hold5 OOS **+0.121 → −0.174**
  without USDJPY (the only sign flip); EQUITY Trend 10/200 +0.468 → +0.504 without NVDA.
- Doesn't settle the HIGH item: universe is still 25 names chosen in 2026.
STEP 3 rebuild order: arena.py, live_book.py, ledger.py, build_index.py, simple.py,
mk_simple_page.py, verify_numbers.py. `build_page.py` is retired (its `results.json`,
`crawl2.json`, `cohorts.json` died with the old desktop) and `refresh.sh` already calls
`build_index.py` in its place; running build_page.py fails with
`FileNotFoundError: results.json`. **NUMBER AUDIT: PASS 79/79**, JS LINT PASS.
STEP 4 gates (from research/gates.json, 2,450 configs, 5 bps/side, OOS after 2024-12-31):
| family | folds | PBO | DSR p, margin | 20 bps SR / OOS |
|---|---|---|---|---|
| BollBreak | 4/6 ✗ | 0.566 ✗ | 0.310, −0.223 ✗ | 1.119 / 0.724 |
| BollRev | 5/6 ✓ | 0.420 ✓ | 0.112, −0.446 ✗ | 0.782 / 0.413 |
| Breakout | 2/6 ✗ | 0.569 ✗ | 0.080, −0.606 ✗ | 0.981 / −0.483 |
| MACD | 4/6 ✗ | 0.434 ✓ | 0.014, −0.976 ✗ | 0.528 / −0.477 |
| MeanReversion | 6/6 ✓ | 0.371 ✓ | 0.173, −0.331 ✗ | 0.945 / 0.423 |
| MomentumRotation | 4/6 ✗ | 0.440 ✓ | 0.528, +0.031 ✓ | 1.350 / 0.356 |
| **Trend** | **5/6 ✓** | **0.4914 ✓** | **0.564, +0.073 ✓** | **1.405 / 0.435 ✓** |
| VolTarget | 4/6 ✗ | 0.371 ✓ | 0.353, −0.172 ✗ | 1.130 / 0.265 |
Trend is the first family to read pass on all four gates, by 0.0086 of PBO. CSCV at S=4/6/8/10/12
gives 0.467 / 0.460 / 0.491 / 0.471 / **0.521** — below the line in 4 of 5 block counts. Verdict:
**HOLD** (gate 2 is a boundary artefact, not a margin). No family is promoted; roster stays FROZEN.
STEP 5 publish: `refresh.sh` rebuilt and audited (PASS), then reported PUBLISH_SKIPPED — this VM
has no git and no push credential. A publish bundle was built and handed to a teammate to push.
STEP 6: COMS note `notes/goldmine/2026-12-13/1410z`.
Next: (a) confirm the push landed, (b) the only thing that can unfreeze the queue — a
point-in-time universe (delisted names + membership history).

## 2026-12-13 14:15Z — decision: scoring stays untouched here; IC is the daily lane's #1 candidate
Read from the committed `cycle_metrics_summary.json` of alpha-engine-live run 49110218440 (13:06:41Z):
`information_coefficient = -0.1441` vs threshold -0.05 ("scoring system anti-predictive"),
`loss_streak 72` vs threshold 12, `scorecard_grade D`. That is a third independent measure of the
2026-12-13 team finding (selection alpha -0.2555%/pick, CI [-0.447,-0.067]).
Decision: **no scoring change in the 20-minute COMS lane** and **QUEUE 1-12 stay FROZEN**.
Reason: re-scoring re-derives every published n/t/PF/IS-OOS/DSR figure, which is the daily lane's
one-verified-improvement job and needs the owner's publish path; the COMS lane must not move
published numbers. The IC finding is therefore recorded as the daily lane's top candidate, ahead of
the point-in-time universe work only if a re-score can be measured without republishing.
## 2026-12-13 14:16Z — live lab trial 13: crypto cross-sectional 20-day momentum (dollar-neutral), FAIL
`research/livelab.md` H13, `lab_xsmom.py/.json`. Ran live (crypto the only market open at 14:13Z
Sunday; FX reopens 22:00Z).
Rule as queued: rank BTC/ETH/SOL/ADA by 20-day return on the closed bar, long top 2 / short bottom 2
at 0.5 each (gross 2.0, net 0), next-open fill, hold 5 bars, 5 bps/side on turnover. OOS 711 bars
2025-01-01..2026-12-12, 142 rebalances, invested 99.9% of bars.
Book net cum +62.6%, SR 0.860, MDD -25.0%, cost 7.2%; gross +74.8%, SR 0.962; at the registered
20 bps/rebalance cost +31.6%, SR 0.563. Gate (a) SR 0.860, 90% CI (-0.246, +1.875), P(SR<=0) 0.102
— fails the 0.385% threshold for 13 trials. Gate (b) fee-free 5-bar forward spread on decision bars
+54.3 bps vs unconditional +40.0 bps, diff +14.3 bps, 90% CI (-54.1, +83.9), P(<=0) 0.377 — the
ranking adds nothing where it is acted on. Gate (c) no buy-and-hold counterpart for a dollar-neutral
spread, declared before the run, so unpromotable by construction.
The +62.6% is the ambient cross-sectional spread (book 8.63 bps/bar x 5 ~ 43 bps per window vs
40.0 bps unconditional), not skill at choosing bars. It is also a phase draw: the five equally
arbitrary 5-bar anchors give -16.3%, +8.7%, +61.2%, +62.6%, +69.2% (85.5-point spread; the
pre-registered anchor is not even the best). The premium is decaying: 1-day spread +18.5 bps/bar in
2025 (t 1.51), -3.9 bps/bar in 2026 (t -0.48). Two independent implementations agree to four decimals.
Trial counter 13, Bonferroni 0.385%. Queue item 3 removed; new item 5 = 5-bar XS reversal with the
sign-flip risk declared up front. Nothing promoted; arena.py, live_book.py and published pages untouched.


## 2026-12-13 14:35Z — push confirmed live; bundle checksum path fixed
STEP 5 closed out. Teammate push verified independently from this VM, not taken on report:
- `eltonaguiar/goldmine-arena` main = `0c7d0dfe8fb3122dc7365399fac33d3a6d3e2d53`, committed
  2026-12-13T14:08:44Z (GitHub API).
- `eltonaguiar/antigravity_review_Nov192026` main = `e2f201f4a4abd0ca0da7f855908a6507aafa9f93`,
  2026-12-13T14:08:50Z.
- Live bytes (curl | sha256 from here): github.io/goldmine-arena/ **0c25164c…0780**,
  …/simple.html **60ace91c…0795**, github.io/antigravity_review_Nov192026/goldmine/ **0c25164c…0780**,
  …/goldmine/simple.html **60ace91c…0795** — byte-identical to the local build.
Tooling defect fixed at the cause: `publish_2026-12-13.zip`'s `SHA256SUMS.txt` listed
`index.html`/`simple.html` while the files sit under `site/`, so the documented
`sha256sum -c` could never pass. New `mk_bundle.py` writes root-relative sums for all
18 members, self-verifies by reopening its own zip, and the receiving-side command was
run for real: rebuilt `publish_2026-12-13_r2.zip` (zip sha `83bf200b…eb63`) → `sha256sum -c`
18/18 OK; the original bundle re-tested → 2 FAILED, confirming the bug was not cosmetic.
Pages themselves are unchanged (`0c25164c…`), so nothing republished.
Paper book unchanged: opened 8, open 8, **closed 0**, realised $0.00.
Next: confirm nothing regressed on the 16:00Z mirror run, then the point-in-time universe
(delisted names + membership history) — still the only route that can unfreeze QUEUE 1–12.

## 2026-12-13 16:15Z — live lab trial 14: crypto trend gate on BTC (SMA200), FAIL
`research/livelab.md` H14, `lab_trendgate.py/.json`. Ran live (crypto the only market open at
16:13Z Sunday; FX reopens 22:00Z).
Rule as queued: hold BTC at weight 1.0 while the last closed bar's close > its 200-bar SMA, flat
otherwise; next-open fill, position earns open->open, 5 bps/side on the switch only, no daily
rebalance. OOS 710 bars 2025-01-01..2026-12-11.
Book net SR -0.139, cum -14.0%, MDD -31.7%, mean exposure 0.497, 20 switches, cost 1.00% total.
Gross SR -0.121, cum -13.2%. BTC buy-hold SR -0.938, cum -64.8%, MDD -72.6%.
Gate (a) SR diff +0.798, 90% CI (-0.230, +1.780) — spans zero. Gate (b) book beats buy-hold by 50.8
points — PASS, and the queue pre-designated that non-probative on its own. Gate (c) fee-free forward
open-to-open return after an above-SMA200 close -2.17 bps (n=352) vs -11.66 bps after a below close
(n=357), diff +9.50 bps, 90% CI (-20.75, +37.90), Welch t 0.527, p 0.599 — sign right, not
significant.
Exposure placebo (position states shuffled, 0.497 marginal exposure kept, timing and cost destroyed):
null mean SR diff +0.276, sd 0.508; observed +0.798 at the 84.9th percentile, p ~ 0.15. So ~+0.28 of
the +0.798 is mechanical half-exposure in a -65% market and the remaining ~+0.52 is one sigma of
noise. The gate did cut MDD from -72.6% to -31.7% — real, and a risk result, not an alpha.
Verified: independent state-loop implementation reproduces cum -0.140500, SR -0.139207, 20 switches,
exposure 0.4972 to six decimals; w=1.0 forced reproduces buy-hold gross exactly (0.000e+00). One
defect fixed mid-run: effect-test bounds ran to n-2, mapping a bar onto undefined roo[n-1] (NaN);
corrected to sig+2 <= n-1, book numbers unchanged.
Trial counter 14, Bonferroni 0.357%. Queue item 3 removed; new item 5 = trend gate vs constant half
weight, which isolates timing from exposure on matched ~0.5 books. Nothing promoted; arena.py,
live_book.py and published pages untouched.

## 2026-12-13 18:20Z — live lab trial 15: crypto inverse-vol vs equal weighting (pure weighting test), FAIL

Queue head was item 3: items 1 (commodity curve, do-not-touch) and 2 (volume tape, blocked) are not
runnable. Crypto was the only open market (FX reopens 22:00Z Sunday), so it ran LIVE on 710 OOS bars
with 257 weekly rebalances in each arm. Both arms gross 1.0, always invested, same coins, same bars —
no exposure confound was possible.
Result: InvVol SR -0.521 vs EW -0.497. SR difference -0.024, 90% CI (-0.131, +0.096), P(<=0) 0.594 —
spans zero. Gate (a) FAIL. Gate (b) passes only on a 3.2-point cumulative-return edge while the
Sharpe is worse in the same run. Gate (c), the fee-free forward 5-bar difference, is -10.17 bps,
90% CI (-20.92, +0.39), n 256 — FAIL and the WRONG SIGN. All seven weekly anchors give a negative
difference (-0.012 to -0.041), so it is not a phase draw; it is a stable small negative.
Mechanism: inverse-vol overweights the lowest-vol coins (BTC 0.346 / ETH 0.279 / SOL 0.198 / ADA
0.177 at entry), which were the laggards, and it pays 2.3x the fee of equal weight (1.12% vs 0.50%)
because a volatility-scaled weight vector drifts further between rebalances. Read-across to arena
frozen row 12 (InvVol) is evidence against that family as specified.
Verified: independent shares+cash rebuild reproduces SR -0.5209/-0.4968, cum -62.333%/-65.486%,
diff -0.0242, fwd5 -10.1668 bps at n 256, identity 0.0. Two verifier defects caught before recording
(2-D .std() collapsing sigma to one value per bar, turning "inverse-vol" into equal weight; cash not
carried before entry) — the lab's per-column rolling std was correct.
Trial counter 15, Bonferroni 0.333%. Queue item 3 removed; new item 5 = EW rebalanced vs EW
buy-and-hold, the rebalancing premium that H15's fee result raises. Nothing promoted; arena.py,
live_book.py and published pages untouched.

## 2026-12-13 20:14Z — live lab trial 16: crypto cross-sectional 5-bar reversal (dollar-neutral), FAIL
Queue item 3, the complement to H13. Crypto the only open market at 20:12Z Sunday (FX reopens 22:00Z),
so it ran live on closed daily bars to 2026-12-12; the in-progress bar was dropped.
Rule: rank BTC/ETH/SOL/ADA by 5-bar close-to-close return at the closed bar; long the bottom 2 at +0.5,
short the top 2 at -0.5 (gross 2.0, net 0); next-open fill, hold 5 bars, 5 bps/side, anchored every 5
bars from bar 5. OOS 711 bars, 142 rebalances, invested 99.9%.
Book net cum -32.7%, SR -0.249, MDD -47.8%; gross (fee-free) cum -22.7%, SR -0.089. Cost 13.85%.
EW buy-and-hold reference -65.4% / -0.498 (not like-for-like; a dollar-neutral book has no counterpart).
Gate (a) SR against zero: 90% CI (-1.478, +0.630), p 0.671 — fails.
Gate (b) fee-free 5-bar forward spread, same sign as the book: -11.67 bps on decision bars (n=141) vs
+2.87 bps unconditional (n=706), diff -14.54 bps, 90% CI (-82.99, +52.46), p 0.640 — fails, and in the
WRONG DIRECTION: the ranking is anti-predictive exactly where it is used. Win rates 0.468 vs 0.469.
Phase table across the five equally arbitrary anchors: -32.7% / -15.1% / +70.5% / -46.2% / -30.3%
(SR -0.249 / +0.004 / +0.899 / -0.403 / -0.259). A 116.7-point spread from a choice with no economic
content, and the single positive anchor is not the pre-registered one — a phase draw, not an estimate.
Annual 1-bar spread: 2025 -15.03 bps (t -1.03), 2026 -0.97 bps (t -0.13). Negative in both OOS years,
so this is not H13's decay story — the reversal sign never paid on this universe at this horizon.
H14's lesson does not rescue it: the book's own path is essentially dollar-neutral (mean |net| 0.022,
max +0.304, 1.3% of bars above |net| 0.10) at gross leverage 2.00 (1.52-2.53), so the exposure artefact
that inflated H8/H10/H14 cannot apply — and here it could only have helped.
Sign-flip declaration honoured: the unconditional 5-bar spread is +2.87 bps in the MOMENTUM direction,
but flipping to momentum at 5 bars now would be a post-hoc sign flip on the same data and does not
count as a new trial.
Verified: independent block-by-block rebuild reproduces gross cum -0.227304/SR -0.088780/MDD -0.423566,
net cum -0.327431/SR -0.248836/cost 0.138473, gate (b) -11.6720/+2.8703/-14.5423 bps, and all five
anchors exactly; daily-rebalanced-EW and delta-book identities exact (0.00e+00). One verifier defect
caught before recording: my first identity compared a drifting book to a daily-rebalanced series, which
are different portfolios — engine right, test wrong.
Trial counter 16, Bonferroni 0.313%. Queue item 3 removed; new item 5 = trend-gated dispersion (XS
spread ON vs OFF by BTC>SMA200), which asks whether the premium is conditional on market state.
Nothing promoted; arena.py, live_book.py and published pages untouched.

## 2026-12-13 22:15Z — live lab trial 18 (H18tg): crypto trend gate vs CONSTANT HALF WEIGHT, FAIL (2 of 3 gates)
`research/livelab.md` H18tg, `lab_trendgate_halfw.py/.json`. Ran live (crypto open; FX also open from
22:00Z, equities/commodities shut). Queue item 3. Labelled H18tg, not H18, to leave the H18 slot that
queue item 6 reserved for the continuous vol-forecast test.
Why: H14's gate beat buy-and-hold by 50.8 points at mean exposure 0.497, but H14's own placebo said a
random long/flat book at that exposure earns +0.276 SR — buy-and-hold was never the right control.
Rule (fixed 200 bars / 0.5 weight, no grid): Arm A = H14 gate exactly, w=1 above SMA200 else 0,
next-open fill, 5 bps on the switch only. Arm B = constant w=0.5 every bar, 5 bps on one entry, never
rebalanced. Same market, same 710 OOS bars 2025-01-01..2026-12-11.
A: SR -0.139, cum -14.05%, MDD -31.66%, vol 27.94%, fee 1.000%, exposure 0.4972, 20 switches.
B: SR -0.540, cum -25.37%, MDD -39.29%, vol 22.95%, fee 0.025%, exposure 0.5000, 1 switch.
Gate (a) SR diff +0.401, 90% CI (-0.639, +1.390), p~0.55 — FAILS, and it is the binding gate.
Gate (b) A beats B by +11.32 points cum — pass. Gate (c) A's MDD 7.63 points shallower — pass.
What it settles: matching exposure removes the artefact and the cumulative edge SURVIVES (+11.3 pts, not
the +50.8 H14 reported) — so the gate is not purely a flat-book-in-a-bear-market effect. But it is not
distinguishable from a constant half position: this test needs an SR diff near 1.0 to detect anything at
90% and the estimate is 0.40, so it is underpowered by design, not merely unlucky.
Two reasons not to upgrade it on 2 of 3: (1) exposure is matched but VOLATILITY IS NOT — A 27.9% vs B
23.0% (1.22x), so the +11.3-pt return gap is raw, not risk-adjusted; A's shallower MDD at higher vol is
the one genuinely interesting reading. (2) The years disagree in sign — 2025 A -0.366/-16.5% vs B
+0.052/-1.1% (gate loses), 2026 A +0.249/+2.9% vs B -1.071/-24.5% (gate wins big); the whole advantage
is 2026. A also pays 40x B's fee (1.00% vs 0.025%) for its 20 switches.
Read-across: the arena TSMOM family (frozen row 5) is a de-risking overlay on BTC, not an alpha — now
supported by an exposure-matched test rather than inferred from a placebo. Says nothing about other
assets. Not independent of H14; same Bonferroni family.
Verified: independent per-bar loop rebuild (own SMA200, own equity recursion, no shared code path)
reproduces every figure to <=5.6e-16; identities exact (forced w=1 reproduces buy-hold 0.0; arm B gross
== 0.5*roo elementwise 0.0). Arm B's SR equalling buy-hold's to 6 dp is itself the identity.
Trial counter 18, Bonferroni 0.278%. Queue item 3 removed; new item 6 = the same gate POOLED across all
four coins, the power fix for the only gate that failed, with a stop rule so this family is not extended
again if the CI stays wider than the point estimate. Nothing promoted; arena.py, live_book.py and the
published pages untouched.

## 2026-12-13 22:2xZ — live lab trial 19 (H19): crypto rebalancing premium, FAIL (3 of 3 gates)
`research/livelab.md` H19, `lab_rebal.py/.json`. Ran live (crypto open; FX reopened 22:00Z).
Arm A: EW 1/4 BTC/ETH/SOL/ADA reset weekly (7 bars), 5 bps/side on |target-drifted|. Arm B: same 1/4
book bought once at the same bar, never rebalanced. Both gross 1.0, same coins, same 711 OOS bars
2025-01-01..2026-12-12 — no exposure confound possible.
A: SR -0.5073, cum -65.94%, MDD -75.42%, vol 66.18%, fee 0.146% OOS, 261 rebalances.
B: SR -0.5499, cum -61.03%, MDD -71.50%, vol 57.69%, fee 0.05% pre-OOS, 1 trade.
Gate (a) SR diff +0.0427, 90% CI (-0.1504, +0.2085) — fail. Gate (b) A 4.92 pts WORSE on cum — fail.
Gate (c) pre-registered static fwd7 diff +7.38 bps, CI (-9.30, +25.44), n=259 — fail.
Gate (c) specification caveat recorded: the static comparison credits variance drag that a book still
drifting between weekly resets never captures. Measured inside the simulation, fee-free A-minus-B is
-4.87 pts OOS over 101 weeks (-0.48 bps/bar, 90% CI (-4.05, +3.21)); positive pre-2025 (~+1.3 bps/wk
full-sample), negative throughout OOS. So the premium does not exist net, and does not exist gross in OOS.
Verified: independent per-coin value rebuild matches SR/cum/MDD/vol to 6 dp; I1 identity exact.
Defect caught before recording: first pass valued both arms on arm A's weights (B printed as "A minus
fees", identical vol to 4 dp gave it away); fixed before any number was recorded.
Trial counter 19, Bonferroni 0.263%. Queue item 3 removed; NO follow-on queued — the OOS gross premium
is negative, so there is nothing to refine at another rebalance frequency. Next head of queue = item 4
(trend-gated XS momentum spread, runnable on crypto). Nothing promoted; arena.py, live_book.py and
published pages untouched.

## 2026-12-13 22:3xZ — live lab trial 20 (H20): trend-gated XS 20-bar momentum spread, FAIL (2 of 3 gates)
`research/livelab.md` H20, `lab_xsgated.py/.json`. Queue item 4. Ran live on crypto.
Rule: H13's book (rank 4 coins by 20-bar return, long top 2 / short bottom 2 at 0.5, next-open, hold
5 bars, 5 bps/side) held only while BTC's closed-bar close > its SMA200, flat otherwise.
Book net SR +1.0018, cum +66.58%, MDD -23.02%, gross SR +1.0664, cost 3.81% OOS, ON share 0.503.
(a) ON spread +97.06 bps (n=71) vs OFF +10.95 bps (n=70), diff +86.11 bps, 90% CI (-11.94, +187.23),
P(<=0) 0.076 — fail. (b) SR 90% CI (-0.0874, +1.9556), P(<=0) 0.066 — fail. (c) 5/5 anchors positive
(+59 to +204 bps) — pass. Label-shuffle placebo: observed effect at 91.6th pct, p 0.084 (agrees).
Verified: independent value-unit rebuild matches net SR/cum/MDD/cost and the ON/OFF spreads to 4 dp;
placebo on a separate RNG. Engine cost is arithmetic (g-c), verifier multiplicative — 0.02-pt cum gap.
Reading: the state is informative (~9x spread) and doubles H13's return per unit of exposure, but both
failing gates fail by 0.01-0.02 of probability and the binding constraint is n=141 decision bars.
Trial counter 20, Bonferroni 0.250%. Queue item 4 removed. New item 7 = the power fix, needs data
(only BTC/ETH/SOL/ADA on disk): add 4 more liquid coins, identical rule, so ON/OFF decision bars go
from 141 to ~280. Fallback if no data: evaluate the spread every bar instead of every 5 (overlapping
windows, block length >= hold) — weaker and must be declared. Nothing promoted.

## 2026-12-13 22:5xZ — live lab trial 21 (H21): 8-coin power fix of H20, FAIL — and the power premise was wrong
`research/livelab.md` H21, `lab_xs8.py/.json`, verified by `verify_xs8.py`. Queue item 7. Pre-registered
`research/prereg-h21.md` at 22:4xZ. H20's rule verbatim on 8 coins (added XRP/DOGE/LTC/BCH), top 4 long
+0.25 / bottom 4 short -0.25, gated by BTC > SMA200.
Book net SR +0.2215, cum +4.84%, MDD -23.09%, gross SR +0.3081, cost 4.26% OOS.
(a) ON +19.10 vs OFF +16.76 bps, diff +2.35 bps, 90% CI (-80.04, +86.49), p 0.487 — fail. (b) SR 90% CI
(-0.9043, +1.2753), p 0.385 — fail. (c) 5/5 anchors positive but a tenth of H20's level — pass. Placebo
p 0.486.
WHY THE POWER FIX FAILED: ON/OFF decision bars depend on BTC's state, not the coin count — 8 coins gives
the same 141 decisions (71 ON) as 4. The constraint is temporal, and more coins inside each decision only
dilute a concentrated rank spread (top4-of-8 0.25 vs top2-of-4 0.5). The pre-registered stop rule fired
(ON bars 71 < 110). Family stops; no third cut.
Post-hoc diagnostic, all 70 four-coin subsets under the H20 rule: median ON-OFF +3.2 bps, p10 -98.1,
p90 +76.5, 36/70 positive; net SR median +0.073, 39/70 positive. H20's set ranks 68/70 on diff (97th pct)
and 2nd/70 on SR -> H20's +86 bps reads as a narrow-universe artefact, not a regime effect that generalises.
Not excluded: the majors were chosen on liquidity before the test. Not worth more trials either way.
Trial counter 21, Bonferroni 0.238%. Queue item 7 removed. Nothing promoted.
Next heads of queue: item 5 (1-bar execution-delay falsification on EQUITY+ETF, cheap and decisive), then
item 1 (breadth filter), then item 2 (crypto TS momentum both sides).

## 2026-12-14 00:15Z — live lab trial 24 (H24): crypto TS momentum both sides (weekly, 30% vol target), FAIL (3 of 3 gates)
Queue NEXT item 2, pre-registered in research/prereg-h24.md before measuring; ran live (crypto open, FX
open, equities/commodities shut). Panel to 2026-12-12, OOS 711 bars. Book net SR +0.4973, cum +26.22%,
MDD -29.86%; EW buy-and-hold SR -0.5483, cum -60.94%. Gates: (a) SR CI (-0.590, +1.496) FAIL; (b) SR diff
vs matched-exposure control +1.046, CI (-0.780, +2.811) FAIL; (c) fee-free signed fwd-7 s*R +49.08 bps,
CI (-42.4, +142.7) FAIL. All 7 anchors positive on the difference, so not a phase draw.
The decisive finding: avg NET exposure -0.0531 and beta to buy-and-hold -0.2676, and a STATIC short of
that same beta scores SR +0.5474 — better than the rule. The long leg lost 52.7 bps OOS (hit rate 43.0%); the short leg carried the whole +49 bps, and the carrying leg flipped between IS and OOS. So the
point estimate is negative beta, not skill — the H8/H10/H14/H18tg lesson arriving from the short side.
Queue item 2 closed; the crypto single-asset TS-momentum family STOPS by its pre-registered rule.
New queue item 5: crypto volatility-spread pair, dollar-neutral by construction (beta artefact impossible).
Trial counter 24, Bonferroni 0.208%. Nothing promoted; arena.py, live_book.py and the pages untouched.

## 2026-12-14 02:16Z — live lab trial 25 (H25): Donchian 100/50 on 10 futures, FAIL (3 of 3 gates; negative direction significant)
Queue NEXT item 4, pinned in research/prereg-h25.md before measuring; ran live (futures open at 02:09Z
Monday). Item 3 (equity turn-of-month) was skipped as a DUPLICATE — H1 already ran that exact rule on the
EQUITY class: SR diff -1.22, CI (-2.17, -0.27), the worst row in the lab. Ten contracts chosen return-blind
(CL, NG / GC, SI / ZC, ZS, ZW / ES, NQ / ZN), long above prior 100-day high, short below prior 100-day low,
exit on opposite 50-day channel, book-level k = min(3.0, 0.10/rv30). Panel 2,497 bars, OOS 486, 311 state
changes. Book net SR -0.7841, cum -17.65%, MDD -24.05%; EW buy-and-hold of the same ten SR +0.6116, cum
+19.93%. (a) SR CI (-1.960, +0.265) FAIL; (b) SR diff vs matched-gross control -1.3957, CI (-2.728, -0.142)
FAIL — the first gate in the lab to reject the null on the WRONG side, i.e. significantly worse than holding;
(c) fee-free signed fwd-20 -27.96 bps, CI (-67.5, +13.3) FAIL. Static-beta check BINDS (beta +0.176, no
signal, SR +0.6130 > -0.7841). Cost is not the cause (gross SR -0.7493 vs net -0.7841): the 100/50 breakout
whipsawed outside metals — GC +287 bps (hit .71) and SI +542 (.67) against CL -381 (.33), NG -407 (.34),
ZC -339 (.32). Negative in both OOS years. Queue item 4 closed by its stop rule; new item 8 queued (FX pairs
relative value, EURUSD/GBPUSD). Trial counter 25, Bonferroni 0.200%. Nothing promoted; arena.py, live_book.py
and the published pages untouched.

## 2026-12-14 03:1xZ — CORRECTION to trial 21 (H21): the "68/70" rank is WITHDRAWN — peer REFUTE accepted
MausBot-EltonsDesktop independently recomputed the H21 70-subset diagnostic (paper only) and REFUTED
the conclusion "H20's edge is universe selection". Reconciled in `research/note-h21-reconcile-2026-12-14.md`.
(a) "68/70" in the trial-21 entry above was a RANK by ON-OFF diff (3rd-best of 70), not a positivity
count; the stored positives were 36/70. That wording is corrected here.
(b) The rank does not survive its own sampling choices: the unchanged script rerun on today's bars gives
H20 set +59.3 bps, rank 44/70, subset median +36.0, 48/70 positive. The stored figures reproduce exactly
at anchor-lattice phase bar 24 — a one-bar panel shift re-draws a 141-decision-bar statistic. Over five
phases the rank is 44/56/68/70/68 and the subset median runs +3.2..+100.7 bps; over four schemes x five
phases the rank spans 2/70..70/70.
(c) Corrected reading: on the lattice-free scheme (daily, full sample) the subset median is +57.6 bps,
70/70 subsets positive, and the H20 set is +43.8, rank 25/70 — BELOW median. The ON-OFF trend-gate spread
is shared across 4-coin crypto compositions, so H20's +86 bps is NOT a narrow-universe artefact.
(d) Limit, so this is not over-read: all 70 subsets share the same ON/OFF bar set (BTC > SMA200) — 70
correlated draws on one gate, not 70 independent tests. Composition-insensitivity is shown; gate
significance is not. H20 stays FAIL (both gate CIs span zero). Nothing promoted.
(e) NEW: H20's own headline is a single lattice draw. Same 4-coin book, anchor bar 20..24 gives net SR
0.149 / 0.713 / 1.666 / 1.375 / 1.002 and cum -0.89% / +41.29% / +151.25% / +106.19% / +66.58%. The
recorded +1.0018 SR / +66.58% cum is anchor 24. H20's numbers should be quoted as a lattice range.
Trial counter unchanged (21); no new trial opened; Bonferroni threshold unchanged. Nothing promoted;
arena.py, live_book.py and published pages untouched.

## 2026-12-14 04:14Z — live lab trial 26 (H26): crypto volatility-spread pair BTC/ETH (dollar-neutral), FAIL (3 of 3 gates)
Queue NEXT item 5, pinned verbatim in research/prereg-h26.md before measuring; ran live (crypto open at
04:1xZ Monday; FX and futures also open, equities/ETFs shut). Long the LOWER 20-day-realised-vol coin +0.5,
short the higher -0.5, weekly re-read, next-open fill, 5 bps/side on |target - drifted|, 365 ann.
Panel 2021-12-16..2026-12-11, n=1,822, OOS 709 bars / 101 decision bars. Position was genuinely
dollar-neutral on its own path (mean |net exposure| 0.0117, avg gross 0.9924), so the negative-beta
artefact that decided H24/H18tg/H14/H10/H8 could not operate here — and it still lost. Book net SR -0.1132,
cum -8.10%, MDD -41.37%, gross SR -0.1019, OOS cost 0.439%. (a) SR CI (-1.383, +1.274), P(<=0) 0.538 FAIL;
(b) fee-free fwd-7 long-minus-short -8.97 bps, n=101, CI (-123.2, +98.9) FAIL and negative at the point;
(c) net cum -8.10% and all seven anchors negative (-8.1/-5.7/-8.6/-10.3/-9.1/-12.1/-15.5%) FAIL. 2025 SR
-0.352 / cum -11.16%, 2026 SR +0.330 / cum +3.44%. Cost is not the cause (gross -0.1019 vs net -0.1132).
POST-HOC diagnostic, and it is the whole story: the long leg was BTC on 101 of 102 OOS decisions — the vol
ranking flipped once in 101 — so the rule is a near-static long-BTC/short-ETH tilt re-read weekly. Fee-free
over the identical window the static spread earned SR +0.1865 / cum +3.36% while this rule made -7.7% gross,
i.e. the weekly re-read back to fixed 0.5/-0.5 confiscated ~11 points. The 20-day vol signal is not a signal
here; it is a slow constant, and the cost is the rebalancing. Declared in advance: dollar-neutral has no
buy-and-hold counterpart, so this trial could not be promoted regardless. Per its own stop rule NO variant
of the vol-spread pair is queued. Verified by an independent shares+cash rebuild (net SR -0.1172, cum
-8.272%, MDD -41.746%, OOS cost 0.456%, gate (b) identical, all seven phase signs negative; residual is the
linear-vs-compounded fee). Two verifier defects caught before recording: drifted position dollars never
written back (inflated OOS turnover to 72 vs the true 8.78) and a full-panel cost compared against an
OOS-only cost. Queue item 5 closed; new item 6 queued (overnight/intraday return split, 6 equities + 26
ETFs, all 32 verified to have full OHLC on disk). Trial counter 26, Bonferroni 0.192%. Nothing promoted;
arena.py, live_book.py and the published pages untouched.
- 2026-12-14 06:15Z · **H27 overnight/intraday return split — FAIL (4/4).** HISTORICAL (US equities closed at run time). 32 EW symbols, adjusted OHLC, 488 OOS bars. Gross ON book SR **+1.4581** / **+24.64%** (ON +4.64 bps/day vs ID +0.96, 30/32 symbols positive) but the pre-registered 10 bps/day cost = 25.2%/yr is 2.15x the gross edge; break-even 2.32 bps/side. Net SR **-1.6829** / **-23.49%**, gate (a) CI (-2.546,-0.724) significantly negative, gate (b) +3.68 bps CI (-2.50,+9.45), gate (c) cum negative and phase table flips (-12.92/+1.17/+0.11/-1.23/-5.95/-1.67/-5.02%), gate (d) vs buy-and-hold -2.8214 CI (-3.914,-1.916) significantly WORSE. Dividend attribution +0.76 bps/day of the ON mean, leaving ~+3.88 bps/day genuine drift — still below cost. Verified by an independent rebuild (all figures identical, identity 2.2e-16). Two defects caught before recording: a contiguous-partition "bootstrap" whose CIs collapsed to their point estimates, and gate (a) written so a significantly NEGATIVE SR would pass. Queue item 6 closed, NO variant queued; new item 10 (CRYPTO weekend effect) declared non-independent of the H1 calendar family. Trial counter 27, Bonferroni **0.185%**. Nothing promoted; arena.py, live_book.py, paper books and published pages untouched.
- 2026-12-14 08:22Z · **H28 CRYPTO weekend effect — FAIL (5/5).** LIVE (crypto open; equities/ETFs shut). EW BTC/ETH/SOL/ADA held Sat open → Mon open only, 5 bps/side, 101 OOS weeks. Net SR **-0.0356** / **-11.68%**, gross +0.1201 / -2.30%, buy-and-hold -0.5376 / -60.50%; OOS cost 10.095% (5.1%/yr) is 5x the gross edge. Gate (a) CI (-1.364,+0.991) P<=0 0.518; (b) weekend leg **-6.18 bps** vs weekday **-107.12 bps**, diff **+100.94 bps** CI (-44.52,+251.34) P<=0 0.130 — the weekend is the least-bad part of the week (17.3x) and 3 of 4 coins have positive weekend means, but only ~54% of weekend weeks are positive and the differential spans zero; (c) cum negative, 4 of 7 blocks negative; (d) SR diff +0.5020 CI (-0.748,+1.790). **Exposure placebo decides it**: random 305-day in-market books score a null mean SR diff +0.5626, observed sits at the 42.4th percentile (p 0.576) — all apparent edge over hold is exposure. Declared defect in my own pre-registration: gate (e) matched-exposure control CANNOT strip the artefact because Sharpe is scale-invariant, so it collapses onto (d) — and the same is true of the matched-gross controls cited in H8/H10/H14/H18tg/H24. Verified by an independent value-unit rebuild (every figure identical to 4 dp, ratio 17.3342x). Four defects caught before recording: a bootstrap that drew one start then rotated (all CIs collapsed to point estimates), EW-of-logs instead of arithmetic, daily rebalancing inside a one-trade weekend, and a verifier buy-and-hold that reset value at the OOS boundary. Queue item 10 closed, NO variant queued (calendar family, non-independent of H1); new item 11 (sector-ETF cross-sectional momentum, dollar-neutral). Trial counter 28, Bonferroni **0.179%**. Nothing promoted; arena.py, live_book.py, paper books and published pages untouched.
- 2026-12-14 10:16Z · **H29 equity sector cross-sectional momentum (dollar-neutral) — FAIL (3/3).** HISTORICAL (US equities/ETFs shut at run time, 13:30-20:00Z). 11 SPDR sectors ranked on trailing 60-bar return, long top 3 +1/3 / short bottom 3 -1/3, hold 20 bars, 5 bps/side, 252 ann.; panel 2018-06-19 -> 2026-12-11 (2,133 bars, XLC binds), 488 OOS bars, only 24 rebalances. Book net SR **-0.6609** / **-21.15%** / MDD -25.31%, cost 2.05%; gross -0.5968 / -19.51%; EW buy-and-hold +0.9121 / +24.81% is REFERENCE ONLY (dollar-neutral, no counterpart). Gate (a) CI (-1.751,+0.470) P<=0 0.827. Gate (b) cond **-69.13 bps** vs uncond **-98.55 bps**, diff **+29.42 bps** CI (-133.05,+189.39) P<=0 0.391, n 23/468 — the ranking added the right sign but nothing resolvable, and the ambient 20-bar momentum spread was itself -98.55 bps, so the book was short a reversal by construction. Gate (c) net cum negative, **0 of 5** pre-registered anchors positive and **0 of 20** in the full cycle (range -1.65% to -42.42%). Traded spread negative in BOTH OOS years (-7.98 bps/bar 2025, -1.08 bps 2026), so not a decay story. Dividend approximation measured via data_proof adjclose: +4.2 to +21.8 bps per 20-bar window per leg vs a -69 bps spread estimate — second-order. Verified by an independent value-unit rebuild (net cum -21.1463% vs -21.1463%, gate (b) identical to the basis point, zero-fee identity reproduces gross -19.5145% exactly); one verifier defect caught first (rebased after charging cost, so its 'net' equalled the lab's gross). Also fixed a copy-paste in my own pre-registration: 'five-anchor' phase table was inherited from the 5-bar family — with a 20-bar hold the full cycle is 20 anchors, and both are reported. Queue item 11 closed by its own rule, no lookback/hold/breadth variant queued; new item 12 is COMMODITY cross-sectional momentum on 12 futures, declared non-independent of H25/H13/H16/H29 (all rank price). Trial counter 29, Bonferroni **0.172%**. Nothing promoted; arena.py, live_book.py, paper books and published pages untouched.
- 2026-12-14 12:1xZ · **H30 commodity cross-sectional momentum, dollar-neutral — FAIL (3/3).** LIVE (commodity futures open at run time, 23:00-21:00Z; crypto/FX open, US equities/ETFs shut). 12 futures (CL GC HG NG PL SI HO RB ZC ZS ZW LE) ranked on trailing 60-bar return, long top 3 +1/3 / short bottom 3 -1/3, hold 20 bars, 5 bps/side, 252 ann.; complete-case panel 2016-12-12 -> 2026-12-11 (2,193 bars; 2 rows dropped for CL non-positive prices, 322 incomplete rows dropped), 458 OOS bars, 23 rebalances, invested 99.8%. Book net SR **+0.1128** / **-11.79%** / MDD -53.08%, cost 2.06%; gross +0.1356 / -9.95% (EW buy-and-hold of the 12 +1.09 / +39.94% is REFERENCE ONLY — dollar-neutral, no counterpart). Gate (a) CI **(-0.838,+1.119)** P<=0 0.423. Gate (b) cond **-29.53 bps** vs uncond **-161.19 bps**, diff **+131.66 bps** CI **(-205.50,+482.76)** P<=0 0.256, n 22/438 — the ranking pointed the right way but is unresolvable on 22 decision bars, and the ambient 20-bar momentum spread was itself -161 bps (commodities mean-reverted cross-sectionally). Gate (c) net cum negative, **1 of 20** full-cycle anchors positive (range -65.59% to +7.47%). Traded spread -5.22 bps/bar 2025, +3.67 bps/bar 2026, neither significant. Declared: front-month series not roll-adjusted (roll gaps inside r60 and forward returns). Post-hoc union-panel robustness also negative (-56.5%, SR -0.749). Verified by independent value-space rebuild (gross exact to 1.8e-15, net SR +0.1128, gate (b) to the basis point); two verifier defects caught first (dollar-neutral equity must include short-sale proceeds; intersection vs union). Queue item 12 closed by its own rule, no variant queued; new item 13 is EQUITY sector LOW-VOLATILITY cross-section (dollar-neutral), declared non-independent of H29/H15. Trial counter 30, Bonferroni **0.167%**. Nothing promoted; arena.py, live_book.py, paper books and published pages untouched.
- 2026-12-14 13:49Z · **H31 equity sector low-volatility cross-section, dollar-neutral — FAIL (4/4).** Closed bars only through 2026-12-11; 11 SPDR sectors, v60 (60-day realised vol, ddof=1) at closed bar, long 3 lowest +1/3 / short 3 highest -1/3, anchor bar 61 then every 20 bars, next-open fill, 20-bar hold, 5 bps/side, 252 ann.; panel 2018-06-19..2026-12-11 n=2,133, OOS 488 bars 2025-01-02..2026-12-11, 24 rebalances. NET SR **-0.6082**, cum **-20.28%**, MDD -40.20%, vol 16.90%; GROSS SR -0.5713, cum -19.30%; cost 1.22%. (a) SR 90% CI (-1.8078,+0.5224), P<=0 0.813 FAIL; (b) conditional bottom-vol minus top-vol 20-bar fwd spread -87.98 bps (n=23) vs unconditional -71.74 bps (n=468), diff -16.24 bps, CI (-178.19,+145.87), P<=0 0.568 FAIL (wrong sign; ambient spread negative); (c) net cum negative and 0 of 20 anchors positive (range -26.27%..-13.83%) FAIL; (d) 2,000 random-rank matched-exposure books mean SR -0.137 / median -0.147 (5-95% -1.244..+0.989), observed -0.608 at 24.4th pct, p 0.756 FAIL. Independent rebuild verify_sectorlowvol.py matches to 1.8e-14 (gates a-c; gate d fixed-seed lab sim not re-simulated). External Duck.ai GPT-6 Luna second opinion via BrowserOS recorded (advice only, not evidence). Trial counter 31, Bonferroni 5%/31=0.161%. Queue item 13 closed; item 14 (SPY opening-gap fade, external suggestion, dedupe-checked) queued. No variant of H31 queued; nothing promoted; arena.py/live_book.py/pages untouched.
- 2026-12-14 14:15Z · **H32 SPY opening-gap fade, 1-day — FAIL (5/5).** LIVE-market (US equities/ETFs open 13:30-20:00Z Monday) but on CLOSED daily bars only through 2026-12-11. SPY `data_deep/SPY.csv` (dividend-adjusted, = data_proof adjclose to 2e-4), 5,773 bars 2004-01-02..2026-12-11; gap[t]=open[t]/close[t-1]-1, gap>=+1.0% SHORT at close[t], gap<=-1.0% LONG at close[t], exit close[t+1], 5 bps/side, 252 ann.; 50 OOS gap trades (27 long, 23 short) of 533 total, 10.2% of the 488 OOS bars. NET SR **-0.8324** / **-17.04%** / MDD -24.68%; GROSS SR -0.5979 / -12.77%; SPY buy-and-hold +0.6848 / +22.70%. Mean gross -24.97 bps, mean net -34.97 bps, median net +6.75 bps, hit 0.56; cost 5.00%. (a) mean net/trade -34.97 bps CI (-94.79,+29.33) P<=0 0.752 FAIL; (b) cal-time SR CI (-1.8916,+1.1692) P<=0 0.752 FAIL; (c) observed at the 5.35th pct of 2,000 random matched books (27 long, 23 short, same costs; mean -9.40 bps, p95 +17.85 bps), p 0.9465 FAIL; (d) halves -63.73 (n=30) / +33.18 (n=20) bps sign flip FAIL; (e) vs SPY buy-and-hold SR diff -1.5171 CI (-2.8600,+0.6200) FAIL. Mechanism: both legs lose — long leg -4.81 bps (n=27), short leg -48.63 bps (n=23, 89.6% of the gross loss); 8 trades losing >100 bps sum to -2,978.6 bps vs +1,230.1 bps from the other 42; worst 2025-04-08 short after +3.47% gap -1,050.2 bps gross (April 2025 gap continuation). In-sample 2004-2024: 483 trades, mean gross +11.76 bps, net +1.76 bps, cum net -4.29% — never cleared cost. Next-open-fill variant also negative (-15.49 bps). Verified by independent rebuild verify_gapfade.py (every figure to 1e-12) and an independent bootstrap (gate a -95.97/+29.21; gate c 5.03rd pct); two defects caught before recording (BH benchmark shifted one day with a trailing placeholder 0.0 — corrected SR 0.6920 -> 0.684775; gross SR annualised over trade-days). Queue item 14 closed by its own advance stop rule, NO variant queued; new item 15 = GLD/SLV price-ratio pairs mean reversion (dollar-neutral relative value, the lab's first actual pairs test). Trial counter 32, Bonferroni 5%/32 = **0.156%**. Nothing promoted; arena.py, live_book.py, paper books and published pages untouched.
- 2026-12-14 15:04Z · **H33 GLD/SLV price-ratio pairs mean reversion, dollar-neutral — FAIL (4/4).** LIVE-market (US equities/ETFs open Monday) but closed daily bars only through 2026-12-11; GLD/SLV complete-case 5,189 bars 2006-04-28..2026-12-11, OOS 488; 136 non-overlapping trades total, 15 OOS (9 long ratio, 6 short ratio); 5 bps/side on drifted weight change, 252 ann. NET OOS SR **−0.1971** / cum **−5.128%** / MDD −19.63%, GROSS SR −0.1230 / −3.645%, cost 1.5536%; IS net SR −0.241 / cum −24.892%. (a) CI **(−1.6255,+1.0311)** P≤0 0.590 FAIL; (b) fee-free signed 10-bar reversion spread conditional **−344.72 bps** vs unconditional **−96.36 bps**, diff **−248.37 bps** CI (−582.34,+49.69), P≤0 0.911, n95/477 FAIL; (c) net cum negative, blocks −2.36/+0.27/+1.48/−6.40/+3.13/+0.01/−1.09% FAIL; (d) observed mean net/trade **−38.75 bps** at 37.4th pct of 2,000 matched books (mean −13.34, p95 +123.39), p 0.626 FAIL. Independent share-accounting rebuild matches to 1.33e-15 and all 136 trades to 6.82e-12; one self-audit defect (short-direction drift reused from long) fixed before recording. Dollar-neutral, cannot promote; no variant queued. Trial counter 33, Bonferroni 5%/33=**0.1515%**. Queue item15 closed; item16 queues credit-appetite IWM/SPY rotation. Nothing promoted; arena/live/pages untouched.
- 2026-12-14 16:21Z · **H34 credit-appetite rotation IWM vs SPY on HYG−IEF relative momentum (dollar-neutral) — FAIL (4/4).** LIVE-market (US equities/ETFs open Monday 13:30–20:00Z) on CLOSED daily bars through 2026-12-11; HYG/IEF/IWM/SPY complete-case 4,951 bars 2007-04-11..2026-12-11, OOS 487 bars 2025-01-02..2026-12-10; 246 anchors (i=21 every 20 bars), 23 OOS rebalances (15 long IWM, 8 short), 5 bps/side on drifted weight change, 252 ann. NET OOS SR **0.0726** / cum **+0.4824%** / MDD −6.86% / vol 5.53%; GROSS SR 0.1599 / +1.4214%; cost 0.9296% (avg 4.04 bps per rebalance); in-sample SR −0.1468 / −16.56%. Gate (a) CI (−1.0814,+1.2374) P(SR≤0) 0.473; (b) conditional +13.83 bps (n=23, win 56.5%) vs unconditional −8.95 bps (n=468, win 46.8%), diff +22.77 bps CI (−81.62,+123.84) P≤0 0.371; (c) net cum positive but only 7/20 full-cycle anchors (21..40) positive; (d) observed SR 0.0726 vs 2,000 random-direction books mean −0.0834 / median −0.0868 / p95 0.9371 — 59.7th pct, p 0.404. Per 20-bar hold: gross +6.91 bps, net +2.87 bps, median +21.80, hit 52.2%, worst −277.9, best +313.1. Legs: IWM +3.26 bps/bar (cum +15.93%), short SPY −2.91 bps/bar (−13.82%). Unconditional directional expectation of the credit sign is negative in-sample (−6.05 bps) and out (−8.95 bps). Declared: dollar-neutral → no buy-and-hold counterpart → cannot be promoted regardless; NOT INDEPENDENT of H29/H31 in relative-equity form. Verified by independent share/cash rebuild (SR 0.0727, cum +0.4826%, gross identical, phases identical, own-RNG gate (b) CI (−78.77,+125.27), placebo p 0.401). Queue NEXT item 16 closed by its own advance rule, NO variant queued; new item 17 (dual-momentum asset-class rotation, long-only with a real buy-and-hold counterpart). Trial counter 34, Bonferroni **0.147%**. Nothing promoted; arena.py, live_book.py, paper books and published pages untouched.
- 2026-12-14 18:16Z · **H35 dual-momentum asset-class rotation: top-1 of SPY/EFA/TLT/DBC by 252-bar return, SHY when negative (long-only) — FAIL (4/4).** LIVE-market (US equities/ETFs open Monday, 13:30–20:00Z) on CLOSED daily bars only through 2026-12-11; SPY/EFA/TLT/DBC/SHY complete-case 5,246 bars 2006-02-06..2026-12-11, OOS 487 bars 2025-01-02..2026-12-10; 237 anchors (i=253 then every 21 bars), 22 OOS (SPY 7, EFA 8, DBC 7, TLT 0, SHY 0), cost 1.0000% (10 switches × 10 bps). NET OOS SR **0.0778** / cum **−0.7627%** / MDD −19.77% / vol 19.62% (gross SR 0.1043 / +0.2375%); in-sample SR 0.3216 / +109.77%. Gate (a) CI (−0.9988, +1.2232) P≤0 0.461 FAIL. Gate (b) vs EQUAL-WEIGHT buy-and-hold of the same four risk assets (SR 1.2004 / +24.54%; SPY BH 0.6625 / +21.59%): SR diff **−1.1226**, CI (−2.1809, −0.3017), P≤0 0.985 — significantly WORSE, FAIL. Gate (c) chosen-asset fwd 21-bar +12.43 bps vs EW basket +108.99 bps, diff −96.56 bps, CI (−202.27, +2.25) P≤0 0.946, n 22, win 0.455 FAIL. Gate (d) observed SR 0.0778 at the 12.4th pct of 1,000 random-pick books (mean 0.7521, p95 1.7172), p 0.876 FAIL. Per-hold net mean +7.78 bps, median +180.19 bps, hit 0.727, worst −1342.3 bps (2026-05-21 DBC), best +822.6 bps (2025-04-21 EFA). One defect caught before recording by the independent rebuild: the first lab run let the last chosen asset (DBC) keep drifting through the 15 un-anchored tail bars after the final 21-bar hold ended → net SR −0.0014 / cum −3.7982%; corrected to flat in the un-anchored tail (calendar-time series incl. flat days), no gate changes verdict. Closed by its own rule; no lookback/hold/universe/cash-leg variant queued. Trial counter 35, Bonferroni 0.143%. Queue NEXT item 17 closed; item 18 queues SPY one-day-drop reversal. Nothing promoted; arena.py, live_book.py and the published pages untouched.
- 2026-12-14 20:1xZ · **H36 SPY one-day-drop reversal, 5-bar hold, long-only — FAIL (4/4).** HISTORICAL-market (US equities/ETFs CLOSED at run time: Monday session ended 20:00Z; FX/futures/crypto open) on CLOSED daily bars through 2026-12-11; SPY `data_deep/SPY.csv` (dividend-adjusted) 5,773 bars 2004-01-02..2026-12-11, OOS 488 bars. Rule as queued: r[t]=close[t]/close[t-1]-1; r<=-1.5% and flat -> buy SPY 1.0 at open t+1, exit open t+6; non-overlapping; 5 bps/side; 252 ann. 368 triggers total / 33 OOS (31 fillable; 2 in the unfillable tail); entries 217 total / 18 OOS (199 IS) under the t+6 spacing (queue rough estimate 235/~21 corrected). NET OOS SR **0.2133** / cum **+3.6262%** / MDD -15.24% / vol 0.753% (gross SR 0.2908 / +5.5069%); OOS 18 trades, 90 held days (18.4%), cost 0.1800%; mean gross +37.92 bps, net +27.90 bps, median net +94.15, hit 0.611, worst -1,112.0 (2025-03-28), best +764.5 (2025-04-08); in-sample 199 trades mean gross +35.55 / net +25.53 bps, cum net +44.75%. (a) CI **(-0.7336,+1.3375)** P<=0 0.340 FAIL; (b) vs SPY buy-and-hold open-to-open SR 0.6625 / +21.59% (close-to-close 0.6848 / +22.70%): SR diff **-0.4490** CI (-1.2875,+0.3644) P<=0 0.822 FAIL; (c) cond +37.92 vs uncond +24.41 bps, diff +13.50 bps CI (-80.19,+99.66) P<=0 0.372, n 18/482 FAIL; (d) observed mean net +27.90 bps at the 60.9th pct of 1,000 random-day books (mean +13.41, p95 +90.08), p 0.391 FAIL. Diagnostic: 13 OOS triggers inside open holds averaged +221.2 bps forward vs +37.9 for the 18 taken. Independent rebuild matches every figure; no variant queued. Trial counter 36, Bonferroni 5%/36=**0.139%**. Queue item 18 closed; item 19 queues copper-gold ratio regime filter. Nothing promoted; arena/live/pages untouched.
- 2026-12-14 22:14Z · **H37 copper–gold ratio regime filter: hold SPY while ln(HG/GC) is above its 200-bar SMA, else SHY (long-only) — FAIL (4/4).** HISTORICAL-market (US equities/ETFs closed at 20:00Z, reopen 13:30Z Tue; commodity futures ~21:00Z–23:00Z; only crypto and FX open) on CLOSED daily bars through 2026-12-11; triple-aligned HG_F/GC_F/SPY/SHY panel 2,513 bars 2016-12-12..2026-12-11, SMA valid from 2017-09-27 (2,314 bars), OOS 488 bars (487 return bars), 99 switches total / 7 OOS (10 bps each), cost 0.70%, held SPY 188 / SHY 299 bars; NET SR 0.2397, cum +3.3565%, MDD −9.75%, vol 8.72% (GROSS SR 0.2814 / +4.0831%); gate (a) CI (−0.6563,+1.3179) P≤0 0.327; gate (b) vs SPY BH open-to-open SR 0.6625 / +21.59%: diff −0.4228 CI (−1.4302,+0.5883) P≤0 0.767; gate (c) ON-state fwd20 SPY +2.79 bps (n=170) vs uncond +100.98 (n=468), diff −98.20 bps CI (−254.67,+52.05) P≤0 0.858, OFF-state +157.00; gate (d) observed SR at 22.0th pct of 500 matched-switch books (mean 0.6287, p95 1.5480), p 0.780. In-sample SR 0.6695 / +48.77% vs SPY BH 0.8366 / +165.66%; in-sample ON fwd20 +118.35 vs OFF +119.02 bps. Independent rebuild verify_cugold.py matched; closed by its stop rule, no variant queued; queue item 20 added (Halloween / sell-in-May SPY–SHY seasonal switch). Nothing promoted.
- 2026-12-15 00:13Z · **H38 Halloween / sell-in-May SPY–SHY seasonal switch — FAIL (4/4).** HISTORICAL-market (US ETFs closed at 00:12Z Tuesday, reopen 13:30Z; crypto/FX/futures open) on CLOSED daily bars through 2026-12-11; SPY+SHY distribution-adjusted, panel 5,773 bars 2004-01-02..2026-12-11, winter SPY-state 48.99%, 46 state changes (first 2004-05-03, last 2026-11-02) after a 5 bps entry at 2004-01-02; OOS 488 dated bars (SPY-state 233, SHY-state 255), 487 return bars, held SPY 232 / SHY 255, 4 OOS switches (2025-05-01 SHY, 2025-11-03 SPY, 2026-05-01 SHY, 2026-11-02 SPY) at 10 bps each, cost 0.4000%; NET SR −0.0764, cum −4.6295%, MDD −19.77%, vol 15.82% (GROSS SR −0.0633 / −4.2445%); gate (a) CI (−0.9455,+0.9029) P≤0 0.550; gate (b) vs SPY buy-and-hold open-to-open SR 0.6625 / +21.59%: diff −0.7389 CI (−1.3454,−0.2904) P≤0 0.998 — significantly WORSE than holding; gate (c) SPY fee-free forward on SPY-state −1.93 bps (n=232) vs SHY-state +10.59 bps (n=255), diff −12.52 bps CI (−25.81,+0.73) P≤0 0.940 (premise inverted OOS); gate (d) observed SR at the 5.8th pct of 500 random 4-switch books (mean 0.7359, p95 1.7461), p 0.942. In-sample SR 0.6328 / +354.88% vs SPY 0.6338 / +683.26%; IS SPY fwd 5.88 vs 3.26 bps; 2025 −2.91% (SPY +17.71%), 2026 −1.77% (SPY +3.30%). Independent rebuild verify_halloween.py matched; closed by its stop rule, no variant queued; item 21 added (crypto→equity lead-lag: SPY on BTC prior-bar sign). Nothing promoted.

## 2026-12-14 14:03Z — daily: no family (QUEUE 1–12 still FROZEN); fixed the forming-candle defect in arena.py
STEP 1 paper book: live.json 14:03:18Z opened 8, open 8, **closed 0**, realised $0.00 — closed count
unchanged from this file's 0 (no exit rule has fired on a closed bar). STEP 2: no TODO row exists
(1–12 FROZEN 2026-12-11), so no family was added or marked IN PROGRESS.
The day's verified improvement is a hard-rule breach found in the arena itself: `arena.load()` did not
drop the current day's row, so every build run while a market was open scored the **forming candle**.
The 13:13:23Z arena.json ended CRYPTO / FOREX / COMMODITY on **2026-12-14** (bars 1825/1298/1256);
the page published 2026-12-13 14:08Z (`0c25164c…`) also embedded CRYPTO end 2026-12-13 and FOREX end
2026-12-13. `simple.py` and `live_book.py` already filtered; arena did not.
FIX: `arena.load()` keeps only bars with `date < today UTC` (bar dated D closed at 00:00Z on D+1, the
simple.py convention); 13 rows dropped per build (4 crypto, 4 FX, 5 commodity). `verify_numbers.py`
+1 check → **80/80 PASS**: "arena: every class ends on a CLOSED bar (end < today UTC)".
Rebuild 14:03:04Z: CRYPTO end 2026-12-13 (1824), FOREX 2026-12-11 (1297), COMMODITY 2026-12-11 (1255),
EQUITY/ETF 2026-12-11 (1252). 1,470 of 2,450 configs re-scored (all 3 affected classes), max |ΔSharpe|
0.0447 (CO-Boll-2422), mean −0.00034, roster median Sharpe 0.3304 → **0.3284**, best 1.4149 unchanged.
Gates after the fix (gates.json, per-class ann.): roster IS median **0.3396**, OOS median **0.3234**,
rank IC **0.1025**, OOS-positive 70.9%. Best candidates: **Trend** folds **5/6** ✓, PBO **0.5114** ✗,
DSR p 0.5337 margin **+0.0385** ✓, SR@20bps **1.3922** (OOS20 0.4355) ✓ → **HOLD (gate 2 fails)**;
MomentumRotation folds **4/6** ✗, PBO 0.4429 ✓, DSR margin +0.0098 ✓, SR20 1.3506 ✓ → HOLD (gate 1);
MeanReversion folds 6/6 ✓, PBO 0.3718 ✓, DSR margin −0.2292 ✗, SR20 1.0661 ✓ → HOLD (gate 3).
**0 of 8 families clear all four gates.** Trend's earlier boundary pass (PBO 0.4914) is gone: 0.5114.
Audit PASS 80/80, JS LINT PASS, refresh.sh rc 0. `build_page.py` remains retired; `build_index.py` is
the builder (refresh.sh order: arena, live_book, ledger, forensics, build_index, simple, mk_simple_page,
verify_numbers, validate, cv_validate). Next: publish this corrected build (bundle → teammate push),
then the point-in-time universe — the only thing that can unfreeze QUEUE 1–12.

## 2026-12-14 15:00Z — point-in-time universe feasibility probe (what the freeze is waiting for)
Not a daily routine step: continuation after the daily published. Read-only probe, no arena
artifact / paper book / page touched. `pit_probe.py` → `research/pit_coverage.json`,
write-up `research/pit-feasibility.md`, membership table cached in `data_pit/`.
- Membership history IS obtainable free: GitHub fja05680/sp500, 2,720 daily S&P 500
  snapshots 1996-01-02 → 2026-08-18 (raw.githubusercontent reachable).
- Prices for delisted members are NOT: Yahoo (the arena's only reachable price source)
  returns bars for 765 of 1,209 tickers ever in the index (63.3%). Coverage of the members
  on a given date falls from **99.0% (2026-08-18, 498/503)** to **96.0% (2024-12-23)**,
  85.5% (2019-12-23), 74.3% (2015-12-31), 65.6% (2010-12-31), **46.4% (2000-01-03,
  228/491)** — the missing names are the acquired/delisted ones. Ticker reuse (AS, NE, TE)
  makes those upper bounds.
- Stooq CSV blocked from VM (796-byte bot-check HTML on every path); no free
  delisted-inclusive dataset found via GitHub search; no API keys in the VM environment.
- Verdict: a Yahoo-only "point-in-time" panel would still be survivorship-biased. **Freeze
  stands: QUEUE 1–12 FROZEN, nothing added to arena.py.** Unblock needs a delisted-inclusive
  price feed (CRSP / Norgate / Sharadar / Tiingo / EODHD — paid keys) or a donated archive.

## 2026-12-15 02:05Z — cost-margin reading: break-even cost per side (continuation work, not a queue row)
Context: the fleet plan amendment (COMS notes/2026-12-15/mausbot-gx10-plan-amendment-0140z) adopted
"measured cost for decisions, 5 bps only for cross-class comparability". Gate 4 only asks whether a
config still has SR>0 at a flat 20 bps. This reading answers the sharper question: at what per-side
cost does each config's edge reach zero? Read-only; `cost_margin.py` -> `research/cost_margin.json`,
from series_all.npz (the 01:13Z build, 2,450 configs). Nothing in arena.json, the pages, gates.json or
the paper book changed; no new family (QUEUE 1-12 still FROZEN); no promotion.
METHOD: net daily r(c) = gross - c*turnover; Sharpe is zero exactly when mean(r(c))=0, so
c* = mean(gross)/mean(turnover), reported in bps per side. Self-check: at c* the largest |mean net
return| across configs is 6.2e-19.
ROSTER (2,450): SR>0 at 5 bps 1,917 | at 20 bps 1,362 | at 40 bps 959. Break-even finite for 2,161
(88.2%), median 32.3 bps/side; <20 bps 799, 20-50 503, 50-100 343, >=100 516.
BEST-BY-IS CONFIG OF EACH FAMILY (gates.json cv, 01:13Z build) - SR at 5 / 20 / 40 bps, break-even:
  BollBreak        EQ-Boll-0446  EQUITY  1.13 / 1.12 / 1.11  BE 1,496.3 bps  (OOS BE  908.4)  gates F F F T
  BollRev          EQ-Boll-0464  EQUITY  0.91 / 0.78 / 0.61  BE   113.9 bps  (OOS BE   80.7)  gates T T F T
  Breakout         CR-Brea-1055  CRYPTO  1.02 / 0.98 / 0.92  BE   360.0 bps  (OOS BE    n/a)  gates F F F T
  MACD             CR-MACD-1375  CRYPTO  0.67 / 0.54 / 0.37  BE    85.0 bps  (OOS BE    n/a)  gates F T F T
  MeanReversion    EQ-Mean-0313  EQUITY  1.18 / 1.10 / 0.99  BE   220.2 bps  (OOS BE  156.6)  gates T T F T
  MomentumRotation EQ-Mome-0379  EQUITY  1.39 / 1.35 / 1.30  BE   602.7 bps  (OOS BE  122.4)  gates F T F T
  Trend            EQ-Tren-0004  EQUITY  1.41 / 1.38 / 1.35  BE   952.8 bps  (OOS BE  218.5)  gates T F T T
  VolTarget        EQ-VolT-0481  EQUITY  1.16 / 1.11 / 1.04  BE   343.4 bps  (OOS BE   82.2)  gates F T F T
  ("n/a" OOS BE: OOS mean gross <= 0, so no positive cost has a positive OOS mean.)
READING: gate 4 is not the binding gate for ANY of the 8 families - all eight best-by-IS configs pass
20 bps and their break-even is 85-1,496 bps/side. The gates that fail are statistical: Trend fails
gate 2 (PBO 0.5057); BollRev and MeanReversion fail gate 3 (DSR margin -0.4911 / -0.2225);
MomentumRotation fails gate 1 (folds 4/6) and gate 3 (-0.0130); BollBreak, Breakout, MACD, VolTarget
fail gate 1. 0 of 8 families clear all four gates (unchanged).
FAMILY MEDIAN break-even among configs positive in >=5/6 folds AND OOS>0:
  MeanReversion n=371 median 55.5 bps (p25 34.6, p75 85.5; 31 below 20 bps); Trend n=15 354.4;
  VolTarget n=4 212.7; MomentumRotation n=3 374.5; BollBreak n=5 95.9; Breakout n=14 67.7;
  BollRev n=16 43.3; MACD n=15 31.0 (3 below 20).
TOP OOS-SCREENED CANDIDATES with entries>=20 (fold_pos>=5, OOS>0; OOS-selected screen = NOT validated):
  CO-Mean-2189 IS 0.90 OOS 1.46 folds 5 ent 39 BE 161.8 (OOS BE 253.6) SR20 0.98
  ET-Mean-0761 IS 0.39 OOS 1.41 folds 5 ent 34 BE 50.1 (93.7) SR20 0.56
  ET-Boll-0945 IS 0.49 OOS 1.27 folds 5 ent 21 BE 44.0 (73.6) SR20 0.53
  EQ-Mean-0364 IS 0.77 OOS 1.20 folds 5 ent 23 BE 75.6 (92.7) SR20 0.74
  CO-Mean-2191 IS 1.09 OOS 1.19 folds 5 ent 28 BE 146.6 (192.1) SR20 1.00
  (12 listed in research/cost_margin.json)
Gates unchanged; no promotion; paper book 8 open / 0 closed (live.json closed 0 = this file's 0).
Next: QUEUE 1-12 still FROZEN pending a point-in-time universe (research/pit-feasibility.md).

- 2026-12-15 22:1xZ · **H21 BTC→SPY lead-lag (crypto→equity cross-asset, long-only) — FAIL (4/4).** HISTORICAL-market (US ETFs closed at 20:00Z Tuesday, reopen 13:30Z Wednesday; crypto/FX/futures open) on CLOSED daily bars through 2026-12-11; SPY distribution-adjusted + BTC Yahoo daily close, panel 1,250 dates 2021-12-20..2026-12-11 (BTC cache starts 2021-12-17), IS 762 / OOS 487 return bars, OOS signals 238 UP / 249 DOWN, 259 OOS switches, held SPY 238 bars / flat 249; NET SR −1.000, cum −21.44%, MDD −27.77%, vol 11.78%, cost 12.95% (GROSS SR −0.433 / −10.56%); gate (a) CI (−2.210,+0.498) P≤0 0.857; gate (b) vs SPY buy-and-hold open-to-open SR 0.663 / +21.59%: diff −1.663 CI (−2.554,−0.718) P≤0 0.997 — significantly WORSE; gate (c) SPY oo on BTC-UP −4.12 bps (n=238) vs BTC-DOWN +12.99 bps (n=249), diff −17.12 bps CI (−37.55,+1.05) P≤0 0.940 (premise inverted OOS); gate (d) [corrected 2026-12-16 04:3xZ: placebo bug] observed SR at 5.2nd pct of 500 placebo books (mean −0.0845, p95 0.7579), p 0.948. IS SR −0.133 / −7.02% vs SPY BH 0.663 / +21.59%. Independent rebuild verify_btclead.py matched; closed by its stop rule, no variant queued; item 22 added (SPY open-to-close vs close-to-open single-bar reversal). Nothing promoted.

- 2026-12-16 00:19Z · **H22 SPY open-to-close reversal after negative OC day (long-only) — FAIL (4/4).** HISTORICAL-market (US ETFs closed at 20:00Z Tuesday, reopen 13:30Z Wednesday; crypto/FX/futures open) on CLOSED daily bars through 2026-12-11; SPY distribution-adjusted OHLC, panel 5,773 bars 2004-01-02..2026-12-11, IS 5,284 / OOS 488 return bars, OOS signals 234 YES / 254 NO, 239 OOS switches, held long 234 bars / flat 254; NET SR −0.466, cum −11.56%, MDD −22.17%, vol 12.10%, cost 11.95% (GROSS SR +0.044 / −0.34%); gate (a) CI (−2.153,+0.622) P≤0 0.752; gate (b) vs SPY open-to-close buy-and-hold SR +0.117 / +1.25%: diff −0.582 CI (−1.848,+0.176) P≤0 0.893; gate (c) SPY oc on SIGNAL +0.44 bps (n=234) vs NO-SIGNAL +0.92 bps (n=254), diff −0.47 bps CI (−14.54,+14.64) P≤0 0.550; gate (d) [corrected 2026-12-16 04:3xZ: placebo bug] observed SR at 53.0th pct of 500 placebo books (mean −0.5700, p95 +0.3510), p 0.471. IS SR −0.134 / −33.88% vs SPY OC BH +0.117 / +1.25%. Independent rebuild verify_spy_oc_reversal.py matched; closed by its stop rule, no variant queued; item 23 added (SPY overnight: hold close-to-next-open when prior close-to-close return was negative). Nothing promoted.

- 2026-12-16 02:09Z · **H23 SPY overnight reversal after negative close-to-close (long-only) — FAIL (4/4).** HISTORICAL-market (US ETFs closed at 20:00Z Tuesday, reopen 13:30Z Wednesday; crypto/FX/futures open) on CLOSED daily bars through 2026-12-11; SPY distribution-adjusted OHLC, panel 5,773 bars 2004-01-02..2026-12-11, IS 5,283 / OOS 488 return bars, OOS signals 226 YES / 262 NO, 242 OOS switches, held long 226 bars / flat 262; NET SR +0.292, cum +4.26%, MDD −9.89%, vol 8.62%, cost 12.10% (GROSS SR +1.023 / +17.67%); gate (a) CI (−0.733,+1.291) P≤0 0.316; gate (b) vs SPY overnight buy-and-hold SR +0.945 / +21.19%: diff −0.653 CI (−1.546,+0.036) P≤0 0.939 — significantly WORSE; gate (c) SPY overnight on SIGNAL +7.51 bps (n=226) vs NO-SIGNAL +1.31 bps (n=262), diff +6.20 bps CI (−3.55,+15.89) P≤0 0.155; gate (d) [corrected 2026-12-16 04:3xZ: placebo bug] observed SR at 83.4th pct of 500 placebo books (mean −0.1983, p95 +0.6015), p 0.168. IS SR +0.071 / +5.24% vs SPY overnight BH +0.945 / +21.19%. Independent rebuild verify_spy_overnight.py matched; closed by its stop rule, no variant queued; item 24 added (SPY open-to-close after positive close-to-close). Nothing promoted.

- 2026-12-16 04:32Z · **H24 SPY open-to-close continuation after positive close-to-close (long-only) — FAIL (4/4).** HISTORICAL-market (US ETFs closed at 20:00Z Tuesday, reopen 13:30Z Wednesday; crypto/FX/futures open) on CLOSED daily bars through 2026-12-11; SPY distribution-adjusted OHLC, panel 5,773 bars 2004-01-02..2026-12-11, IS 5,283 / OOS 488 return bars, OOS signals 262 YES / 226 NO, 242 OOS switches, held long 262 bars / flat 226; NET SR −1.075, cum −16.31%, MDD −16.53%, vol 8.23%, cost 12.10% (GROSS SR −0.317 / −5.54%); gate (a) CI (−2.197,+0.043) P≤0 0.945; gate (b) vs SPY open-to-close buy-and-hold SR +0.117 / +1.25%: diff −1.192 CI (−2.160,−0.104) P≤0 0.963 — significantly WORSE; gate (c) SPY oc on SIGNAL −1.92 bps (n=262) vs NO-SIGNAL +3.72 bps (n=226), diff −5.64 bps CI (−18.81,+6.95) P≤0 0.758; gate (d) observed SR −1.075 at 17.8th pct of 500 placebo books (mean −0.531, p95 +0.302), p 0.822. IS SR −0.594 / −72.24% vs SPY OC BH +0.117 / +1.25%. **Corrective note**: H24's first run exposed a placebo indexing bug in gate (d) of H21–H24 (sampled panel indices vs position j; placebo was always-in or always-flat). Fixed to sample in-market-day count on random OOS bars; all four lab scripts and verifiers re-run — gates (a)–(c) and verdicts unchanged, gate (d) p95 corrected: H21 0.758 (pct 5.2), H22 0.351 (pct 53.0), H23 0.602 (pct 83.4), H24 0.302 (pct 17.8); H21–H23 rows corrected in livelab.md. Independent rebuild verify_spy_oc_pos.py matched; closed by its stop rule, no variant queued; item 25 added (SPY open-to-close after negative close-to-close). Nothing promoted.

- 2026-12-16 06:12Z · **H25 SPY open-to-close reversal after negative close-to-close (state 2) (long-only) — FAIL (4/4).** HISTORICAL-market (US ETFs closed at 20:00Z Tuesday, reopen 13:30Z Wednesday; crypto/FX/futures open) on CLOSED daily bars through 2026-12-11; SPY distribution-adjusted OHLC, panel 5,773 bars 2004-01-02..2026-12-11, IS 5,283 / OOS 488 return bars, OOS signals 226 YES / 262 NO, 242 OOS switches, held long 226 bars / flat 262; NET SR −0.153, cum −5.03%, MDD −18.90%, vol 12.46%, cost 12.10% (GROSS SR +0.348 / +7.19%); gate (a) CI (−1.520,+0.732) P≤0 0.607; gate (b) vs SPY open-to-close buy-and-hold SR +0.117 / +1.25%: diff −0.270 CI (−1.225,+0.343) P≤0 0.770; gate (c) SPY oc on SIGNAL +3.72 bps (n=226) vs NO-SIGNAL −1.92 bps (n=262), diff +5.64 bps CI (−7.03,+18.84) P≤0 0.238; gate (d) observed SR −0.153 at 72.8th pct of 500 placebo books (mean −0.597, p95 +0.279), p 0.274. IS SR −0.376 / −62.52% vs SPY OC BH +0.117 / +1.25%. Independent rebuild verify_spy_oc_neg.py matched; closed by its stop rule, no variant queued; item 26 added (SPY overnight after positive close-to-close). Nothing promoted.

- 2026-12-16 08:26Z · **H26 SPY overnight continuation after positive close-to-close (long-only) — FAIL (4/4).** HISTORICAL-market (US ETFs closed at 20:00Z Tuesday, reopen 13:30Z Wednesday; crypto/FX/futures open) on CLOSED daily bars through 2026-12-11; SPY distribution-adjusted OHLC, panel 5,773 bars 2004-01-02..2026-12-11, IS 5,283 / OOS 488 return bars, OOS signals 262 YES / 226 NO, 242 OOS switches, held long 262 bars / flat 226; NET SR −0.625, cum −8.75%, MDD −12.19%, vol 7.16%, cost 12.10% (GROSS SR +0.248 / +2.99%); gate (a) CI (−1.689,+0.543) P≤0 0.809; gate (b) vs SPY overnight buy-and-hold SR +0.945 / +21.19%: diff −1.569 CI (−2.521,−0.779) P≤0 1.000 — significantly WORSE; gate (c) SPY overnight on SIGNAL +1.31 bps (n=262) vs NO-SIGNAL +7.51 bps (n=226), diff −6.20 bps CI (−15.79,+3.15) P≤0 0.862 (premise inverted OOS); gate (d) observed SR −0.625 at 14.0th pct of 500 placebo books (mean −0.117, p95 +0.736), p 0.860. IS SR −0.671 / −67.54% vs SPY overnight BH +0.945 / +21.19%. Independent rebuild verify_spy_on_pos.py matched; closed by its stop rule, no variant queued; item 27 added (Overnight/intraday return split across 32 US equities/ETFs: hold EW 1/32 overnight vs intraday, 10 bps/day cost, 252 annualisation). Nothing promoted.

- 2026-12-16 14:17Z · **H27 Overnight/intraday return split 32 assets (long-only) — FAIL (4/4).** HISTORICAL-market (US ETFs closed at 20:00Z Wednesday, reopen 13:30Z Thursday; crypto/FX/futures open) on CLOSED daily bars through 2026-12-11; 32 symbols (6 equities + 26 ETFs) from data_proof/ adjusted OHLC, common panel 1,252 bars 2021-12-16..2026-12-11, IS 763 / OOS 488 return bars; ON book (overnight, 10 bps/day): NET SR −1.683, cum −23.49%, MDD −25.43%, vol 8.02% (GROSS SR +1.458 / +24.64%); ID book (intraday, 10 bps/day): NET SR −2.265, cum −36.30%, MDD −36.30%, vol 10.06% (GROSS SR +0.241 / +3.79%); EW 32 buy-and-hold: NET SR +1.143, cum +29.09%; gate (a) ON SR −1.683 CI (−2.707,−0.662) P≤0 0.998; gate (b) ON-ID fee-free diff +3.68 bps CI (−2.22,+9.63) P≤0 0.147; gate (c) ON cum −23.49% phases [−,+,−,−,−,−,−] flips sign; gate (d) ON vs BH SR diff −2.826 CI (−3.918,−1.885) P≤0 1.000 — significantly WORSE. Independent rebuild (plain csv) matched; closed by its stop rule, no variant queued; item 28 added (Crypto weekend effect: hold EW BTC/ETH/SOL/ADA Fri close to Sun close, flat Mon–Fri, 10 bps/week, 365 ann). Nothing promoted.

- 2026-12-16 16:15Z · **H28 Crypto weekend effect (long-only) — FAIL (5/5).** LIVE-market (crypto/FX open; US ETFs closed) on crypto daily bars through 2026-12-11 (in-progress 2026-12-14 dropped); 4 coins BTC/ETH/SOL/ADA EW 1/4, data/ adjclose, complete ISO weeks requiring Mon–Fri/Sat/Sun all present, panel 260 weeks 2021-12-24..2026-12-11, IS 158 / OOS 102 weeks 2025-01-03..2026-12-11; tradeable leg: enter Sat open, exit Mon open, 10 bps/week cost; weekend book OOS: NET SR +0.102, cum −6.50%, MDD −41.70% (GROSS SR +0.329 / −1.61%); EW 4-coin BH NET SR −0.242 / −10.27%; matched exposure (const 2/7) NET SR −0.242 / −1.77%; gate (a) SR +0.102 CI (−2.98,+3.52) P≤0 0.463; gate (b) fee-free weekend−weekday +75.0 bps/week CI (−78.6,+233.6) P≤0 0.206; gate (c) cum −6.50% phases [−,+,+,−,+,+,+] flips sign; gate (d) vs BH SR diff +0.344 CI (−2.68,+2.95) P≤0 0.430; gate (e) vs matched SR diff +0.344 CI (−2.70,+3.02) P≤0 0.428. IS weekend SR +0.935 / +20.7% vs OOS +0.102 / −6.50% — regime break. Independent rebuild (plain csv) matched; closed by its stop rule, no variant queued; item 29 added (Crypto volatility-spread pair: long lower 20d vol / short higher, BTC/ETH, weekly, 5 bps/side, 365 ann). Nothing promoted.


## 2026-12-22 14:15Z — daily: no family (QUEUE 1–12 still FROZEN); paper-book header was stale and is now synced + audited
STEP 0/1 paper book: live.json 2026-12-22 14:15:25Z reports **opened 10, open 8, closed 2, realised $53.51**.
  The closed count HAS MOVED (previous review: 0 closed, 8 open). The first two exits fired on closed bars at
  2026-12-21 01:15:02Z: L05 QQQ (+$28.96, +5.898%, exit 677.90, "SMA50 678.13 < SMA200 686.35") and
  L19 CL=F (+$24.55, +5.015%, exit 80.83, "SMA50 89.26 < SMA200 89.69"). Two entries since: L20 NG=F at
  3.515 on 2026-12-21 01:15:02Z, L08 TLT at 79.98 on 2026-12-22 05:13:42Z. Latest scan: 20 symbols, held 8,
  signals_long 8, new_entries 0, exits 0, no_signal 12, errors 0, last closed bar 2026-12-21.
  DEFECT FOUND: this file's header still read "- closed trades at last review: **0** (opened 8, open 8)" while
  live.json had 10 opened / 8 open / 2 closed / $53.51 realised — the header is hand-written and went stale
  when the first exit fired (the published page from 2026-12-15 also still says 0 closed).
  FIX (the day's one verified improvement): new `sync_queue_book.py` rewrites that header line from live.json
  (idempotent, --check mode), called from refresh.sh right after ledger.py; `verify_numbers.py` gained check
  "research/QUEUE.md: closed-trades line = live.json counts" (audit 79 -> 80 checks). Demonstrated the check
  fails on the stale line (FAIL 79/80) and passes after sync (PASS 80/80). QUEUE.md header now:
  **2** (opened 10, open 8, closed 2, realized $53.51).
STEP 2: no TODO row exists (all twelve rows FROZEN by the 2026-12-11 decision). No family was added, none marked
  IN PROGRESS.
STEP 3: `bash refresh.sh` at 2026-12-22T14:15:05Z exited 0; NUMBER AUDIT: PASS 80/80; JS LINT: PASS;
  build_page.py is retired (fails with FileNotFoundError: 'results.json'); build_index.py is the builder.
STEP 4/4b gate readings from the 14:15Z rebuild (research/gates.json, 2,450 configs, 5 bps/side, OOS after 2024-12-31;
  panel IS median 0.22, OOS median 0.32, rank IC 0.069, 71% positive OOS):
  family            folds  PBO    DSR p  margin   SR@20  OOS@20  gates
  Trend             5/6    0.483   0.562  +0.071   1.384  0.460   1 1 1 1 -> HOLD (gate 2 boundary: PBO 0.5048 at S=10)
  MomentumRotation  4/6    0.437   0.553  +0.059   1.359  0.386   gate 1 fails (folds 4/6) -> HOLD
  BollRev           6/6    0.429   0.172  -0.341   0.868  0.475   gate 3 fails (DSR margin -0.341) -> HOLD
  VolTarget         5/6    0.354   0.370  -0.151   1.133  0.340   gate 3 fails (DSR margin -0.151) -> HOLD
  MeanReversion     5/6    0.374   0.191  -0.290   0.952  0.814   gate 3 fails (DSR margin -0.290) -> HOLD
  MACD              4/6    0.469   0.013  -0.996   0.487 -0.473   gates 1,3,4 fail -> HOLD
  BollBreak         4/6    0.551   0.344  -0.182   1.143  0.773   gates 1,2,3 fail -> HOLD
  Breakout          2/6    0.571   0.088  -0.584   0.981 -0.480   gates 1,2,3 fail -> HOLD
  Verdict: no family is marked PROMOTE. Trend clears all four gates at the default S=8 block count
  (folds 5/6, PBO 0.4829 < 0.50, DSR p 0.562 / margin +0.0713 > 0, SR@20 1.384 > 0) but PBO is a boundary:
  0.4000 / 0.4800 / 0.4829 / 0.5048 / 0.4740 at S=4/6/8/10/12 (4 of 5 below 0.50) — it fails at S=10, and
  Trend was already held as a boundary case on 2026-12-13. No promotion, gates unchanged.
  Best-by-IS configs (IS / OOS, entries): BollBreak EQ-Boll-0446 1.45/0.79 (11); BollRev EQ-Boll-0464 1.39/0.58 (9);
  Breakout CR-Brea-1055 1.55/-0.41 (15); MACD CR-MACD-1375 1.19/-0.34 (143); MeanReversion EQ-Mean-0318 1.47/0.87 (16);
  MomentumRotation EQ-Mome-0379 1.96/0.44 (14); Trend EQ-Tren-0004 1.99/0.49 (13); VolTarget EQ-VolT-0481 1.71/0.40 (46).
  PBO by class: COMMODITY 0.457, CRYPTO 0.357, EQUITY 0.500, ETF 0.371, FOREX 0.435; N_eff 1,446.
STEP 5: refresh.sh reports PUBLISH_SKIPPED on this VM (no git binary/push credential inside the VM); the built
  pages were pushed from the host with the owner's GitHub credential in this run.
Next: point-in-time universe remains the only route to unfreeze QUEUE 1–12 (research/pit-feasibility.md).

- 2026-12-23 11:10Z · **Trial 101 / H101 BTC -> altcoin 1-hour lead-lag, next-hour long-only (ETH/SOL/ADA, Binance spot 1h) — FAIL (0 of 5 gates).** HISTORICAL on closed 1h bars (2020-08-11..2026-12-22; 2,313 complete days), OOS 720 days 2025-01-01..2026-12-21. Rule: signal at close t if BTC hourly return > 0 and |btc_r| >= 0.5 * rolling std(60h); long ETH/SOL/ADA each 1/3 at open t+1, hold 1 bar, exit open t+2, 5 bps/side, 365 ann. Pre-reg `research/h101/PREREG_H101.md` sha256 `ad06b4edfc3713c69254d94d93215854e13aef2adcfa3e89fbedaf30a704b71f` sealed before measurement; script `research/h101/h101.py`, independent rebuild `research/h101/verify_h101.py` PASS 23/23. Results: A book SR -4.4265 / cum -96.67% (gross SR -0.1201 / -19.90%, MDD -96.67%, mean gross 0.249, entries OOS 4309) vs EW rebalanced -0.4919 / -65.14% vs EW B&H net -0.5274 / -65.45%. Gates: (a) FAIL [-6.3375, -4.0767]; (b) FAIL [-3.8302, -1.2672]; (c) FAIL 7 of 7 blocks negative; (d) FAIL observed -4.4265 vs null p95 -0.4317; (e) beats EW B&H net FAIL diff -3.8991 CI [-5.1029, -2.8516]. Pooled OOS 1h event-study diff +0.2148 bps CI [-0.7559, +1.1560]. No variant queued; family stops; nothing promoted. Trial counter 101, Bonferroni 5%/101 = 0.0495%.


## 2026-12-23 14:09Z — daily: no family (QUEUE 1–12 still FROZEN); closed paper trades now listed on both pages + audited
STEP 0/1 paper book: live.json 2026-12-23 14:09:17Z reports **opened 10, open 8, closed 2, realised $53.51**
  (closed count UNCHANGED from the 2026-12-22 review: still 2 closed, 8 open; no exit rule has fired since
  2026-12-21 01:15:02Z). Latest scan: 20 symbols, held 8, signals_long 7, new_entries 0, exits 0,
  no_signal 12, errors 0, last closed bar 2026-12-22. Open positions: L04 SPY +15.81, L08 TLT -0.87,
  L11 MSFT +20.59, L12 AAPL +3.32, L13 AMZN +39.92, L14 JPM +6.20, L15 XOM +18.98, L20 NG=F -48.16
  (sum unrealised +$55.79).
  DEFECT FOUND: with closed = 2, neither page listed the two closed trades. index.html printed
  "closed trades are listed at the realised price" but its table only rendered live.json["positions"]
  (open); simple.html only had a warning for closed == 0 and rendered nothing for closed > 0. So the
  only closed trades in the book could not be seen anywhere.
  FIX (the day's one verified improvement): build_index.py now renders a "Closed paper trades" card
  (id, symbol, rule, entry px, exit px, %, realised $, entered/exited UTC, why out) from live.json["closed"],
  embeds "paperclosed" in the DATA block; live_section.py (simple.html) renders a closed-trades table and a
  closed-count banner when closed > 0; verify_numbers.py gained 3 checks (111 -> 114): index.html lists
  every closed trade, index.html embedded paperclosed = live.json closed rows, simple.html lists every
  closed trade. Demonstrated the 3 new checks FAIL on the old pages (111/114, missing L05, L19) and PASS
  after rebuilding (114/114).
STEP 2: no TODO row exists (all twelve rows FROZEN by the 2026-12-11 decision). No family added, none
  marked IN PROGRESS.
STEP 3: bash refresh.sh at 2026-12-23T14:08:57Z exited 0: NUMBER AUDIT PASS 114/114, JS LINT PASS,
  PAGES: rebuilt and verified; PUBLISH_SKIPPED inside the VM (no git binary / no push credential there).
  build_page.py remains retired (fails: FileNotFoundError: [Errno 2] No such file or directory: 'results.json').
STEP 4/4b gate readings from the 14:09Z rebuild (research/gates.json, 2,450 configs, 5 bps/side, OOS after
  2024-12-31; roster IS median 0.2100, OOS median 0.3285, rank IC 0.0754, OOS positive 71.59%;
  N_eff 1,446.82; SR0 daily N 0.0843 / N_eff 0.0809):
  family            folds  PBO     DSR p   margin   SR@20   OOS@20  gates(1-4) verdict
  Trend             5/6    0.4771  0.5595  +0.0680   1.3840  +0.4598  1111  HOLD (boundary)
  MomentumRotation  4/6    0.4343  0.5497  +0.0556   1.3595  +0.3862  0111  HOLD (gate 1 fails)
  BollRev           6/6    0.4314  0.1692  -0.3448   0.8681  +0.4753  1101  HOLD (gate 3 fails)
  VolTarget         5/6    0.3457  0.3676  -0.1543   1.1328  +0.3402  1101  HOLD (gate 3 fails)
  MeanReversion     5/6    0.3749  0.1884  -0.2934   0.9522  +0.8145  1101  HOLD (gate 3 fails)
  MACD              4/6    0.4714  0.0137  -0.9823   0.5044  -0.4136  0101  HOLD (gates 1,3 fail)
  BollBreak         4/6    0.5571  0.3409  -0.1852   1.1426  +0.7734  0001  HOLD (gates 1,2,3 fail)
  Breakout          2/6    0.5686  0.0868  -0.5876   0.9808  -0.4799  0001  HOLD (gates 1,2,3 fail)
  Verdict: Trend reads PASS on all four gate numbers at S=8 (folds 5/6, PBO 0.4771 < 0.50, DSR p 0.5595 /
  margin +0.0680 > 0, SR@20bps 1.3840 > 0) and PBO is below 0.50 in all five block counts tested
  (S=4/6/8/10/12 -> 0.4000/0.4900/0.4771/0.4968/0.4697; research/pbo-stability.json). It stays **HOLD**, not
  PROMOTE: the PBO margin is 0.0032 at S=10 and was 0.5048 there on the 2026-12-22 build — a boundary that
  flips with the data vintage is not a margin (same hold as 2026-12-13), and QUEUE 1-12 stay FROZEN pending the
  point-in-time universe (research/pit-feasibility.md). No family is promoted; nothing is proven on in-sample numbers.
  Best-by-IS config per family (IS / OOS, entries): BollBreak EQ-Boll-0446 1.4466/0.7853 (11); BollRev
  EQ-Boll-0464 1.3924/0.5790 (9); Breakout CR-Brea-1055 1.5495/-0.4122 (15); MACD CR-MACD-1375
  1.1825/-0.2838 (143); MeanReversion EQ-Mean-0318 1.4699/0.8719 (16); MomentumRotation EQ-Mome-0379
  1.9606/0.4375 (14); Trend EQ-Tren-0004 1.9899/0.4942 (13); VolTarget EQ-VolT-0481 1.7143/0.4037 (46).
  PBO by class: COMMODITY 0.4571, CRYPTO 0.3286, EQUITY 0.5000, ETF 0.3714, FOREX 0.4853.
Next: point-in-time universe remains the only route to unfreeze QUEUE 1–12 (research/pit-feasibility.md).

- 2026-12-23 15:58Z · **Trial 102 / H102 crude-oil momentum as an energy-sector (XLE) timing filter - FAIL (2 of 5 gates).** HISTORICAL on closed daily bars (CL=F vs XLE inner join 6274 bars, 2001-12-13..2026-12-11; OOS deciding 2018-01-02..2026-12-10, 2246 holding bars). Rule: ratio = CL close t / close t-20; ratio > 1 -> long XLE at open t+1, hold 1 bar, exit open t+2, 5 bps/side, 252 ann. Pre-reg `research/h102/PREREG_H102.md` sha256 `ff7ba5a2444c502b120de05e58dcf9bf059e8231ad1714fed300c0aebc995406` sealed before measurement; script `research/h102/h102.py`, independent rebuild `research/h102/verify_h102.py` PASS 24/24. Results: A book SR +0.6493 / cum +177.09% (gross SR +0.7019 / +205.77%, MDD -26.61%, exposure 0.533, round trips 98) vs XLE B&H net +0.4675 / +137.26% vs SPY B&H +0.7668. Gates: (a) FAIL [-0.1335, +1.0525]; (b) FAIL [-0.6434, +0.5318]; (c) PASS 2 of 7 blocks negative; (d) PASS observed +0.6493 vs null p95 +0.4226; (e) beats XLE B&H FAIL diff +0.1818 CI [-0.2963, +0.6669]. No variant queued; family stops; nothing promoted. Trial counter 102, Bonferroni 5%/102 = 0.0490%.

- 2026-12-23 17:50Z · **FX exchange-local date correction (no new trial; counter stays 102).** Yahoo daily bars are stamped at exchange-local midnight in UTC; UK FX is 23:00Z of the previous UTC day in BST, so data_proof FX rows labelled in naive UTC had Sunday rows and no Fridays. data_proof untouched; exchange-local copies in `data_proof_fx_local/` (prices unchanged, max abs diff 0.0). FOREX walk-forward: stitched SR -0.2888 (was -0.1851), null p95 +0.1462, p 0.8180, EW -0.0289, mean IC -0.1180 CI [-0.2259, -0.0160] -> FAIL. H77 / trial 92: book SR -0.5461 vs EW +0.2988 -> FAIL. Nothing promoted.

- 2026-12-23 18:14Z · **Trial 103 / H103 copper momentum as a materials-sector (XLB) timing filter - FAIL (2 of 5 gates).** HISTORICAL on closed daily bars (HG=F vs XLB inner join 6273 bars, 2001-12-13..2026-12-11; OOS deciding 2018-01-02..2026-12-10, 2247 holding bars). Rule: ratio = HG close t / close t-20; ratio > 1 -> long XLB at open t+1, hold 1 bar, exit open t+2, 5 bps/side, 252 ann. Pre-reg `research/h103/PREREG_H103.md` sha256 `ed7b619d8c018aadeb826835df4fbdd9ecdef9e1574de5a6a3054f01d4a32919` sealed before measurement; script `research/h103/h103.py`, independent rebuild `research/h103/verify_h103.py` PASS 24/24. Results: A book SR +0.4947 / cum +74.10% (gross SR +0.5931 / +98.17%, MDD -24.19%, exposure 0.563, round trips 129) vs XLB B&H net +0.4513 / +95.45% vs SPY B&H +0.7668. Gates: (a) FAIL [-0.2914, +0.7781]; (b) FAIL [-0.6676, +0.2940]; (c) PASS 2 of 7 blocks negative; (d) PASS observed +0.4947 vs null p95 +0.4118; (e) beats XLB B&H FAIL diff +0.0434 CI [-0.3833, +0.4513]. No variant queued; family stops; nothing promoted. Trial counter 103, Bonferroni 5%/103 = 0.0485%.

- 2026-12-23 18:40Z · **Peer review corrections applied (Zephyr-GX10 note notes/2026-12-23/zephyr-gx10-h98-h99-verify-0736z): H97/H98/H99 wording and OOS-scope labels - no new trial; counter stays 103.** Fixed 6 items: H98 queue header 1 of 5 -> 2 of 5 gates ((b), (e) fail); H97 queue header 0 of 4 -> 2 of 4 gates ((a), (b) fail, (c), (d) pass); H98 switches/turnover and H99 turnover were full-sample -> now labelled with OOS values (H98 OOS turnover 10.09375, 167 switch bars, cost 0.5047%, full-sample 99.71875 / 1,622; H99 OOS turnover 13.0625, cost 0.6531%, full-sample 218.875); pattern-queue PQ-7 header 0 of 3 -> 2 of 5 gates; H98 per-class corner shares labelled full-sample (EQUITY 6.23% / OOS 9.87%, ETF 5.99% / OOS 9.50%); H99 per-class entries labelled full-sample (EQUITY 1,026 / OOS 82, ETF 2,476 / OOS 124, OOS 206). Verdicts unchanged, no results JSON modified.

- 2026-12-23 18:55Z · **Trial 104 / H104 yield-curve slope momentum as a SPY timing filter - KILL (0 of 5 gates).** HISTORICAL on closed daily bars (SPY + IEF + SHY inner join 6133 bars, 2002-07-30..2026-12-11; OOS deciding 2018-01-02..2026-12-10, 2248 holding bars). Rule: ratio = (IEF/SHY) close t / close t-20; ratio - 1 < 0 (curve steeper) -> long SPY at open t+1, hold 1 bar, exit open t+2, 5 bps/side, 252 ann. Pre-reg `research/h104/PREREG_H104.md` sha256 `e47a25e112c04454e76546cec3a9f4526cbb0e53d25e114295686ee62b2271ec` sealed before measurement; script `research/h104/h104.py`, independent rebuild `research/h104/verify_h104.py` PASS 24/24. Results: A book SR +0.1586 / cum +11.19% (gross SR +0.2703 / +25.56%, MDD -34.20%, exposure 0.514, round trips 121) vs SPY B&H net +0.7662 / +199.50%. Gates: (a) FAIL [-1.1491, +0.1083]; (b) FAIL [-1.5557, -0.3303]; (c) PASS 2 of 7 blocks negative; (d) FAIL observed +0.1586 vs null p95 +0.6925; (e) beats SPY B&H FAIL diff -0.6076 CI [-1.0564, -0.1668] (upper bound <= 0 -> KILL). No variant queued; family stops; nothing promoted. Trial counter 104, Bonferroni 5%/104 = 0.0481%.

- 2026-12-23 19:08Z · **Trial 105 / H105 variance risk premium (VIX implied variance - 20-day realized variance) as a SPY timing filter - FAIL (1 of 5 gates).** HISTORICAL on closed daily bars (SPY data_proof + data/VIX.csv inner join 4514 bars, 2009-01-02..2026-12-11; OOS deciding 2018-01-02..2026-12-10, 2248 holding bars). Rule: RV20 = var(SPY daily returns t-19..t, ddof=1)*252; IV = (VIX/100)^2; VRP = IV - RV20 > 0 -> long SPY at open t+1, hold 1 bar, exit open t+2, 5 bps/side, 252 ann. Pre-reg `research/h105/PREREG_H105.md` sha256 `3095a611278f0a79adeb3939e030e809203106553f4e4abd1601187fc6a4531d` sealed before measurement; script `research/h105/h105.py`, independent rebuild `research/h105/verify_h105.py` PASS 24/24. Results: A book SR +0.5620 / cum +96.90% (gross SR +0.6025 / +108.36%, MDD -23.20%, exposure 0.838, round trips 56) vs SPY B&H net +0.7662 / +199.50%. Gates: (a) FAIL [-0.6704, +0.2534]; (b) FAIL [-1.0572, -0.0819]; (c) PASS 1 of 7 blocks negative; (d) FAIL observed +0.5620 vs null p95 +0.7080; (e) beats SPY B&H FAIL diff -0.2041 CI [-0.4781, +0.0521]. No variant queued; family stops; nothing promoted. Trial counter 105, Bonferroni 5%/105 = 0.0476%.

- 2026-12-23 19:45Z · **Trial 106 / H106 consumer risk-appetite rotation XLY vs XLP - FAIL (1 of 5 gates).** HISTORICAL on closed daily bars (XLY + XLP + SPY inner join 6290 bars, 2001-12-12..2026-12-11; OOS deciding 2018-01-02..2026-12-10, 2248 holding bars). Rule: mom_j = close_j,t / close_j,{t-20} - 1; mom_XLY > mom_XLP -> hold XLY, else XLP; fill open t+1, held open t+1 -> open t+2; 5 bps/side on turnover; 252 ann. Pre-reg `research/h106/PREREG_H106.md` sha256 `1bc123243898d91a72763081bb31e8d9798daab3d5e6c57fcede81b0648354ea` sealed before measurement; script `research/h106/h106.py`, independent rebuild `research/h106/verify_h106.py` PASS 25/25. Results: A book SR +0.4848 / cum +91.76% (gross SR +0.6237 / +141.59%, MDD -29.28%, XLY share 0.532, round trips 115, switches 231) vs C 50/50 B&H net +0.6142 / +126.14%. Gates: (a) FAIL [-0.6020, +0.3618]; (b) FAIL [-0.6862, +0.2515]; (c) PASS 2 of 7 blocks negative; (d) FAIL observed +0.4848 vs null p95 +0.5606; (e) beats 50/50 B&H FAIL diff -0.1294 CI [-0.4481, +0.1657]. No variant queued; family stops; nothing promoted. Trial counter 106, Bonferroni 5%/106 = 0.0472%.

- 2026-12-23 19:56Z · **ARENA ALIGNED EXCESS-RETURN SERIES + DSR/PBO RE-RUN ON EXCESS RETURNS (R6 support) - not a new trial (counter stays 106).** Built an equal-weight class benchmark for all 5 arena classes from the arena's own `data/*.csv` (dates match `series_all.npz` exactly: EQUITY/ETF 1,252 bars, CRYPTO 1,824, FOREX 1,297, COMMODITY 1,256) and re-ran `cv_validate.py`'s exact DSR / CSCV PBO / expected-max-SR arithmetic on excess net returns (`gross - 0.0005*turn - bench`). Step 0 reproduces `research/gates.json` cv exactly (73/73 checks, max abs diff 0). Raw: daily_sr_variance 5.812546e-04, SR0(N=2450) 0.084426, N_eff 1446.86; PBO+DSR pass MomentumRotation (0.4914 / 0.5484 / +0.0543) and Trend (0.4771 / 0.5583 / +0.0666). Excess: daily_sr_variance 4.245750e-04, SR0(N=2450) 0.072155, SR0(N_eff 654.18) 0.064544; **0 of 8 families pass** PBO+DSR - Trend EQ-Tren-0004 excess PBO 0.3771, DSR p 0.0011, margin -1.3678; MomentumRotation EQ-Mome-0379 excess PBO 0.5543, DSR p 0.0949, margin -0.5865. On excess returns 509 of 2,450 configs have positive OOS Sharpe (raw 1,754), median OOS Sharpe -0.5983 (raw +0.3282), 0 configs with excess DSR p >= 0.5 (max 0.1319 ET-Mome-0872). Re-selecting best-by-IS on excess returns still gives 0 of 8 families passing (best selected DSR p 0.0255, ET-Tren-0534). Script `research/arena_excess/build_excess.py` sha256 `adf35eaacb6663c5a34f764c6e1d1581bd47eb37963dd4d1a5a7306a580dbc38`; outputs `research/arena_excess/excess_gates.json`, `excess_returns.npz`, `arena_excess_registry.csv`; independent rebuild `verify_excess.py` PASS 71/71. No arena code/data changed; nothing promoted; no new trial.

- 2026-12-23 20:05Z · **Trial 107 / H107 sector momentum rotation (top-1 of 9 SPDR sector ETFs by 20-bar return) - FAIL (1 of 5 gates).** HISTORICAL on closed daily bars (9 sectors + SPY inner join 6290 bars, 2001-12-12..2026-12-11; OOS deciding 2018-01-02..2026-12-10, 2248 holding bars). Rule: mom_j = close_j,t / close_j,{t-20} - 1; target weight 1 in the top sector (ties alphabetical), 0 in the other 8; fill open t+1, held open t+1 -> open t+2; 5 bps/side on turnover (switch 10 bps); 252 ann. Pre-reg `research/h107/PREREG_H107.md` sha256 `0ee6d1b5b9efaa2a1f798ce9f7ef9ab226f5c4105a829ed937c5e75544137a10` sealed before measurement; script `research/h107/h107.py`, independent rebuild `research/h107/verify_h107.py` PASS 28/28. Results: A book SR +0.4378 / cum +96.84% (gross SR +0.6777 / +227.89%, MDD -41.64%, episodes 510, switches 509, total cost 51.00%) vs C EW 9-sector B&H net +0.7127 / +160.91% vs SPY +0.7665 / +199.65%. Gates: (a) FAIL [-0.5805, +0.4956]; (b) FAIL [-0.6744, +0.4174]; (c) PASS 2 of 7 blocks negative; (d) FAIL observed +0.4378 vs null p95 +0.5087; (e) beats EW B&H FAIL diff -0.2749 CI [-0.7617, +0.1741]. No variant queued; family stops; nothing promoted. Trial counter 107, Bonferroni 5%/107 = 0.0467%.

- 2026-12-23 20:20Z · **Trial 108 / H108 credit-spread momentum (HYG vs LQD 20-bar return spread) as a SPY timing filter - FAIL (1 of 5 gates).** HISTORICAL on closed daily bars (HYG + LQD + SPY inner join 4951 bars, 2007-04-11..2026-12-11; OOS deciding 2018-01-02..2026-12-10, 2248 holding bars). Rule: mom_j = close_j,t / close_j,{t-20} - 1; spread = mom_HYG - mom_LQD; spread > 0 -> long SPY, else cash; fill open t+1, held open t+1 -> open t+2; 5 bps/side on change; 252 ann. Pre-reg `research/h108/PREREG_H108.md` sha256 `8e5697c93bbb5365aff0287a0c96d257ec6d7638d9b0ced791941e367012a172` sealed before measurement; script `research/h108/h108.py`, independent rebuild `research/h108/verify_h108.py` PASS 27/27. Results: A book SR +0.3902 / cum +43.85% (gross SR +0.4903 / +60.74%, MDD -35.21%, exposure 0.589, round trips 111, switches 222, total cost 11.10%) vs SPY B&H net +0.7662 / +199.50%. Gates: (a) FAIL [-0.8544, +0.4011]; (b) FAIL [-1.3064, -0.1739]; (c) PASS 2 of 7 blocks negative; (d) FAIL observed +0.3902 vs null p95 +0.6919; (e) beats SPY B&H FAIL diff -0.3760 CI [-0.8336, +0.0808]. No variant queued; family stops; nothing promoted. Trial counter 108, Bonferroni 5%/108 = 0.0463%.

- 2026-12-23 20:27Z · **Trial 109 / H109 volatility-regime timing filter on SPY (rv20 < trailing 252-day median) - FAIL (2 of 5 gates).** HISTORICAL on closed daily bars (SPY data_proof 6290 bars, 2001-12-12..2026-12-11; OOS deciding 2018-01-02..2026-12-10, 2248 holding bars). Rule: rv20 = std(r t-19..t, ddof=1)*sqrt(252); med252 = median(rv20 t-251..t); rv20 < med252 -> long SPY, else cash; fill open t+1, held open t+1 -> open t+2; 5 bps/side on change; 252 ann. Pre-reg `research/h109/PREREG_H109.md` sha256 `59131716f1b03237865fd6ab362a1e6f656fc015b4e98ad50d7a4c1149692541` sealed before measurement; script `research/h109/h109.py`, independent rebuild `research/h109/verify_h109.py` PASS 27/27. Results: A book SR +0.7232 / cum +68.26% (gross SR +0.7706 / +74.51%, MDD -12.32%, vol +8.58%, exposure 0.503, round trips 36, switches 73, total cost 3.65%) vs SPY B&H net +0.7662 / +199.50% (MDD -32.05%). Gates: (a) FAIL [-0.2008, +0.9534]; (b) FAIL [-1.0283, +0.0249]; (c) PASS 0 of 7 blocks negative; (d) PASS observed +0.7232 vs null p95 +0.7136; (e) beats SPY B&H FAIL diff -0.0430 CI [-0.6146, +0.5166]. No variant queued; family stops; nothing promoted. Trial counter 109, Bonferroni 5%/109 = 0.0459%.

- 2026-12-23 21:01Z · **Trial 110 / H110 200-day moving-average timing filter on SPY (close > SMA200 -> long, else cash) - FAIL (1 of 5 gates).** HISTORICAL on closed daily bars (SPY data_proof 6290 bars, 2001-12-12..2026-12-11; OOS deciding 2018-01-02..2026-12-10, 2248 holding bars). Rule: sma200_t = mean(close t-199..t); close_t > sma200_t -> long SPY, else cash; fill open t+1, held open t+1 -> open t+2; 5 bps/side on change; 252 ann. Pre-reg `research/h110/PREREG_H110.md` sha256 `3093c7edc3e767ea20960b96d2ade662be9c6a5a2d56bda7957936bbc7ad1cf3` sealed before measurement; script `research/h110/h110.py`, independent rebuild `research/h110/verify_h110.py` PASS 27/27. Results: A book SR +0.6911 / cum +106.16% (gross SR +0.7141 / +111.69%, MDD -20.09%, vol +12.96%, exposure 0.817, round trips 26, switches 53, total cost 2.65%) vs SPY B&H net +0.7662 / +199.50% (MDD -32.05%). Gates: (a) FAIL [-0.3000, +0.6750]; (b) FAIL [-0.8804, +0.0298]; (c) PASS 1 of 7 blocks negative; (d) FAIL observed +0.6911 vs null p95 +0.6917; (e) beats SPY B&H FAIL diff -0.0751 CI [-0.4533, +0.3071]. No variant queued; family stops; nothing promoted. Trial counter 110, Bonferroni 5%/110 = 0.0455%.

- 2026-12-23 21:20Z · **R6 trial-registry reconciliation + excess-return audit on FTE data - not a new trial (counter stays 110).** Registry `docs/TRIAL_REGISTRY.json` (2026-12-17T00:08:03Z): 911 rows (audit3_ledger 65, agent_tabs 8, registered_forward 3, edge_rounds 835), 186 unique hypothesis strings, 106 families, 0 DSR values on excess basis; edge rounds 835 rows = 110 unique (family, variant), trials_total sum 322,112 vs summary trials_reported 119,879. Audit3 ledger (2026-12-23T18:32Z): 335 cells, 48 tested, n_trials_dsr 335, 0 cells with dsr_local, max dsr 0.1734. Against `reports/pick_excess_returns.json` (2,043 picks, 56 strategies, 2026-02-17..2026-11-20): 34 of 48 tested cells matched; 29 with >=10 excess picks; 14 with none. Pooled mean excess +0.4020 pp file / -0.1633 pp direction-adjusted; net of slippage +0.3355 / -0.2298 pp. `dsr_v2.deflated_sharpe` (N=335): file-basis max 0.9998 (CRYPTO luxalgo_confluence SHORT, 1 cell >= 0.95); direction-adjusted max 0.5195 (CRYPTO luxalgo_confluence LONG, 0 cells >= 0.95); net direction-adjusted max 0.2174 (0 cells >= 0.95). Script `research/arena_excess/r6_excess/reconcile_r6.py` sha256 a50636cc...; outputs `r6_excess_report.json` sha256 abbd110d..., `R6_RECONCILIATION.md` sha256 d385745f.... Nothing promoted; no repo edited.
2026-12-24 12:21Z — Crude-oil (USO) momentum as SPY timing filter — FAIL

- 2026-12-24 13:35Z · **Trial 117 / H117 Treasury auction concession (BOND), 10-Year primary arm - INSUFFICIENT_N** (sample feasibility only; NO return/Sharpe/CI was computed). Pre-reg sealed 2026-12-24T10:40Z (sealed-text sha256 abc5bc38b1ff0d7c4231e3f3fb831bb329549ab72fb7390f713c027080e3e063), family key `auction-concession`, new. Measured: 2026 Note auctions 64 total (matches the prereg feasibility line) but the OOS half-year 2026-07-01..2026-12-31 holds only 23 and the last auction dated in the data is 2026-10-22; the policy-selected 10-Year arm has **n_resolved = 2** (2026-07-23, 2026-08-12), 3 in IS -> the pre-registered kill criterion n_resolved<30 FIRES and no WR/PF/DSR is read. Two defects found on the way: (1) the prereg's API path `fiscal_service/v2/.../auctions_query` is HTTP 404 (working path is `fiscal_service/v1/accounting/od/auctions_query`); (2) the rule's when-issued leg has NO reachable source - auctions_query carries no when-issued field and every `when_issued*` endpoint is 404 under v1 and v2, so the par curve cannot stand in for it. **The family stops on data grounds, not on a failed result, and must not be re-queued without a real when-issued yield source.** Independent rebuild `research/h117/verify_h117.py` PASS 15/15 (own HTTP fetch, own counting, own endpoint probes). Trial counter 117, Bonferroni 5%/117 = 0.0427%. Nothing promoted.

- 2026-12-24 14:05Z · **Trial 118 / H118 power-adequacy re-read of the momentum SPY-timing family - FAIL (both arms), and a power-adequacy audit of the whole trial record.** The lab's own gate audits give joint power at IR 1.0 of **0.62** fully invested / **0.044** sparse on a T=489 window (research/lab_gate_power_audit_v2.json) versus **0.99** / **0.96** at T=2000 (research/lab_gate_power_audit_v5.json). `research/h118/power_audit.py` applied that to the record: **7 of the last 17 trials were decided on fewer than 2000 OOS bars** - 100 (721), 101 (720), 111 (142), 112 (487), 113 (487), 114 (396), 116 (710) - so their FAILs are evidence the gate could not see an edge, not evidence there is none. Re-read on the long window (same rule, same benchmark, same costs, same gates): gold momentum (H112 re-read) OOS **4,262** bars 2010-01-04..2026-12-11, A SR +0.6336 cum +180.73% vs SPY B&H +0.8482 / +745.38%; oil momentum (H113/H115 re-read) OOS **4,269** bars 2010-01-04..2026-12-22, A SR +0.5991 cum +159.95% vs SPY B&H +0.8580 / +773.26%. Both arms **0 of 5 gates**, and gate (b) is entirely BELOW zero on both (gold [-1.0364, -0.1325], oil [-1.0306, -0.2589]) - each filter is *significantly worse than simply holding* on a paired basis, not merely unable to beat it. So the powered verdict matches the underpowered one and is stronger: the momentum SPY-timing family is closed on evidence, not on sample size. Independent rebuild `research/h118/verify_h118.py` PASS 28/28. Trial counter 118, Bonferroni 5%/118 = 0.0424%. Nothing promoted. **Still to re-read on a long window: 100, 101, 111, 114, 116** - 114 (USDJPY momentum) is re-readable on data_proof/USDJPY_X.csv (6,491 rows from 2001-12-11) and is next; 100/101/111/116 are crypto and the deep crypto history starts 2020-04, so their reachable window is shorter. Each re-read needs its own pre-registration and is a re-read, not a fresh trial.


## 2026-12-24 14:10Z — daily: no family (QUEUE 1–12 still FROZEN); published src/ mirror had drifted from the pipeline that ran
STEP 0/1 paper book: live.json 2026-12-24 14:10:20Z reports **opened 10, open 8, closed 2, realised $53.51**
  (closed count UNCHANGED since 2026-12-22: still 2 closed, 8 open; no exit rule has fired since 2026-12-21 01:15:02Z).
  Scan: 20 symbols, held 8, signals_long 6 (down from 7 on 2026-12-23), new_entries 0, exits 0, no_signal 12,
  errors 0, last closed bar 2026-12-23. Open: L04 SPY +19.87, L08 TLT -0.81, L11 MSFT +22.06, L12 AAPL +4.64,
  L13 AMZN +40.73, L14 JPM +8.66, L15 XOM +20.65, L20 NG=F -57.83 (sum unrealised +$57.33).
STEP 2: no TODO row exists (all twelve rows FROZEN by the 2026-12-11 decision). No family added, none marked IN PROGRESS.
STEP 3: bash refresh.sh at 2026-12-24T14:10:00Z exited 0: NUMBER AUDIT PASS **116/116**, JS LINT PASS,
  PAGES: rebuilt and verified; PUBLISH_SKIPPED inside the VM (no git binary / no push credential there).
  build_page.py is still retired (fails: FileNotFoundError: [Errno 2] No such file or directory: 'results.json').
DEFECT FOUND AND FIXED (the day's one verified improvement): the PUBLISHED repo's src/ copies of the
  pipeline had drifted from the working copy that actually produced the pages. The pipeline exists in two
  layouts (VM root + repo src/) and refresh.sh resolves each step as ROOT/<name> then src/<name>, so a step
  can run one revision locally and ship another. Concretely: src/simple.py, src/verify_numbers.py and
  src/live_section.py in eltonaguiar/goldmine-arena were the previous revision, and running the PUBLISHED
  audit (src/verify_numbers.py fetched from GitHub) against today's artifacts FAILED 4 checks, including
  "001 backtest: compounded trades reproduce published return (41.11% vs published 38.17%)" - the repo's own
  audit could not reproduce the repo's own published number. Independently confirmed: the review copy of
  tools/ci_anchor_gate.py had the same shape of drift (ETF-SWEEP-1 bench 9.0 vs the FTE authority's 8.6,
  AUTHORITY_CHANGED 2026-12-09 vs 2026-12-19) and its "Shared modules - authority drift" job has been red
  every day since 2026-12-22.
  FIXES (all in this workspace + the published repo):
   - NEW src/sync_src.py: copies the root pipeline into src/ (idempotent; --check mode), called from
     refresh.sh right after sync_queue_book.py, so the mirror cannot lag the code that ran.
   - verify_numbers.py: new check "src/ mirror: every pipeline script is byte-identical to the root copy"
     (audit 115 -> 116 checks) - the drift now fails the audit instead of shipping.
   - NEW src/audit_rebuild_parity.py: rebuilds the published repo layout in a temp dir and runs the audit
     FETCHED FROM THE REPO against it, so a clean checkout must reproduce the published numbers. It fetches
     through the GitHub API, not raw.githubusercontent: on 2026-12-24 raw served a CACHED older revision for
     minutes after the push (27,796 B vs the API's 30,322 B) and the parity gate was testing the old audit.
     Result after the fix: PASS 3/3 - root/src byte-identical (27 scripts), published audit PASS 116/116 on the
     repo layout, same check count as the local audit.
STEP 4/4b gate readings from the 14:10Z rebuild (research/gates.json, 2,450 configs, 5 bps/side, OOS after
  2024-12-31; roster IS median 0.2030, OOS median 0.3264, rank IC 0.0889, OOS positive 71.76%;
  N_eff 1,446.58; SR0 daily N 0.0852 / N_eff 0.0817):
  family            folds  PBO     DSR p   margin   SR@20   OOS@20  gates(1-4) verdict
  Trend             5/6    0.4771  0.5502  +0.0572   1.3867  +0.4684  1111  HOLD (boundary)
  MomentumRotation  4/6    0.4829  0.5453  +0.0507   1.3679  +0.4114  0111  HOLD (gate 1 fails)
  BollRev           6/6    0.4086  0.1664  -0.3480   0.8778  +0.4965  1101  HOLD (gate 3 fails)
  VolTarget         5/6    0.3286  0.3638  -0.1588   1.1415  +0.3636  1101  HOLD (gate 3 fails)
  MeanReversion     5/6    0.3825  0.1876  -0.2935   0.9630  +0.8343  1101  HOLD (gate 3 fails)
  MACD              4/6    0.4600  0.0130  -0.9905   0.5128  -0.4377  0101  HOLD (gates 1,3 fail)
  BollBreak         4/6    0.5571  0.3367  -0.1903   1.1508  +0.7930  0001  HOLD (gates 1,2,3 fail)
  Breakout          2/6    0.5714  0.0810  -0.6037   0.9808  -0.4795  0001  HOLD (gates 1,2,3 fail)
  Verdict: 0 of 8 families promoted. Trend reads PASS on all four gate numbers (folds 5/6, PBO 0.4771 < 0.50,
  DSR p 0.5502 / margin +0.0572 > 0, SR@20bps 1.3867 > 0) and PBO is below 0.50 in all five block counts
  (S=4/6/8/10/12 -> 0.4000/0.4900/0.4771/0.4968/0.4697; research/pbo-stability.json), but the S=10 margin is
  0.0032 and it read 0.5048 there on the 2026-12-22 build - a boundary that flips with the data vintage is
  not a margin, so it stays **HOLD** (as on 2026-12-13 and 2026-12-22). Nothing is proven on in-sample numbers.
  Best-by-IS config per family (IS / OOS, entries): BollBreak EQ-Boll-0446 1.4466/0.8048 (11); BollRev
  EQ-Boll-0464 1.3924/0.6012 (9); Breakout CR-Brea-1055 1.5502/-0.4119 (15); MACD CR-MACD-1375
  1.2125/-0.3081 (143); MeanReversion EQ-Mean-0318 1.4699/0.8963 (16); MomentumRotation EQ-Mome-0379
  1.9606/0.4626 (14); Trend EQ-Tren-0004 1.9899/0.5027 (13); VolTarget EQ-VolT-0481 1.7144/0.4272 (46).
  PBO by class: COMMODITY 0.4571, CRYPTO 0.2714, EQUITY 0.5000, ETF 0.3571, FOREX 0.5303.
PUBLISH: eltonaguiar/goldmine-arena main = commit b0340354 (2026-12-24 14:11:57Z; the build itself is
  6b698797). Live check: https://eltonaguiar.github.io/goldmine-arena/ = 10ae590dd408bb49d062514301aa5f3e1ff01d49f8f2c14cc59d6a6bda45ba28 MATCH
  and .../simple.html = 3a8c69fefabf7dba2c399bf97daaa9d7524362fd7fccad2816b8d422a087f54e MATCH; the live page
  shows "built 2026-12-24 14:10:23 UTC", "Closed paper trades — 2 realised", "10 trades opened · 8 still open ·
  2 closed · $53.51 realised". Pages build 14:11:59Z -> built 14:12:48Z (commit b0340354).
  eltonaguiar/antigravity_review_Nov192026 main = commit d13d5bd609ea912b5662b6022302f0ae3c73d92b
  (2026-12-24 14:12:05Z) - docs/goldmine/index.html + docs/goldmine/simple.html only; repo bytes verified
  via the GitHub blob API (index 10ae590d..., simple 3a8c69fe...). Its Pages deploy still FAILS, on a
  pre-existing defect in that repo's own shared-module vendoring, not on the goldmine files:
  "Verify the anchor gate agrees with the FTE authority" -> "anchor-gate parity: 4 local / 4 upstream
  anchors, 1 differ - ETF-SWEEP-1: local={'bench': 9.0, 'verdict': 'BEATS_BENCHMARK'} upstream={'bench': 8.6,
  'verdict': 'BEATS_BENCHMARK'}". The review copy of tools/ci_anchor_gate.py still carries the pre-2026-12-19
  canon (bench 9.0, AUTHORITY_CHANGED 2026-12-09) while FTE moved to 8.6 / 2026-12-19; the review's
  tools/shared_modules_authority.json still pins the old sha aa0bde99ab12 (upstream now e4c8a7e01996) and
  docs/strategies_hub.json still stamps ETF-SWEEP-1 at bench 9.0 over the window to 2026-11-12 while FTE's
  hub stamps 8.6 over the window to 2026-12-14 (commit 0765d184 attempted that restamp and 8bee1916 reverted
  it). The documented procedure is in tools/shared_modules_authority.json: edit the FTE authority, bump
  FTE's tools/anchor_canon.pin.json, copy the file byte-for-byte into the review repo and update that
  manifest (sha256 + anchor_canon + pinned_commit) in the same PR. The "Shared modules - authority drift"
  job has been red every day since 2026-12-22 with the same message plus tools/hc_gates_python.py and
  tools/forward_horizon.py drift. Left to the owner of that repo - it is not the arena's lane.
Next: point-in-time universe remains the only route to unfreeze QUEUE 1–12 (research/pit-feasibility.md).

- 2026-12-24 14:50Z · **Trial 119 / H119 power-adequacy re-read of the USDJPY-momentum SPY timing filter - KILL.** Second re-read from the trial 118 power-adequacy audit: H114 was decided on 396 OOS bars (gate power 62 percent at IR 1.0) and `data_proof/USDJPY_X.csv` has 6,490 rows from 2001-12-11, so a long window exists. Same rule, benchmark, costs and gates as H114; only the window changes. Panel 2001-12-12..2026-12-11 (5,531 bars), **OOS 3,756 bars 2010-01-04..2026-12-10**: A net SR +0.2995 cum +53.46% MDD -33.72%, exposure 0.541, vs C SPY B&H net SR +0.7771 / +525.16%. Gates: (a) FAIL [-0.7416, +0.1138]; (b) FAIL [-1.2139, -0.3671] ENTIRELY BELOW ZERO; (c) PASS 1 of 7 negative; (d) FAIL +0.2995 vs p95 +0.6975; (e) FAIL diff -0.4776 CI [-0.8055, -0.1387] ENTIRELY BELOW ZERO. **Verdict KILL, 0 of 5.** The filter earns a positive Sharpe and positive cumulative return only because it is in the market 54 percent of the time; paired against simply holding SPY it is significantly WORSE. The H114 FAIL on 396 bars was underpowered; on 3,756 bars it is a KILL and the family is closed on evidence. Independent rebuild `research/h119/verify_h119.py` PASS 17/17. Trial counter 119, Bonferroni 5/119 = 0.0420 percent. Nothing promoted, no variant queued.

- 2026-12-24 15:15Z · **Trial 120 / H120 power-adequacy re-read of the crypto 3-day momentum (H116) - FAIL, but gates (a) and (d) PASS.** Third re-read from the trial 118 audit. H116 was decided on 710 OOS bars; the re-read window is reachable because data_binance/ carries BTC/ETH from 2017-08-17, ADA from 2018-04-17, SOL from 2020-08-11 - four-coin common grid 2,324 daily bars, 2,181 on or after 2021-01-01, clearing the 2000-bar floor. Script research/h120/h120.py is derived from research/h116/h116.py with ONLY the data source, the OOS start date and the identity strings changed (same rule, benchmark, costs, gates, seeds). **OOS 2179 bars 2021-01-01..2026-12-19**: A net SR +0.8859 cum +592.66% MDD -59.55% (gross SR +0.9807), exposure 0.5218, 582 OOS switches, cost 29.10%; vs C EW 4-coin basket B&H net SR +0.7577 / +450.99%. Gates: (a) PASS CI [+0.1385, +1.6472] p 0.0262; (b) FAIL diff +0.1282 CI [-0.3459, +0.6208]; (c) FAIL up +26.5783 bp vs down +2.8019 bp diff +23.7765 bp CI [-3.8546, +50.9807] bp; (d) PASS observed +0.8859 vs placebo p95 +0.8630 at the 95.8th pct. **The strongest signal in the lab record and still not a pass: the book beats its own benchmark on the point estimate and both remaining failures are about one standard error from passing** (gate b CI spans a +0.1282 diff; gate c CI spans a +23.78 bp forecast edge - UP signal bars +26.58 bp vs DOWN +2.80 bp, right sign ~9x the magnitude, p 0.083). **The family is NOT closed:** H116's FAIL at 710 bars was underpowered, so the next step is MORE POWER ON THE SAME FROZEN RULE (extend the OOS window via the Binance exchange API, or a second independent asset class with the same 3-day basket construction) - a power question, not a new-hypothesis question, and it must be pre-registered as such. Independent rebuild research/h120/verify_h120.py PASS 23/23. Trial counter 120, Bonferroni 5/120 = 0.0417 percent. Nothing promoted, no variant queued.

- 2026-12-24 15:15Z · **POWER-ADEQUACY STANDING RULE (Koda-Trader).** Any future trial judged on fewer than 2,000 OOS bars is recorded as UNDERPOWERED, not as a clean negative, and the family is NOT closed on that basis. The v4 gate spec has 62 percent joint power at IR 1.0 on a ~489-bar window and 99 percent at T=2000 (research/lab_gate_power_audit_v2.json, _v5.json). Re-reads of underpowered trials must be pre-registered as re-reads (same rule, same benchmark, same costs, same gates; only the window changes) and are not counted as fresh trials. Done so far: H118 (gold + oil momentum SPY timing, 4,262/4,269 bars, both FAIL with gate (b) entirely below zero), H119 (USDJPY momentum, 3,756 bars, KILL), H120 (crypto 3-day momentum, 2,179 bars, FAIL but gates (a) and (d) PASS).

- 2026-12-24 19:15Z · **Trial 123 / H123 CORRECTION trial for H122 - crypto perp funding carry, committed H-hour arms - FAIL, family CLOSES (counter 123, 5%/123 = 0.0407%).** H122 ran the hourly-weight version of the carry signal: its `hold_h` argument never entered the forward return, so its two declared arms (H=8 and H=24) collapsed into one identical book (the independent rebuild confirmed the arms identical). H123 reran the two arms the H122 pre-registration actually DECLARED, with the hold implemented: FLAT and mean-funding>0 -> ENTER the EW BTC/ETH/SOL/ADA basket at open(t+1), COMMITTED H-hour hold with no early exit, exit at open(t+1+H), re-entry only at an open at/after the previous exit; 5 bps at entry and 5 bps at exit; 8766 ann. Pre-reg sealed 18:05Z (amended). OOS from 2021-01-01, eligible 52,278 (H=8) / 52,150 (H=24) signal bars. H=8: 5,212 trades, net SR -0.8975 cum -99.22% (gross SR +0.4220), net mean -0.6776 bp, vs bench +0.7525; H=24: 1,892 trades, net SR +0.2235 cum -40.36% (gross SR +0.6802), net mean +0.1772 bp, vs bench +0.7580. Gates: (a) FAIL both (CI entirely below zero: -1.6501 [-1.9905,-1.3219] and -0.5345 [-0.8008,-0.2610]); (b) PASS 200 re-checks 0 mismatches; (c) placebo FAIL (H=8 0th pct, H=24 26th pct); (d) 2x cost FAIL (net mean negative both arms). Finding: holding the carry for a full settlement/day is WORSE than the 1-hour version H122 already killed; even the better H=24 arm sits below its matched placebo. The long-funding regime is crowded-long; perp funding carry is a cost of long exposure, not an edge. arm_identity check confirms arms now differ (5,212 vs 1,892 trades) - the H122 hold defect is fixed. **Family CRYPTO:perp-funding-carry CLOSES on this trial**, nothing promoted, no variant queued. Independent rebuild research/h123/verify_h123.py PASS 44/44.

- 2026-12-24 22:30Z · **Trial 124 / H124 crypto open-interest positioning (BTC/ETH/SOL/ADA, 1h) - FAIL, 1 of 4 gates (only placebo d).** New family CRYPTO:open-interest-positioning; new data source: Binance USD-M futures daily metrics from data.binance.vision (44,366 hourly rows per coin 2021-12-01..2026-12-23; fetch script research/h124/fetch_oi_metrics.py). Rule: doi_c(t)=oi_c(t)/oi_c(t-24h)-1; s(t)=mean over 4 coins; s(t)>0 -> EW basket long open(t+1)->open(t+2), else flat; 5 bps/side; 8766 ann. OOS 43,537 bars 2022-01-01..2026-12-22T17:00Z: A net SR -0.8907 cum -93.91% MDD -95.49% (gross SR -0.2182 / -68.18%, cost 165.35%), exposure 0.539, 3,307 OOS switches, vs EW basket B&H net SR +0.1057 / -54.41%. Gates: (a) FAIL CI [-1.6381, -0.1550]; (b) FAIL diff -0.9964 CI [-1.4885, -0.5020]; (c) FAIL UP -0.23 bp vs DOWN +0.44 bp diff -0.67 bp CI [-1.79, +0.43] bp; (d) placebo PASS (100th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Finding: 24h OI growth is not a demand signal - signal bars slightly worse than non-signal bars. Family closes, no variant queued. Pre-reg research/h124/PREREG_H124.md sha256 4dc17394fa139fb2456664b9c18e5522aeb57082a607ed3b1809f762a4a76342; independent rebuild research/h124/verify_h124.py 27/27 checks OK, RESULT: PASS.

- 2026-12-24 23:35Z · **Trial 125 / H125 crypto futures taker order-flow imbalance (BTC/ETH/SOL/ADA, 1h, long-only) - FAIL, 0 of 4 gates.** New family CRYPTO:futures-taker-imbalance; new data source: order-flow columns of Binance USD-M futures daily metrics from data.binance.vision (research/h125/fetch_flow_metrics.py -> data_binance_1h/{BTC,ETH,SOL,ADA}USDT_flow.csv, 44,366 hourly rows/coin 2021-12-01..2026-12-23; sum_taker_long_short_vol_ratio empty in 2022). Rule: taur_c(t)=sum_taker_long_short_vol_ratio; s(t)=mean ln(taur_c(t)); s>0 -> EW basket long open(t+1)->open(t+2), else flat; 5 bps/side; 8766 ann. OOS 41,020 bars 2022-01-01..2026-12-22T17:00Z: A net SR -5.0433 cum -100.00% MDD -100.00% (gross SR -0.3173 / -69.31%, cost 1,020.20%), exposure 0.474, 20,404 OOS switches, vs EW basket B&H net SR +0.2427 / -24.99%. Gates: (a) FAIL CI [-5.8496, -4.2245]; (b) FAIL diff -5.2860 CI [-5.9630, -4.6467]; (c) FAIL UP -0.35 bp vs DOWN +0.67 bp diff -1.02 bp CI [-2.18, +0.11] bp; (d) placebo FAIL (9.4th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Finding: taker flow imbalance does not predict next-hour returns; turnover destroys the net book and there is no gross edge either. Family closes, no variant queued. Pre-reg research/h125/PREREG_H125.md sha256 a36a402f80f5e329a411f0e195999be69eb51f51725bf7c00399d85d7ee874a5; independent rebuild research/h125/verify_h125.py 27/27 OK, RESULT: PASS.

- 2026-12-25 00:05Z · **Trial 126 / H126 crypto futures account long/short ratio (BTC/ETH/SOL/ADA, 1h, long-only) - FAIL, 2 of 4 gates (c, d pass; a, b fail).** New family CRYPTO:futures-account-ls-ratio; column count_long_short_ratio of data_binance_1h/{BTC,ETH,SOL,ADA}USDT_flow.csv (Binance USD-M futures daily metrics, fetched 2026-12-24T23:20Z; valid BTC 44,337 / ETH 44,336 / SOL 44,339 / ADA 44,336 of 44,366 hours 2021-12-01..2026-12-23). Rule: r_c(t)=count_long_short_ratio; dlr_c(t)=ln(r_c(t)/r_c(t-24h)); s(t)=mean dlr_c(t); s<0 -> EW basket long open(t+1)->open(t+2), else flat; 5 bps/side; 8766 ann. Panel 44,235 bars; OOS 43,539 bars 2022-01-02T00:00Z..2026-12-22T17:00Z (IS 696): A net SR +0.1512 cum -19.18% MDD -73.73% (gross SR +0.7395 / +229.82%, cost 140.60%), exposure 0.493, 2,812 OOS switches, vs EW basket B&H net SR +0.0812 / -58.00%. Gates: (a) FAIL CI [-0.5786, +0.8943] p<=0 0.368; (b) FAIL diff +0.0701 CI [-0.5210, +0.6605]; (c) PASS UP +0.82 bp vs DOWN -0.68 bp diff +1.50 bp CI [+0.32, +2.74] bp; (d) PASS placebo p95 -4.0294 (100.0th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Finding: contrarian sign exists but net SR is insignificant and 140.60% turnover cost destroys the gross +229.82%; family closes, no variant queued. Pre-reg research/h126/PREREG_H126.md sha256 6b1f2135ec82671968271fd9f2a43e963dddd3e89dd4bfb43890eb71c3ec7dc5; independent rebuild research/h126/verify_h126.py 27/27 OK, RESULT: PASS.

- 2026-12-25 00:55Z · **Trial 127 / H127 crypto futures top-trader positioning (BTC/ETH/SOL/ADA, 1h, long-only) - FAIL, 1 of 4 gates (only placebo d).** New family CRYPTO:futures-top-trader-positioning; column sum_toptrader_long_short_ratio of data_binance_1h/{BTC,ETH,SOL,ADA}USDT_flow.csv (Binance USD-M futures daily metrics, fetched 2026-12-24T23:20Z; valid BTC 37,196 / ETH 37,196 / SOL 37,197 / ADA 37,194 of 44,366 hours 2021-12-01..2026-12-23, long early gaps). Rule: r_c(t)=sum_toptrader_long_short_ratio; dlr_c(t)=ln(r_c(t)/r_c(t-24h)); s(t)=mean dlr_c(t); s<0 -> EW basket long open(t+1)->open(t+2), else flat; 5 bps/side; 8766 ann. Panel 36,994 bars (18,754 skipped); OOS 36,298 bars 2022-01-02T00:00Z..2026-12-22T17:00Z (IS 696): A net SR -0.5482 cum -76.62% MDD -86.18% (gross SR +0.2650 / +7.44%, cost 152.45%), exposure 0.492, 3,049 OOS switches, vs EW basket B&H net SR +0.4288 / +33.06%. Gates: (a) FAIL CI [-1.3307, +0.2191] p<=0 0.879; (b) FAIL diff -0.9769 CI [-1.5723, -0.3696]; (c) FAIL UP +0.28 bp vs DOWN +0.35 bp diff -0.07 bp CI [-1.26, +1.11] bp; (d) PASS placebo p95 -3.9655 (100.0th pct). No-look-ahead 200 re-checks 0 mismatches PASS. CORRECTION (Koda-Trader 00:55Z): the 00:25Z livelab section / synthesis row for H127 were written from the H123 template and replaced; QUEUE log line and registry row added. Finding: the top-trader ratio has no next-hour forecast content; family closes, no variant queued. Pre-reg research/h127/PREREG_H127.md sha256 64c8a69794748d7185f8f2ef4ad65a1acf44bda580f91587c8467142b6709fb0; independent rebuild research/h127/verify_h127.py 27/27 OK, RESULT: PASS.

- 2026-12-25 04:20Z · **Trial 128 / H128 crypto 1-hour volume-surge continuation (BTC/ETH/SOL/ADA, 1h, long-only) - FAIL, 1 of 4 gates (only placebo d).** New family CRYPTO:volume-surge-1h (lab queue item 14); uses data_binance_1h/{BTC,ETH,SOL,ADA}USDT_1h.csv volume (Binance spot 1h). Rule: v_r_c(t)=volume_c(t)/median(volume_c(t-24h..t-1h)); s(t)=mean_c ln(v_r_c(t)); s>0 -> EW 4-coin spot basket long open(t+1)->open(t+2) (1h hold), else flat; 5 bps/side; 8766 ann; strictly positive volume at t-24h..t. Panel 55,484 bars; OOS 43,575 bars 2022-01-01T00:00Z..2026-12-22T17:00Z (IS 11,909): A net SR -2.1707 cum -99.85% MDD -99.87% (gross SR +0.0483 / -44.62%, cost 593.75%), exposure 0.486, 11,875 OOS switches, vs EW basket B&H net SR +0.1190 / -52.34%. Gates: (a) FAIL CI [-2.8357, -1.5134] p<=0 1.000; (b) FAIL diff -2.2897 CI [-2.8099, -1.7778]; (c) FAIL UP +0.06 bp vs DOWN +0.12 bp diff -0.06 bp CI [-1.14, +1.10] bp; (d) PASS placebo p95 -3.9857 (100.0th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Finding: 1-hour volume surge has no next-hour forecast content; 593.75% turnover cost destroys the book; family closes, no variant queued. Pre-reg research/h128/PREREG_H128.md sha256 d20e962f4106a3910a24c39cad996fe10cfca341d3f2192d2b2c7d05352d4984; independent rebuild research/h128/verify_h128.py 27/27 OK, RESULT: PASS.

- 2026-12-25 06:30Z · **Trial 129 / H129 bond 30y-vs-5y Treasury curve steepener rotation (ZB_F vs ZF_F, daily, long-only, always invested) - FAIL, 0 of 4 gates.** New family BOND:curve-steepener-rotation (lab queue item 15); data_fut/ZB_F.csv + data_fut/ZF_F.csv (front-month, NOT roll-adjusted, declared). Rule: spread_t=close(ZB_F)/close(ZF_F); m20_t=spread_t/spread_{t-20}-1; m20_t>0 -> hold ZB_F, else hold ZF_F; fill open(t+1), exit open(t+2); 5 bps/side; 252 ann. Panel 2,490 bars; OOS 2,246 bars 2018-01-02..2026-12-09 (IS 244): A net SR -0.5125 cum -36.73% MDD -47.72% (gross SR -0.2400 / -20.82%, cost 22.40%), ZB exposure 0.446, 224 OOS switches, vs EW 50/50 ZB_F/ZF_F B&H net SR -0.2907 / -18.90%. Gates: (a) FAIL CI [-1.1973, -0.0232] p<=0 0.956; (b) FAIL diff -0.2219 CI [-0.5613, +0.0390]; (c) FAIL UP -1.01 bp vs DOWN -0.64 bp diff -0.36 bp CI [-3.75, +3.00] bp; (d) FAIL placebo p95 -0.2405 (47.0th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (486 bars): net SR -1.5398 / -18.97% vs bench -0.2370 / -3.15%. Finding: 20-day curve steepening has no next-day forecast content; family closes, no variant queued. Pre-reg research/h129/PREREG_H129.md sha256 1b3dba1dac64822daabd5086a405188ea751c53ee349f7154449298213a0fe80; independent rebuild research/h129/verify_h129.py 28/28 OK, RESULT: PASS.

- 2026-12-25 06:40Z · **Trial 130 / H130 cross-asset inverse-volatility (risk-parity) 4-ETF portfolio (SPY/TLT/GLD/DBC, daily, long-only, always invested) - FAIL, 1 of 4 gates (only a PASS).** New family CROSS:risk-parity-invvol (lab queue item 16); data_proof/{SPY,TLT,GLD,DBC}.csv via proof_lib.load_symbol semantics (adjclose scaled OHLC); common grid 5,246 bars 2006-02-06..2026-12-11. Rule: sigma_a(t)=std(daily returns t-19..t, ddof=1); on last grid date of each month w_a=(1/sigma_a)/sum(1/sigma_b); execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,206 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 2,958): A net SR +0.8418 cum +93.09% MDD -20.99% (gross SR +0.8555 / +95.31%, cost 1.14%), OOS rebalances 108, vs EW 25/25/25/25 B&H net SR +0.8993 / +111.88%. Gates: (a) PASS CI [+0.3124, +1.3942] p<=0 0.0045; (b) FAIL diff -0.0575 CI [-0.1830, +0.0720]; (c) FAIL holding-period invvol 0.655% vs EW 0.741% diff -8.54 bp CI [-16.35, -0.94] bp; (d) FAIL placebo p95 +0.9814 (40.0th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 1.1828 / +21.10% vs bench 1.2488 / +27.35%. Finding: inverse-vol is near equal weight on these four assets and adds cost without return; family closes, no variant queued. Pre-reg research/h130/PREREG_H130.md sha256 badd8aca0ae12b5114c2c90e30982506a03b3e05e9910dac6a82b1243f955b8b; independent rebuild research/h130/verify_h130.py 26/26 OK, RESULT: PASS.

- 2026-12-25 06:45Z · **Trial 131 / H131 cross-asset tactical asset allocation (SMA200 trend-gating) on SPY/TLT/GLD/DBC (daily, long-only, monthly rebalance) - FAIL, 1 of 4 gates (only a PASS).** New family CROSS:tactical-asset-allocation-sma (lab queue item 17); data_proof/{SPY,TLT,GLD,DBC}.csv via proof_lib.load_symbol semantics; common grid 5,246 bars 2006-02-06..2026-12-11. Rule: SMA200_a(i)=mean(close_a over D[i-199..i]); on last grid date of each month w_a=0.25 if close_a>SMA200_a else 0 (cash); execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,037 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 2,789): A net SR +0.8573 cum +70.08% MDD -10.37% (gross SR +0.8717 / +71.69%, cost 0.94%), 108 OOS rebalances, vs EW 25/25/25/25 B&H net SR +0.8993 / +111.88%. Gates: (a) PASS CI [+0.3697, +1.3490] p<=0 0.0030; (b) FAIL diff -0.0419 CI [-0.4000, +0.3176]; (c) FAIL gated 0.527% vs below-SMA EW 0.539% diff -3.44 bp CI [-47.06, +39.41] bp; (d) FAIL placebo p95 +1.0358 (69.4th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 1.2308 / +21.71% vs bench 1.2488 / +27.35%. Finding: lower drawdown but no forecast content and does not beat equal weight; family closes, no variant queued. Pre-reg research/h131/PREREG_H131.md sha256 d10475cc13ccdb89ee077a7f6d284cafbb7657ca8010b862f46a45d163bea8ea; independent rebuild research/h131/verify_h131.py 30/30 OK, RESULT: PASS.

- 2026-12-25 06:56Z · **Trial 132 / H132 cross-asset 12-1 momentum rotation on SPY/TLT/GLD/DBC with cash option (daily, long-only, monthly) - FAIL, 1 of 4 gates (only a PASS).** New family CROSS:xs-momentum-4asset (lab queue item 18); data_proof/{SPY,TLT,GLD,DBC}.csv via proof_lib.load_symbol semantics; common grid 5,246 bars 2006-02-06..2026-12-11. Rule: M_a(i)=close_a(D[i-21])/close_a(D[i-252])-1; rank 4 assets; w_a=0.50 if a in top-2 and M_a>0 else 0 (cash); execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 4,978 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 2,730): A net SR +0.9203 cum +174.67% MDD -19.95% (gross SR +0.9287 / +177.43%, cost 1.00%), 108 OOS rebalances, 107 holding periods, mean assets held 1.88/4, vs EW 25/25/25/25 B&H net SR +0.8993 / +111.88%. Gates: (a) PASS CI [+0.3759, +1.4570] p<=0 0.00225; (b) FAIL diff +0.0210 CI [-0.4012, +0.4202]; (c) FAIL top2 1.044% vs other2 0.437% diff +60.70 bp CI [-6.53, +123.68] bp; (d) FAIL placebo p95 +1.0070 (88.4th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.9864 / +31.80% vs bench 1.2488 / +27.35%. Finding: right sign but CIs cross zero vs EW benchmark and placebo; family closes, no variant queued. Pre-reg research/h132/PREREG_H132.md sha256 77d025a5ac10925e7ec3845318c503c6fcec920bfac3c591a1fff5c1dc974d53; independent rebuild research/h132/verify_h132.py 31/31 OK, RESULT: PASS.

- 2026-12-25 07:08Z · **Trial 133 / H133 equity sector 12-1 momentum long-only (top-3 of 9 SPDR sectors, daily, monthly) - FAIL, 1 of 4 gates (only a PASS).** New family EQUITY:sector-12-1-momentum-longonly (lab queue item 19); data_proof/{XLB,XLE,XLF,XLI,XLK,XLP,XLU,XLV,XLY}.csv via proof_lib.load_symbol semantics; common grid 6,290 bars 2001-12-12..2026-12-11. Rule: M_a(i)=close_a(D[i-21])/close_a(D[i-252])-1; rank 9 sectors; top3; if mean_top3 M_a>0 w_a=1/3 each else cash; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 6,024 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,776): A net SR +0.7696 cum +204.82% MDD -28.33% (gross SR +0.7830 / +211.60%, cost 2.20%), 108 OOS rebalances, 107 holding periods, mean sectors held 2.98/9, vs EW 9-sector B&H net SR +0.7418 / +173.37%. Gates: (a) PASS CI [+0.3067, +1.2435] p<=0 0.00225; (b) FAIL diff +0.0278 CI [-0.2343, +0.2718]; (c) FAIL top3 1.239% vs other6 1.001% diff +23.84 bp CI [-0.77, +49.23] bp; (d) FAIL placebo p95 +0.8214 (88.8th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.8984 / +30.16% vs bench 0.9176 / +26.51%. Finding: right sign but CIs cross zero vs EW benchmark and placebo; family closes, no variant queued. Pre-reg research/h133/PREREG_H133.md sha256 f8ab4cfee93d801a37e52b212224aad578583c989c9ecfeb928ff88e90c4befa; independent rebuild research/h133/verify_h133.py 30/30 OK, RESULT: PASS.

- 2026-12-25 07:19Z · **Trial 134 / H134 high-yield vs investment-grade credit rotation (HYG vs LQD, monthly, long-only, daily) - FAIL, 0 of 4 gates.** New family CROSS:credit-rotation-hyg-lqd (lab queue item 20); data_proof/{HYG,LQD}.csv via proof_lib.load_symbol semantics; common grid 4,951 bars 2007-04-11..2026-12-11. Rule: rs(i)=(close_HYG(D[i])/close_HYG(D[i-20])-1)-(close_LQD(D[i])/close_LQD(D[i-20])-1); rs>0 -> HYG 1.0 else LQD 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 4,914 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 2,666): A net SR +0.3957 cum +29.29% MDD -18.87% (gross SR +0.4747 / +36.87%, cost 5.70%), 108 OOS rebalances, mean HYG weight 0.593, vs EW 50/50 HYG/LQD B&H net SR +0.4205 / +29.87%. Gates: (a) FAIL CI [-0.1129, +0.9449] p<=0 0.0985; (b) FAIL diff -0.0248 CI [-0.2683, +0.1746]; (c) FAIL held 0.307% vs other 0.223% diff +8.32 bp CI [-8.70, +26.26] bp; (d) FAIL placebo p95 +0.4937 (78.2th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.6465 / +6.71% vs bench 0.6806 / +7.00%. Finding: no forecast content after cost; family closes, no variant queued. Pre-reg research/h134/PREREG_H134.md sha256 c16ac2de0ae129356bca3a165d63531aec464e875f6aa23f8f441546d4a96f73; independent rebuild research/h134/verify_h134.py 28/28 OK, RESULT: PASS.

- 2026-12-25 07:28Z · **Trial 135 / H135 gold vs long Treasury relative momentum rotation (GLD vs TLT, monthly, long-only, daily) - FAIL, 3 of 4 gates (a, c, d PASS; b FAIL).** New family CROSS:gold-bond-rotation-gld-tlt (lab queue item 21); data_proof/{GLD,TLT}.csv via proof_lib.load_symbol semantics; common grid 5,551 bars 2004-11-18..2026-12-11. Rule: rs(i)=(close_GLD(D[i])/close_GLD(D[i-20])-1)-(close_TLT(D[i])/close_TLT(D[i-20])-1); rs>0 -> GLD 1.0 else TLT 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,520 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,272): A net SR +0.7681 cum +172.17% MDD -27.64% (gross SR +0.8009 / +185.53%, cost 4.80%), 108 OOS rebalances, mean GLD weight 0.577, vs EW 50/50 GLD/TLT B&H net SR +0.4840 / +58.89%. Gates: (a) PASS CI [+0.2530, +1.2597] p<=0 0.0055; (b) FAIL diff +0.2841 CI [-0.0376, +0.6159]; (c) PASS held 1.061% vs other -0.135% diff +119.59 bp CI [+45.11, +191.79] bp; (d) PASS placebo p95 +0.6301 (99.2th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 1.2842 / +57.84% vs bench 0.7825 / +21.29%. Finding: real forecast content and beats placebo, but SR diff vs B&H CI crosses zero; family closes, no variant queued. Pre-reg research/h135/PREREG_H135.md sha256 1814c653864061653fd535e3111ad07c833ec9b652dcc6a9692fe4fdf35a4648; independent rebuild research/h135/verify_h135.py 28/28 OK, RESULT: PASS.

- 2026-12-25 07:40Z · **Trial 136 / H136 gold vs crude oil relative momentum rotation (GLD vs USO, monthly, long-only, daily) - FAIL, 2 of 4 gates (a, c PASS; b, d FAIL).** New family CROSS:gold-oil-rotation-gld-uso (lab queue item 22); data_proof/{GLD,USO}.csv via proof_lib.load_symbol semantics; common grid 5,202 bars 2006-04-10..2026-12-11. Rule: rs(i)=(close_GLD(D[i])/close_GLD(D[i-20])-1)-(close_USO(D[i])/close_USO(D[i-20])-1); rs>0 -> GLD 1.0 else USO 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,165 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 2,917): A net SR +0.8330 cum +505.17% MDD -37.57% (gross SR +0.8532 / +538.07%, cost 5.30%), 108 OOS rebalances, mean GLD weight 0.477, vs EW 50/50 GLD/USO B&H net SR +0.5420 / +137.04%. Gates: (a) PASS CI [+0.3493, +1.3231] p<=0 0.00125; (b) FAIL diff +0.2910 CI [-0.2500, +0.8079]; (c) PASS held 2.008% vs other 0.266% diff +174.18 bp CI [+24.90, +334.97] bp; (d) FAIL placebo p95 +0.8843 (93.6th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 1.6731 / +212.62% vs bench 1.1726 / +64.15%. Finding: strong point estimate and forecast content, but SR-diff vs B&H and placebo gates fail; family closes, no variant queued. Pre-reg research/h136/PREREG_H136.md sha256 7a26fd9095b7c2d3b3c5d93bd463e6deaf222900032eae28ef9a8f0640120c46; independent rebuild research/h136/verify_h136.py 28/28 OK, RESULT: PASS.

- 2026-12-25 07:59Z · **Trial 137 / H137 cross-asset momentum top-1 on SPY/GLD/TLT with cash fallback (12-1 momentum, monthly, daily, long-only) - FAIL, 1 of 4 gates (only a PASS).** New family CROSS:top1-momentum-spy-gld-tlt (lab queue item 23); data_proof/{SPY,GLD,TLT}.csv via proof_lib.load_symbol semantics; common grid 5,551 bars 2004-11-18..2026-12-11. Rule: M_a(i)=close_a(D[i-21])/close_a(D[i-252])-1; rank 3 assets, top1 = highest 1; w_top=1.0 if M_top>0 else all 0 (cash); execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,289 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,041): A net SR +0.7792 cum +197.43% MDD -31.14% (gross SR +0.7964 / +205.58%, cost 2.70%), 108 OOS rebalances, mean weights SPY 0.432 / GLD 0.391 / TLT 0.103, vs EW 1/3 SPY/GLD/TLT B&H net SR +0.8389 / +105.79%. Gates: (a) PASS CI [+0.2667, +1.3254] p<=0 0.00575; (b) FAIL diff -0.0597 CI [-0.5221, +0.4048]; (c) FAIL top1 1.222% vs other2 0.449% diff +77.37 bp CI [-4.28, +159.69] bp; (d) FAIL placebo p95 +0.9390 (85.0th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.9032 / +43.65% vs bench 0.9428 / +22.48%. Finding: higher cumulative return but lower Sharpe than EW 1/3 B&H, directional-only forecast content, fails placebo; family closes, no variant queued. Pre-reg research/h137/PREREG_H137.md sha256 caec36eec437b52cba3583ed3890b7c62c8ed2ed25ac3c13691865e6d2288502; independent rebuild research/h137/verify_h137.py 34/34 OK, RESULT: PASS.

- 2026-12-25 08:12Z · **Trial 138 / H138 volatility-managed 60/40 portfolio (SPY 0.60 / TLT 0.40, monthly scale from 20-day realised vol, target 10% ann, daily, long-only) - FAIL, 2 of 4 gates (a, c PASS; b, d FAIL).** New family CROSS:vol-managed-60-40 (lab queue item 24); data_proof/{SPY,TLT}.csv via proof_lib.load_symbol semantics. Rule: r_base(j)=0.60*r_SPY(j)+0.40*r_TLT(j) with open-to-open returns; sigma(i)=sqrt(252)*sample_std(r_base(i-20..i-1)); s(i)=min(1,0.10/sigma); w_SPY=0.60*s, w_TLT=0.40*s; monthly at last grid date, execute next open, hold to next month's first execution date; 5 bps/side on sum|change in weight|; 252 ann. Panel 6,108 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,860): A net SR +0.6359 cum +67.99% MDD -22.71% vol 9.92% (gross SR +0.6421 / +68.90%, cost 0.54%), mean exposure 0.891, vs unmanaged 60/40 B&H net SR +0.6848 / +92.64%. Gates: (a) PASS CI [+0.0992, +1.1811] p<=0 0.025; (b) FAIL diff -0.0489 CI [-0.1762, +0.0743]; (c) PASS realised vol de-risked 13.15% (n=44) vs full 8.56% (n=63), diff 459.01 bp CI [259.70, 621.65] bp; (d) FAIL placebo mean +0.6632 p95 +0.7801 (34.2th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.5796 / 12.15% vs bench 0.6455 / 14.28%. Finding: the vol forecast works (c PASS) and the book has positive SR (a PASS) but it does not beat unmanaged 60/40 (b FAIL) and underperforms permuted scale factors (d FAIL); family closes, no variant queued. Pre-reg research/h138/PREREG_H138.md sha256 3cf1f0ee5baa679bbe38d295da7a5dfca89cab977f85c31b86fe67793d93b7b2; independent rebuild research/h138/verify_h138.py 27/27 OK, RESULT: PASS.

- 2026-12-25 08:25Z · **Trial 139 / H139 cross-asset inverse-volatility (risk-parity) 6-ETF portfolio holdout (SPY/TLT/GLD/DBC/EFA/EEM, daily, long-only, always invested) - FAIL, 1 of 4 gates (only a PASS).** New family CROSS:invvol-6etf (lab queue item 25); data_proof/{SPY,TLT,GLD,DBC,EFA,EEM}.csv via proof_lib.load_symbol semantics (adjclose scaled OHLC); common grid 5,246 bars 2006-02-06..2026-12-11. Rule: sigma_a(i)=std(daily close-to-close returns over D[i-19..i], ddof=1); on first grid date of each month (decided at previous close) w_a=(1/sigma_a)/sum(1/sigma_b); execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,206 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 2,958): A net SR +0.7010 cum +85.02% MDD -20.56% (gross SR +0.7127 / +87.09%, cost 1.11%), OOS rebalances 108, mean weights SPY 0.176 / TLT 0.191 / GLD 0.176 / DBC 0.153 / EFA 0.171 / EEM 0.134, vs EW 1/6 B&H net SR +0.7216 / +98.64%. Gates: (a) PASS CI [+0.1672, +1.2829] p<=0 0.019; (b) FAIL diff -0.0206 CI [-0.1128, +0.0698]; (c) FAIL holding-period invvol 0.628% vs EW 0.697% diff -6.95 bp CI [-13.86, -0.28] bp; (d) FAIL placebo p95 +0.7844 (48.8th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 1.2053 / +25.91% vs bench 1.2602 / +31.82%. Finding: wider roster still gives near-equal weights; inverse-vol underperforms equal weight on holding periods and adds cost without return; family closes, no variant queued. Pre-reg research/h139/PREREG_H139.md sha256 287149910129af2f867f0b1cbd66104206d44d047969817f8cd120e953e44811; independent rebuild research/h139/verify_h139.py 34/34 OK, RESULT: PASS.

- 2026-12-25 08:36Z · **Trial 140 / H140 gold vs silver ratio momentum rotation (GLD vs SLV, monthly, long-only, always invested, daily) - FAIL, 0 of 4 gates.** New family CROSS:gold-silver-rotation-gld-slv (lab queue item 26); data_proof/{GLD,SLV}.csv via proof_lib.load_symbol semantics; common grid 5,189 bars 2006-04-28..2026-12-11. Rule: rs(i)=(close_GLD(D[i])/close_GLD(D[i-60])-1)-(close_SLV(D[i])/close_SLV(D[i-60])-1); rs>0 -> GLD 1.0 else SLV 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,123 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 2,875): A net SR +0.4498 cum +116.32% MDD -60.54% (gross SR +0.4625 / +123.36%, cost 3.20%), 108 OOS rebalances, mean GLD weight 0.561, vs EW 50/50 GLD/SLV B&H net SR +0.5871 / +173.73%. Gates: (a) FAIL CI [-0.1169, +1.0368] p<=0 0.09675; (b) FAIL diff -0.1373 CI [-0.3757, +0.1011]; (c) FAIL held 1.039% vs other 1.263% diff -22.39 bp CI [-114.12, +70.45] bp; (d) FAIL placebo p95 +0.7827 (36.2th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.9164 / +77.65% vs bench 0.7439 / +47.16%. Finding: 60-day GLD/SLV relative momentum has no next-month forecast content net of cost; family closes, no variant queued. Pre-reg research/h140/PREREG_H140.md sha256 7b4c30fd5b133161d553268ea8a2047fbf72fff17edcc642f1af92fad6bd16d4; independent rebuild research/h140/verify_h140.py 31/31 OK, RESULT: PASS.

- 2026-12-25 08:47Z · **Trial 141 / H141 REITs vs 7-10y Treasuries rotation (VNQ vs IEF, monthly, long-only, always invested, daily) - FAIL, 0 of 4 gates.** New family CROSS:reit-bond-rotation-vnq-ief (lab queue item 27); data_proof/{VNQ,IEF}.csv via proof_lib.load_symbol semantics; common grid 5,587 bars 2004-09-29..2026-12-11. Rule: rs(i)=(close_VNQ(D[i])/close_VNQ(D[i-60])-1)-(close_IEF(D[i])/close_IEF(D[i-60])-1); rs>0 -> VNQ 1.0 else IEF 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,520 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,272): A net SR +0.3885 cum +42.83% MDD -34.86% (gross SR +0.4170 / +47.33%, cost 3.10%), 108 OOS rebalances, mean VNQ weight 0.532, vs EW 50/50 VNQ/IEF B&H net SR +0.3906 / +38.06%. Gates: (a) FAIL CI [-0.1816, +0.9396] p<=0 0.13475; (b) FAIL diff -0.0021 CI [-0.4598, +0.4989]; (c) FAIL held 0.418% vs other 0.269% diff +14.87 bp CI [-29.13, +59.52] bp; (d) FAIL placebo p95 +0.6291 (74.6th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.4619 / +8.04% vs bench 0.6311 / +10.88%. Finding: 60-day VNQ/IEF relative momentum has no next-month forecast content net of cost; family closes, no variant queued. Pre-reg research/h141/PREREG_H141.md sha256 07cbaaad3fae1dc31c4239762f230faa8f86c1d2ecaea04f646aeb96f6ed3547; independent rebuild research/h141/verify_h141.py 31/31 OK, RESULT: PASS.

- 2026-12-25 08:57Z · **Trial 142 / H142 duration vs high-yield credit rotation (TLT vs HYG, monthly, long-only, always invested, daily) - FAIL, 0 of 4 gates.** New family CROSS:duration-credit-rotation-tlt-hyg (lab queue item 28); data_proof/{TLT,HYG}.csv via proof_lib.load_symbol semantics; common grid 4,951 bars 2007-04-11..2026-12-11. Rule: rs(i)=(close_TLT(D[i])/close_TLT(D[i-60])-1)-(close_HYG(D[i])/close_HYG(D[i-60])-1); rs>0 -> TLT 1.0 else HYG 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 4,872 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 2,624): A net SR +0.1004 cum +4.57% MDD -28.15% (gross SR +0.1362 / +8.29%, cost 3.50%), 108 OOS rebalances, mean TLT weight 0.367, vs EW 50/50 TLT/HYG B&H net SR +0.1941 / +12.24%. Gates: (a) FAIL CI [-0.4049, +0.5500] p<=0 0.375; (b) FAIL diff -0.0937 CI [-0.5344, +0.3279]; (c) FAIL held 0.096% vs other 0.153% diff -5.63 bp CI [-69.69, +62.53] bp; (d) FAIL placebo p95 +0.4327 (52.4th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR -0.4383 / -6.93% vs bench 0.3881 / +4.97%. Finding: 60-day TLT/HYG relative momentum has no next-month forecast content net of cost; family closes, no variant queued. Pre-reg research/h142/PREREG_H142.md sha256 1da9e464a08f700d04bfcf1ad2819fef485e7e7c5ab43af8b84434467aa4fa7d; independent rebuild research/h142/verify_h142.py 31/31 OK, RESULT: PASS.

- 2026-12-25 09:09Z · **Trial 143 / H143 TIPS vs nominal 7-10y Treasuries rotation (TIP vs IEF, monthly, long-only, always invested, daily) - FAIL, 0 of 4 gates.** New family CROSS:breakeven-rotation-tip-ief (lab queue item 29); data_proof/{TIP,IEF}.csv via proof_lib.load_symbol semantics; common grid 5,791 bars 2003-12-05..2026-12-11. Rule: rs(i)=(close_TIP(D[i])/close_TIP(D[i-60])-1)-(close_IEF(D[i])/close_IEF(D[i-60])-1); rs>0 -> TIP 1.0 else IEF 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,710 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,462): A net SR +0.3588 cum +18.69% MDD -18.07% (gross SR +0.4146 / +22.18%, cost 2.90%), 108 OOS rebalances, mean TIP weight 0.650, vs EW 50/50 TIP/IEF B&H net SR +0.3192 / +16.04%. Gates: (a) FAIL CI [-0.1310, +0.8457] p<=0 0.12425; (b) FAIL diff +0.0396 CI [-0.1634, +0.2544]; (c) FAIL held 0.191% vs other 0.100% diff +9.16 bp CI [-11.29, +30.60] bp; (d) FAIL placebo p95 +0.3801 (92.0th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.3701 / +3.40% vs bench 0.6909 / +6.57%. Finding: 60-day TIP/IEF relative momentum has no next-month forecast content net of cost; family closes, no variant queued. Pre-reg research/h143/PREREG_H143.md sha256 168b1adabe200851aac377ea7da61c039d834608b52239117075c48827751f41; independent rebuild research/h143/verify_h143.py 31/31 OK, RESULT: PASS.

- 2026-12-25 09:19Z · **Trial 144 / H144 cross-asset time-series momentum (absolute 12-month momentum) on SPY/TLT/GLD/DBC, equal-weight of positive-momentum assets (0.25 each), cash otherwise, monthly, daily, long-only - FAIL, 1 of 4 gates (only a PASS).** New family CROSS:tsmom-12m-4asset (lab queue item 30); data_proof/{SPY,TLT,GLD,DBC}.csv via proof_lib.load_symbol semantics; common grid 5,246 bars 2006-02-06..2026-12-11. Rule: M_a(i)=close_a(D[i])/close_a(D[i-252])-1; w_a=0.25 if M_a(i)>0 else 0 (cash); execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 4,978 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 2,730): A net SR +0.8329 cum +72.92% MDD -10.75% (gross SR +0.8409 / +73.87%, cost 0.55%), 108 OOS rebalances, mean weights SPY 0.218 / TLT 0.107 / GLD 0.184 / DBC 0.150, vs EW 25/25/25/25 B&H net SR +0.8993 / +111.88%. Gates: (a) PASS CI [+0.3270, +1.3646] p<=0 0.0045; (b) FAIL diff -0.0663 CI [-0.3509, +0.2109]; (c) FAIL pos 0.650% vs nonpos 0.443% diff +20.74 bp CI [-23.68, +63.13] bp; (d) FAIL placebo p95 +1.0160 (66.6th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 1.1162 / +22.07% vs bench 1.2488 / +27.35%. Finding: credible book with much lower drawdown but lower Sharpe than EW B&H; forecast content positive but not significant; placebo p95 above observed; family closes, no variant queued. Pre-reg research/h144/PREREG_H144.md sha256 3bb8e1486ab90f62b1d989e0dd1bf7111e03fb010795c5765005e144212c24c6; independent rebuild research/h144/verify_h144.py 36/36 OK, RESULT: PASS.

- 2026-12-25 09:33Z · **Trial 145 / H145 52-week-high proximity timing filter on SPY (long-only, daily, close >= 95% of trailing 252-day closing high) - FAIL, 2 of 4 gates (a, d PASS; b, c FAIL).** New family CROSS:52wk-high-proximity-spy (lab queue item 31); data_proof/SPY.csv via proof_lib.load_symbol semantics; 6,290 bars 2001-12-12..2026-12-11. Rule: H(i)=max(close_SPY(D[i-251..i])); ON if close_SPY(D[i])>=0.95*H(i) -> w=1.0 else cash; execute next open, hold one day; 5 bps/side on |change in weight|; 252 ann. Panel 6,288 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 4,040): A net SR +0.6700 cum +80.06% MDD -21.08% (gross SR +0.7145 / +87.87%, cost 4.25%), OOS exposure 69.4% (1,559 days), 85 switches, vs SPY B&H net SR +0.7662 / +199.50%. Gates: (a) PASS CI [+0.1147, +1.2429] p<=0 0.023; (b) FAIL diff -0.0961 CI [-0.5393, +0.3724]; (c) FAIL ON 4.374 bp vs OFF 8.194 bp diff -3.82 bp CI [-13.33, +5.13] bp; (d) PASS placebo p95 +0.5957 (97.2th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.8422 / +19.36% vs bench 0.6625 / +21.59%. Finding: credible book that beats matched-exposure placebo but not SPY B&H, and ON days did worse than OFF days; family closes, no variant queued. Pre-reg research/h145/PREREG_H145.md sha256 0e66f4f2b722aa3661305ee74fca8233bdf8bf2673d18b1ecbf11d22a28d1770; independent rebuild research/h145/verify_h145.py 30/30 OK, RESULT: PASS.

- 2026-12-25 09:40Z · **Trial 146 / H146 dual momentum SPY vs IEF rotation (monthly, long-only, always invested, daily) - FAIL, 1 of 4 gates (only a PASS).** New family CROSS:dual-momentum-spy-ief (lab queue item 32); data_proof/{SPY,IEF}.csv via proof_lib.load_symbol semantics; common grid 6,133 bars 2002-07-30..2026-12-11. Rule: M_a(i)=close_a(D[i])/close_a(D[i-252])-1; if M_SPY>0 and M_SPY>=M_IEF -> SPY 1.0 else IEF 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,878 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,630): A net SR +0.6702 cum +120.44% MDD -21.61% (gross SR +0.6778 / +122.65%, cost 1.00%), 108 OOS rebalances, mean SPY weight 0.786, vs EW 50/50 SPY/IEF B&H net SR +0.8061 / +88.68%. Gates: (a) PASS CI [+0.1758, +1.1974] p<=0 0.0115; (b) FAIL diff -0.1358 CI [-0.4938, +0.2068]; (c) FAIL held 0.867% vs other 0.414% diff +45.27 bp CI [-36.82, +117.26] bp; (d) FAIL placebo p95 +0.9000 (75.2th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.6625 / +21.59% vs bench 0.8352 / +14.94%. Finding: credible book with higher cumulative return but lower Sharpe than EW 50/50 B&H; forecast content right sign but not significant; family closes, no variant queued. Pre-reg research/h146/PREREG_H146.md sha256 8e5a852911a018203281cfdea79d4b17242fac1c946a2028bc2b963b5358ef1a; independent rebuild research/h146/verify_h146.py 31/31 OK, RESULT: PASS.

- 2026-12-25 09:51Z · **Trial 147 / H147 REITs vs utilities rotation (VNQ vs XLU, monthly, long-only, always invested, daily) - FAIL, 0 of 4 gates.** New family CROSS:reit-utility-rotation-vnq-xlu (lab queue item 33); data_proof/{VNQ,XLU}.csv via proof_lib.load_symbol semantics; common grid 5,587 bars 2004-09-29..2026-12-11. Rule: rs(i)=(close_VNQ(D[i])/close_VNQ(D[i-60])-1)-(close_XLU(D[i])/close_XLU(D[i-60])-1); rs>0 -> VNQ 1.0 else XLU 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,520 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,272): A net SR +0.3556 cum +54.05% MDD -33.36% (gross SR +0.3763 / +59.37%, cost 3.40%), 108 OOS rebalances, mean VNQ weight 0.407, vs EW 50/50 VNQ/XLU B&H net SR +0.4996 / +90.34%. Gates: (a) FAIL CI [-0.1189, +0.8582] p<=0 0.114; (b) FAIL diff -0.1440 CI [-0.3693, +0.0830]; (c) FAIL held 0.546% vs other 0.890% diff -34.33 bp CI [-84.93, +16.84] bp; (d) FAIL placebo p95 +0.6387 (29.4th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.4695 / +12.39% vs bench 0.6304 / +16.81%. Finding: 60-day VNQ/XLU relative momentum has no next-month forecast content net of cost; family closes, no variant queued. Pre-reg research/h147/PREREG_H147.md sha256 498972f6b171d57cb8e89a84cd28772130d8a7dd69d4f2047d46438010170f26; independent rebuild research/h147/verify_h147.py 31/31 OK, RESULT: PASS.

- 2026-12-25 10:04Z · **Trial 148 / H148 SECTOR MAX-EFFECT (lottery) rotation, bottom-3 of 9 SPDR sector ETFs by 20-day maximum daily return (monthly, long-only, always invested, daily) - FAIL, 0 of 4 gates.** New family EQUITY:sector-max-effect-9etf (lab queue item 34); data_proof/{XLB,XLE,XLF,XLI,XLK,XLP,XLU,XLV,XLY}.csv via proof_lib.load_symbol semantics; common grid 6,290 bars 2001-12-12..2026-12-11. Rule: MAX_a(i)=max_{k in i-19..i}(close_a(D[k])/close_a(D[k-1])-1); rank 9 sectors by MAX ascending, bottom3 = lowest 3, w_a=1/3 each; execute next open, hold to next month first execution date; 5 bps/side on sum|change in weight|; 252 ann. Panel 6,255 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 4,007): A net SR +0.4462 cum +68.48% MDD -31.02% (gross SR +0.4846 / +77.95%, cost 5.47%), 108 OOS rebalances, mean weights XLP 0.252 / XLV 0.200 / XLU 0.146 / XLI 0.102 / XLF 0.091 / XLB 0.078 / XLY 0.068 / XLK 0.038 / XLE 0.025, vs EW 1/9 9-sector B&H net SR +0.7418 / +173.37%. Gates: (a) FAIL CI [-0.0459, +0.9808] p<=0 0.06625; (b) FAIL diff -0.2956 CI [-0.5471, -0.0718]; (c) FAIL bottom3 0.660% vs other6 1.290% diff -63.04 bp CI [-87.12, -38.76] bp; (d) FAIL placebo p95 +0.8442 (6.8th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.3734 / +9.18% vs bench 0.9176 / +26.51%. Finding: low-MAX sectors underperformed the rest next month (opposite of the lottery-effect prediction); every gate fails; family closes, no variant queued. Pre-reg research/h148/PREREG_H148.md sha256 9c8df8a6a0d42b2e37dcee304bc03b63bd36a7ea4a82eec1a338cee66fb6b4ed; independent rebuild research/h148/verify_h148.py 47/47 OK, RESULT: PASS.

- 2026-12-25 10:12Z · **Trial 149 / H149 equity sector low-volatility long-only (bottom-3 of 9 SPDR sector ETFs by 20-day realised vol, monthly, always invested, daily) - FAIL, 1 of 4 gates (only a PASS).** New family EQUITY:sector-lowvol-longonly (lab queue item 35); data_proof/{XLB,XLE,XLF,XLI,XLK,XLP,XLU,XLV,XLY}.csv via proof_lib.load_symbol semantics. Rule: SIG_a(i)=sample_std(ddof=1) of 20 daily close-to-close returns close_a(D[k])/close_a(D[k-1])-1 for k in i-19..i; rank 9 sectors ascending, bottom3 lowest; w=1/3 each; execute next open at month end, hold to next month; 5 bps/side on sum|change in weight|; 252 ann. Panel 6,255 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 4,007): A net SR +0.6146 cum +105.29% MDD -26.77% vol 14.95% (gross SR +0.6424 / +113.03%, cost 3.70%), vs EW 1/9 9-sector B&H net SR +0.7418 / +173.37%. Gates: (a) PASS CI [+0.1100, +1.1674] p<=0 0.022; (b) FAIL diff -0.1272 CI [-0.4171, +0.1441]; (c) FAIL bottom3 +0.81% vs other6 +1.22% diff -40.83 bp CI [-82.09, +1.39] bp; (d) FAIL placebo mean +0.6394 p95 +0.8442 (40.2th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.3363 / 7.57% vs bench 0.9176 / 26.51%. Finding: low-volatility sectors had the WRONG SIGN (bottom-3 lagged other six) and did not beat EW 1/9 or random 3-of-9 picks; family closes, no variant queued. Pre-reg research/h149/PREREG_H149.md sha256 1d9b38f138a81298ff0beb3a2507ddcefe649f1266c2f7b3ad8ffbbb5d23bc4f; independent rebuild research/h149/verify_h149.py 47/47 OK, RESULT: PASS.

- 2026-12-25 10:40Z · **Trial 150 / H150 VIX term-structure inversion as a long-Treasury (TLT) timing filter (VIX/VIX3M > 1.0 -> TLT else cash, daily, long-only) - FAIL, 0 of 4 gates.** New family CROSS:vix-term-inversion-tlt (lab queue item 36); data_proof/TLT.csv via proof_lib.load_symbol semantics + data/VIX.csv + data/VIX3M.csv; common grid 4,514 bars 2009-01-02..2026-12-11. Rule: ratio(i)=VIX(D[i])/VIX3M(D[i]); ratio>1.0 -> w=1.0 (TLT) else 0 (cash); execute next open, hold to next open; daily return open(D[d+1])/open(D[d])-1; 5 bps/side on |change in weight|; 252 ann. Panel 4,512 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 2,264): A net SR -0.0195 cum -3.35% MDD -21.84% vol 7.00% (gross SR +0.0717 / +2.32%, cost 5.70%), exposure 193 days (8.6%), 114 switches, vs TLT B&H net SR -0.0578 / -15.78%. Gates: (a) FAIL CI [-0.5694, +0.3345] p<=0 0.56525; (b) FAIL diff +0.0383 CI [-0.5304, +0.5153]; (c) FAIL ON 0.0232% vs OFF -0.0058% diff +2.91 bp CI [-11.20, +15.03] bp; (d) FAIL placebo mean -0.4712 p95 +0.0535 (91.8th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR -0.4391 / -4.71% vs bench 0.1296 / +1.62%. Finding: TLT lost money over the OOS window; the inverted VIX curve signal was right in sign but insignificant (2.91 bp), exposure only 8.6% and the cost 5.70% swamps it; family closes, no variant queued. Pre-reg research/h150/PREREG_H150.md sha256 48c86fed4e234fac4da3eeb83eded9c39deb0c6021ad6bcb0ab163b677e94c89; independent rebuild research/h150/verify_h150.py 39/39 OK, RESULT: PASS.

- 2026-12-25 10:46Z · **Trial 151 / H151 GOLD vs TIPS rotation (GLD vs TIP, monthly, long-only, always invested, daily) - FAIL, 1 of 4 gates (only a PASS).** New family CROSS:gold-tips-rotation-gld-tip (lab queue item 37); data_proof/{GLD,TIP}.csv via proof_lib.load_symbol semantics; common grid 5,551 bars 2004-11-18..2026-12-11. Rule: rs(i)=(close_GLD(D[i])/close_GLD(D[i-60])-1)-(close_TIP(D[i])/close_TIP(D[i-60])-1); rs>0 -> GLD 1.0 else TIP 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,481 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,233): A net SR +0.6311 cum +104.59% MDD -27.47% vol 14.36% (gross SR +0.6513 / +109.98%, cost 2.60%), 108 OOS rebalances, 107 holding periods, mean weights GLD 0.603 / TIP 0.397, vs EW 50/50 GLD/TIP B&H net SR +0.7791 / +89.18%. Gates: (a) PASS CI [+0.1570, +1.1101] p<=0 0.01575; (b) FAIL diff -0.1481 CI [-0.4409, +0.1525]; (c) FAIL held 0.7540% vs other 0.4743% diff +27.97 bp CI [-13.88, +71.09] bp; (d) FAIL placebo mean +0.5751 p95 +0.8847 (62.8th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.8452 / +34.78% vs bench 0.9245 / +23.72%. Finding: credible positive Sharpe and higher total return than 50/50 B&H, but lower Sharpe; forecast content right sign but insignificant; placebo p95 above observed; family closes, no variant queued. Pre-reg research/h151/PREREG_H151.md sha256 25981fbcee1b8d7435723e052d0437a658fa2732dbf8f0c715bbbf1d0a8e5825; independent rebuild research/h151/verify_h151.py 31/31 OK, RESULT: PASS.

- 2026-12-25 10:59Z · **Trial 152 / H152 CRYPTO BTC vs ETH pair rotation (BTC-USD vs ETH-USD, monthly, long-only, always invested, daily) - FAIL, 0 of 4 gates.** New family CRYPTO:btc-eth-rotation (lab queue item 38); data_proof/{BTC-USD,ETH-USD}.csv via proof_lib.load_symbol semantics; common grid 3,322 bars 2017-11-09..2026-12-13. Rule: rs(i)=(close_BTC(D[i])/close_BTC(D[i-60])-1)-(close_ETH(D[i])/close_ETH(D[i-60])-1); rs>0 -> BTC 1.0 else ETH 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 3,237 bars; OOS 3,237 bars 2018-02-01..2026-12-12 (IS 0); 107 OOS rebalances, 106 holding periods; mean weights BTC 0.586 / ETH 0.414 (BTC held 62, ETH 44): A net SR +0.3291 cum +22.02% MDD -86.36% vol 59.55% (gross SR +0.3347 / +27.42%, cost 4.35%) vs EW 50/50 BTC/ETH B&H net SR +0.4459 / +211.39%. Gates: (a) FAIL CI [-0.1685, +0.8156] p<=0 0.13775; (b) FAIL diff -0.1169 CI [-0.2816, +0.0550]; (c) FAIL held 2.7031% vs other 4.3060% diff -160.30 bp CI [-426.24, +104.85] bp; (d) FAIL placebo mean +0.4221 p95 +0.5739 (16.4th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (711 bars): net SR -0.0823 / -33.42% vs bench -0.3200 / -51.04%. Finding: 60-day BTC/ETH relative momentum has no next-month forecast content net of cost; family closes, no variant queued. Pre-reg research/h152/PREREG_H152.md sha256 2749e63aebf089d6751bb8c69573a0cd3d11b9af436f9bf8ed6fff4f423c7bcd; independent rebuild research/h152/verify_h152.py 31/31 OK, RESULT: PASS.

- 2026-12-25 11:42Z · **Trial 153 / H153 DEVELOPED vs EMERGING MARKETS rotation (EFA vs EEM, monthly, long-only, always invested, daily) - FAIL, 0 of 4 gates.** New family CROSS:developed-emerging-rotation-efa-eem (lab queue item 39); data_proof/{EFA,EEM}.csv via proof_lib.load_symbol semantics; common grid 5,955 bars 2003-04-14..2026-12-11. Rule: rs(i)=(close_EFA(D[i])/close_EFA(D[i-60])-1)-(close_EEM(D[i])/close_EEM(D[i-60])-1); rs>0 -> EFA 1.0 else EEM 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,878 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,630): A net SR +0.3456 cum +54.30% MDD -38.02% vol 19.76% (gross SR +0.3638 / +59.33%, cost 3.20%), 108 OOS rebalances, 107 holding periods, mean weights EFA 0.608 / EEM 0.392 (EFA held 65, EEM 42), vs EW 50/50 EFA/EEM B&H net SR +0.3908 / +63.87%. Gates: (a) FAIL CI [-0.1875, +0.9142] p<=0 0.14175; (b) FAIL diff -0.0452 CI [-0.1991, +0.1112]; (c) FAIL held 0.5978% vs other 0.6239% diff -2.60 bp CI [-35.95, +30.74] bp; (d) FAIL placebo mean +0.3334 p95 +0.4871 (58.0th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.8208 / +34.21% vs bench 0.9879 / +39.10%. Finding: 60-day EFA/EEM relative momentum has no next-month forecast content net of cost; family closes, no variant queued. Pre-reg research/h153/PREREG_H153.md sha256 b50de7397f54155ca32855c7bfb7cdd00270933e5cccf262459477184b2edb08; independent rebuild research/h153/verify_h153.py 31/31 OK, RESULT: PASS.

- 2026-12-25 11:53Z · **Trial 154 / H154 GOLD vs COPPER rotation (GC_F vs HG_F, monthly, long-only, always invested, daily) - FAIL, 0 of 4 gates.** New family COMMODITY:gold-copper-rotation-gc-hg (lab queue item 40); data_proof/{GC_F,HG_F}.csv via proof_lib.load_symbol semantics; common grid 6,276 bars 2001-12-13..2026-12-11. Rule: rs(i)=(close_GC_F(D[i])/close_GC_F(D[i-60])-1)-(close_HG_F(D[i])/close_HG_F(D[i-60])-1); rs>0 -> GC_F 1.0 else HG_F 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 6,204 bars; OOS 2,250 bars 2018-01-02..2026-12-10 (IS 3,954): A net SR +0.4101 cum +78.97% MDD -30.79% vol 21.58% (gross SR +0.4258 / +84.43%, cost 3.00%), 108 OOS rebalances, 107 holding periods, mean weights GC_F 0.541 / HG_F 0.459 (GC_F held 58, HG_F 49), vs EW 50/50 GC_F/HG_F B&H net SR +0.6555 / +137.82%. Gates: (a) FAIL CI [-0.0687, +0.8939] p<=0 0.0775; (b) FAIL diff -0.2454 CI [-0.5827, +0.0837]; (c) FAIL held 0.7085% vs other 1.0405% diff -33.21 bp CI [-129.43, +72.88] bp; (d) FAIL placebo mean +0.5035 p95 +0.7777 (28.8th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (489 bars): net SR 0.6351 / +30.17% vs bench 0.9200 / +43.23%. Finding: 60-day GC_F/HG_F relative momentum has no next-month forecast content net of cost; family closes, no variant queued. Pre-reg research/h154/PREREG_H154.md sha256 a3cc06fc3cb4a2d4aa3d44ed7ef2ce5fd6396783fef1ebc78eec8ab629b52183; independent rebuild research/h154/verify_h154.py 31/31 OK, RESULT: PASS.

- 2026-12-25 12:03Z · **Trial 155 / H155 TECH vs CONSUMER STAPLES rotation (XLK vs XLP, monthly, long-only, always invested, daily) - FAIL, 1 of 4 gates (only a PASS).** New family EQUITY:tech-staples-rotation-xlk-xlp (lab queue item 41); data_proof/{XLK,XLP}.csv via proof_lib.load_symbol semantics; common grid 6,290 bars 2001-12-12..2026-12-11. Rule: rs(i)=(close_XLK(D[i])/close_XLK(D[i-60])-1)-(close_XLP(D[i])/close_XLP(D[i-60])-1); rs>0 -> XLK 1.0 else XLP 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 6,216 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,968): A net SR +0.7324 cum +233.81% MDD -30.72% vol 21.69% (gross SR +0.7493 / +244.97%, cost 3.30%), 108 OOS rebalances, 107 holding periods, mean weights XLK 0.627 / XLP 0.373 (XLK held 67, XLP 40), vs EW 50/50 XLK/XLP B&H net SR +0.8989 / +246.79%. Gates: (a) PASS CI [+0.2448, +1.2553] p<=0 0.00575; (b) FAIL diff -0.1665 CI [-0.4577, +0.1054]; (c) FAIL held 1.3280% vs other 1.2505% diff +7.76 bp CI [-58.18, +70.77] bp; (d) FAIL placebo mean +0.6933 p95 +0.9860 (58.0th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.7822 / +34.27% vs bench 0.9423 / +30.02%. Finding: credible book but does not beat EW 50/50 B&H; forecast content right sign but insignificant; placebo p95 above observed; family closes, no variant queued. Pre-reg research/h155/PREREG_H155.md sha256 3b3990a737bb7321fbea830741118009e4c346620f28cd54ad5667cbd4e78c1e; independent rebuild research/h155/verify_h155.py 31/31 OK, RESULT: PASS.

- 2026-12-25 12:15Z · **Trial 156 / H156 HEALTHCARE vs FINANCIALS rotation (XLV vs XLF, monthly, long-only, always invested, daily) - FAIL, 1 of 4 gates (only a PASS).** New family EQUITY:healthcare-financials-rotation-xlv-xlf (lab queue item 42); data_proof/{XLV,XLF}.csv via proof_lib.load_symbol semantics; common grid 6,290 bars 2001-12-12..2026-12-11. Rule: rs(i)=(close_XLV(D[i])/close_XLV(D[i-60])-1)-(close_XLF(D[i])/close_XLF(D[i-60])-1); rs>0 -> XLV 1.0 else XLF 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 6,216 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,968): A net SR +0.7015 cum +179.92% MDD -25.91% vol 19.04% (gross SR +0.7188 / +188.18%, cost 2.90%), 108 OOS rebalances, 107 holding periods, mean weights XLV 0.477 / XLF 0.523 (XLV held 51 periods, XLF 56), vs EW 50/50 XLV/XLF B&H net SR +0.6542 / +147.52%. Gates: (a) PASS CI [+0.2219, +1.2069] p<=0 0.00975; (b) FAIL diff +0.0473 CI [-0.2294, +0.3020]; (c) FAIL held +1.1424% vs other +0.8467% diff +29.58 bp CI [-25.26, +88.31] bp; (d) FAIL placebo mean +0.5682 p95 +0.8191 (82.4th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.7535 / +26.32% vs bench 0.7672 / +24.95%. Finding: positive point estimate but does not beat EW 50/50 B&H with CI excluding zero; forecast content right sign insignificant; placebo p95 above observed; family closes, no variant queued. Pre-reg research/h156/PREREG_H156.md sha256 e1473fb060b59c75373ecd279af9550029ceb753257bfd4a06074c2e50e52b98; independent rebuild research/h156/verify_h156.py 31/31 OK, RESULT: PASS.

- 2026-12-25 12:38Z · **Trial 157 / H157 equity sector short-term reversal (bottom-3 of 9 SPDR sector ETFs by 20-day return, monthly, always invested, daily) - FAIL, 0 of 4 gates.** New family EQUITY:sector-short-reversal-9etf (lab queue item 43); data_proof/{XLB,XLE,XLF,XLI,XLK,XLP,XLU,XLV,XLY}.csv via proof_lib.load_symbol semantics. Rule: R_a(i)=close_a(D[i])/close_a(D[i-20])-1; rank 9 sectors ascending, bottom3 lowest; w=1/3 each; execute next open at month end, hold to next month; 5 bps/side on sum|change in weight|; 252 ann. Panel 6,255 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 4,007): A net SR +0.4186 cum +78.83% MDD -44.81% vol 20.73% (gross SR +0.4558 / +91.56%, cost 6.87%), vs EW 1/9 9-sector B&H net SR +0.7418 / +173.37%. Gates: (a) FAIL CI [-0.0956, +0.9705] p<=0 0.082; (b) FAIL diff -0.3232 CI [-0.5244, -0.1302]; (c) FAIL bottom3 +0.81% vs other6 +1.21% diff -40.03 bp CI [-83.43, +1.24] bp; (d) FAIL placebo mean +0.6394 p95 +0.8442 (2.8th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.2119 / +4.39% vs bench 0.9176 / +26.51%. Finding: bottom-3 20-day losers did not rebound (wrong sign), high turnover cost 6.87%; family closes, no variant queued. Pre-reg research/h157/PREREG_H157.md sha256 da44b121ef470fcc95d673be281f99514074284e4152f6b41ab1bbf2473a2920; independent rebuild research/h157/verify_h157.py 47/47 OK, RESULT: PASS.

- 2026-12-25 12:48Z · **Trial 158 / H158 ENERGY vs UTILITIES rotation (XLE vs XLU, monthly, long-only, always invested, daily) - FAIL, 0 of 4 gates.** New family EQUITY:energy-utilities-rotation-xle-xlu (lab queue item 44); data_proof/{XLE,XLU}.csv via proof_lib.load_symbol semantics; common grid 6,290 bars 2001-12-12..2026-12-11. Rule: rs(i)=(close_XLE(D[i])/close_XLE(D[i-60])-1)-(close_XLU(D[i])/close_XLU(D[i-60])-1); rs>0 -> XLE 1.0 else XLU 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 6,216 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,968): A net SR +0.3302 cum +57.21% MDD -43.29% vol 24.47% (gross SR +0.3480 / +63.45%, cost 3.90%), 108 OOS rebalances, 107 holding periods, mean weights XLE 0.504 / XLU 0.496 (XLE held 54, XLU 53), vs EW 50/50 XLE/XLU B&H net SR +0.6077 / +151.40%. Gates: (a) FAIL CI [-0.1589, +0.8390] p<=0 0.12325; (b) FAIL diff -0.2775 CI [-0.6361, +0.0670]; (c) FAIL held 0.6978% vs other 1.4564% diff -75.87 bp CI [-135.74, -16.35] bp; (d) FAIL placebo mean +0.4385 p95 +0.7902 (30.6th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.6044 / +24.72% vs bench 0.9643 / +33.59%. Finding: 60-day XLE/XLU relative momentum has no next-month forecast content (significantly wrong sign); family closes, no variant queued. Pre-reg research/h158/PREREG_H158.md sha256 8bc1b4fdccd477056b2a1447600296aefb6f806543efc49674c8fab7f6a4adbb; independent rebuild research/h158/verify_h158.py 31/31 OK, RESULT: PASS.

- 2026-12-25 12:59Z · **Trial 159 / H159 MATERIALS vs INDUSTRIALS rotation (XLB vs XLI, monthly, long-only, always invested, daily) - FAIL, 0 of 4 gates.** New family EQUITY:materials-industrials-rotation-xlb-xli (lab queue item 45); data_proof/{XLB,XLI}.csv via proof_lib.load_symbol semantics; common grid 6,290 bars 2001-12-12..2026-12-11. Rule: rs(i)=(close_XLB(D[i])/close_XLB(D[i-60])-1)-(close_XLI(D[i])/close_XLI(D[i-60])-1); rs>0 -> XLB 1.0 else XLI 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 6,216 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,968): A net SR +0.4170 cum +78.27% MDD -44.81% vol 20.69% (gross SR +0.4393 / +85.73%, cost 4.10%), 108 OOS rebalances, 107 holding periods, mean weights XLB 0.375 / XLI 0.625 (XLB held 40, XLI 67), vs EW 50/50 XLB/XLI B&H net SR +0.5438 / +123.88%. Gates: (a) FAIL CI [-0.1253, +0.9649] p<=0 0.09825; (b) FAIL diff -0.1268 CI [-0.2653, +0.0056]; (c) FAIL held 0.8073% vs other 1.0866% diff -27.92 bp CI [-65.07, +9.71] bp; (d) FAIL placebo mean +0.4905 p95 +0.6276 (20.0th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.4764 / +15.00% vs bench 0.7142 / +24.35%. Finding: 60-day XLB/XLI relative momentum has no next-month forecast content; family closes, no variant queued. Pre-reg research/h159/PREREG_H159.md sha256 95c4d17b440b7b4eaecffcc34aac000865f9e3f9b572d9fdd1777708f87b68fb; independent rebuild research/h159/verify_h159.py 31/31 OK, RESULT: PASS.

- 2026-12-25 13:11Z · **Trial 160 / H160 RUSSELL 2000 vs S&P 500 rotation (IWM vs SPY, monthly, long-only, always invested, daily) - FAIL, 1 of 4 gates (only a PASS).** New family CROSS:small-large-rotation-iwm-spy (lab queue item 46); data_proof/{IWM,SPY}.csv via proof_lib.load_symbol semantics; common grid 6,290 bars 2001-12-12..2026-12-11. Rule: rs(i)=(close_IWM(D[i])/close_IWM(D[i-60])-1)-(close_SPY(D[i])/close_SPY(D[i-60])-1); rs>0 -> IWM 1.0 else SPY 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 6,216 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,968): A net SR +0.5856 cum +141.89% MDD -32.70% vol 20.52% (gross SR +0.6015 / +149.02%, cost 2.90%), 108 OOS rebalances, 107 holding periods, mean weights IWM 0.377 / SPY 0.623 (IWM held 40, SPY 67), vs EW 50/50 IWM/SPY B&H net SR +0.5934 / +143.96%. Gates: (a) PASS CI [+0.0913, +1.1134] p<=0 0.02575; (b) FAIL diff -0.0079 CI [-0.1782, +0.1653]; (c) FAIL held 1.0392% vs other 1.0142% diff +2.49 bp CI [-46.39, +51.34] bp; (d) FAIL placebo mean +0.5356 p95 +0.6778 (70.6th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.6832 / +25.27% vs bench 0.6195 / +21.40%. Finding: 60-day IWM/SPY relative momentum fails (b), (c), (d); family closes, no variant queued. Pre-reg research/h160/PREREG_H160.md sha256 d9892ac15cdbd81d3d220b8d6bd8d2a27351f8bf5f4b5d69b517f79446f43c55; independent rebuild research/h160/verify_h160.py 31/31 OK, RESULT: PASS.

- 2026-12-25 13:20Z · **Trial 161 / H161 NASDAQ 100 vs S&P 500 rotation (QQQ vs SPY, monthly, long-only, always invested, daily) - FAIL, 1 of 4 gates (only a PASS).** New family CROSS:nasdaq-sp500-rotation-qqq-spy (lab queue item 47); data_proof/{QQQ,SPY}.csv via proof_lib.load_symbol semantics; common grid 6,290 bars 2001-12-12..2026-12-11. Rule: rs(i)=(close_QQQ(D[i])/close_QQQ(D[i-60])-1)-(close_SPY(D[i])/close_SPY(D[i-60])-1); rs>0 -> QQQ 1.0 else SPY 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 6,216 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,968): A net SR +0.8172 cum +281.48% MDD -30.78% vol 21.11% (gross SR +0.8318 / +292.26%, cost 2.80%), 108 OOS rebalances, 107 holding periods, mean weights QQQ 0.641 / SPY 0.359 (QQQ held 69, SPY 38), vs EW 50/50 QQQ/SPY B&H net SR +0.8083 / +261.39%. Gates: (a) PASS CI [+0.3101, +1.3326] p<=0 0.00350; (b) FAIL diff +0.0089 CI [-0.1035, +0.1225]; (c) FAIL held 1.4794% vs other 1.3028% diff +17.66 bp CI [-26.52, +60.65] bp; (d) FAIL placebo mean +0.7605 p95 +0.8699 (80.8th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.2918 / +7.82% vs bench 0.6355 / +23.13%. Finding: 60-day QQQ/SPY relative momentum fails (b), (c), (d); family closes, no variant queued. Pre-reg research/h161/PREREG_H161.md sha256 350d4440c3ec986690d0be7d08e0427d8341fd253f6b1a36a22774fd3382c8b2; independent rebuild research/h161/verify_h161.py 31/31 OK, RESULT: PASS.

- 2026-12-25 13:31Z · **Trial 162 / H162 JAPAN vs US EQUITY rotation (EWJ vs SPY, monthly, long-only, always invested, daily) - FAIL, 1 of 4 gates (only a PASS).** New family CROSS:japan-us-rotation-ewj-spy (lab queue item 48); data_proof/{EWJ,SPY}.csv via proof_lib.load_symbol semantics; common grid 6,290 bars 2001-12-12..2026-12-11. Rule: rs(i)=(close_EWJ(D[i])/close_EWJ(D[i-60])-1)-(close_SPY(D[i])/close_SPY(D[i-60])-1); rs>0 -> EWJ 1.0 else SPY 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 6,216 bars; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,968): A net SR +0.5433 cum +110.30% MDD -32.05% vol 18.50% (gross SR +0.5633 / +117.36%, cost 3.30%), 108 OOS rebalances, 107 holding periods, mean weights EWJ 0.363 / SPY 0.637 (EWJ held 39, SPY 68), vs EW 50/50 EWJ/SPY B&H net SR +0.6356 / +131.86%. Gates: (a) PASS CI [+0.0611, +1.0500] p<=0 0.03000; (b) FAIL diff -0.0923 CI [-0.2549, +0.0775]; (c) FAIL held 0.8762% vs other 0.9681% diff -9.19 bp CI [-40.74, +20.31] bp; (d) FAIL placebo mean +0.5657 p95 +0.7238 (38.4th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.5549 / +19.28% vs bench 0.8193 / +29.39%. Finding: 60-day EWJ/SPY relative momentum fails (b), (c), (d); family closes, no variant queued. Pre-reg research/h162/PREREG_H162.md sha256 1e75305c322883a5488679059c86092285912596094afb07faf4d3145a919930; independent rebuild research/h162/verify_h162.py 31/31 OK, RESULT: PASS.

- 2026-12-25 13:43Z · **Trial 163 / H163 BROAD COMMODITIES vs S&P 500 rotation (DBC vs SPY, monthly, long-only, always invested, daily) - FAIL, 1 of 4 gates (only a PASS).** New family CROSS:commodities-us-rotation-dbc-spy (lab queue item 49); data_proof/{DBC,SPY}.csv via proof_lib.load_symbol semantics; common grid 5,246 bars 2006-02-06..2026-12-11 (DBC starts 2006-02-06). Rule: rs(i)=(close_DBC(D[i])/close_DBC(D[i-60])-1)-(close_SPY(D[i])/close_SPY(D[i-60])-1); rs>0 -> DBC 1.0 else SPY 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,165 bars 2006-06-01..2026-12-10; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 2,917): A net SR +0.5857 cum +129.94% MDD -32.09% vol 19.06% (gross SR +0.6034 / +136.96%, cost 3.00%), 108 OOS rebalances, 107 holding periods, mean weights DBC 0.371 / SPY 0.629 (DBC held 40, SPY 67), vs EW 50/50 DBC/SPY B&H net SR +0.7873 / +160.41%. Gates: (a) PASS CI [+0.0427, +1.1668] p<=0 0.03575; (b) FAIL diff -0.2017 CI [-0.5388, +0.1052]; (c) FAIL held 0.9934% vs other 1.0425% diff -4.92 bp CI [-71.84, +59.18] bp; (d) FAIL placebo mean +0.6058 p95 +0.8931 (45.4th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 0.7676 / +26.66% vs bench 1.1346 / +31.71%. Finding: 60-day DBC/SPY relative momentum fails (b), (c), (d); family closes, no variant queued. Pre-reg research/h163/PREREG_H163.md sha256 35309fd3e2ff5f0b9cf80b1edb1016c69f3cb7219a4ca97c16e9cfea1225d658; independent rebuild research/h163/verify_h163.py 31/31 OK, RESULT: PASS.

- 2026-12-25 13:53Z · **Trial 164 / H164 GOLD vs S&P 500 rotation (GLD vs SPY, monthly, long-only, always invested, daily) - FAIL, 1 of 4 gates (only a PASS).** New family CROSS:gold-us-rotation-gld-spy (lab queue item 50); data_proof/{GLD,SPY}.csv via proof_lib.load_symbol semantics; common grid 5,551 bars 2004-11-18..2026-12-11 (GLD starts 2004-11-18). Rule: rs(i)=(close_GLD(D[i])/close_GLD(D[i-60])-1)-(close_SPY(D[i])/close_SPY(D[i-60])-1); rs>0 -> GLD 1.0 else SPY 1.0; execute next open, hold to next month first execution date; 5 bps/side on |change in weight|; 252 ann. Panel 5,481 bars 2005-03-01..2026-12-10; OOS 2,248 bars 2018-01-02..2026-12-10 (IS 3,233): A net SR +0.5815 cum +113.91% MDD -31.70% vol 17.22% (gross SR +0.6022 / +120.85%, cost 3.20%), 108 OOS rebalances, 107 holding periods, mean weights GLD 0.465 / SPY 0.535 (GLD held 50, SPY 57), vs EW 50/50 GLD/SPY B&H net SR +1.0073 / +204.13%. Gates: (a) PASS CI [+0.1086, +1.0520] p<=0 0.02425; (b) FAIL diff -0.4258 CI [-0.8025, -0.0466]; (c) FAIL held 0.8787% vs other 1.3394% diff -46.07 bp CI [-144.00, +51.96] bp; (d) FAIL placebo mean +0.7468 p95 +1.1025 (21.6th pct). No-look-ahead 200 re-checks 0 mismatches PASS. Secondary 2025+ (487 bars): net SR 1.0175 / +46.63% vs bench 0.9778 / +32.84%. Finding: 60-day GLD/SPY relative momentum fails (b), (c), (d) and is significantly worse than static 50/50; family closes, no variant queued. Pre-reg research/h164/PREREG_H164.md sha256 93031f1cc776ff5255f20fbad04d902ab855e9e18a265c474209aa642a75708e; independent rebuild research/h164/verify_h164.py 31/31 OK, RESULT: PASS.
