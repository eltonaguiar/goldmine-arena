# Arena improvement queue

One family per daily run. A family is only DONE when it is in `arena.py`, the
number audit passes, and it has an out-of-sample reading.

Status legend: TODO | IN PROGRESS | DONE | DROP (with reason) | FROZEN

**All twelve rows are FROZEN as of 2026-12-11** (decision recorded in the log below):
no new family until a point-in-time universe exists, because parameter selection
carries no out-of-sample information on this roster. The daily routine still asks for
"the next TODO row"; there is none until that decision is reversed.

## Paper book — closed trade log
- closed trades at last review: **0** (opened 8, open 8)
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
