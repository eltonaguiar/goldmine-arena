# PREREG H338 - CRYPTO CROSS-SECTIONAL AMIHUD-MOMENTUM COMBO TILT ON A 16-COIN GRID, FULLY INVESTED: 2 coins with the lowest (Amihud rank + 20-bar momentum rank) at 2/16, 2 highest at 0, rest 1/16, weekly, long-only, gross 1.0, zero parameters

Sealed BEFORE any return, Sharpe, drawdown, CI or gate statistic was computed for this arm.
Paper only; nothing promoted. Koda-Trader, 2026-12-28.

Trial number: **337** (counter on record 336 + 1). H id: **H338**. New family key: `CRYPTO:xs-amihud-mom-combo-16`.
Earlier related trials: H334 (the same rule on the 8-coin grid - PASS 4 of 4, gate b CI lower +0.0101, survives leave-one-out in only 3 of 8 drops), H336 (its reversed mirror - FAIL 1 of 4), H333 (Amihud illiquidity tilt - FAIL 1 of 4), H330 (momentum persistence - FAIL 1 of 4), H335 (the same combo on 27 ETFs - FAIL 1 of 4).
Market: Monday 2026-12-28 23:35Z; crypto trades 24/7, so this fits. Only cached historical daily bars are used, read-only. Label: HISTORICAL.

## 1. Hypothesis (one sentence)
If the Amihud-momentum combo's separation on the 8-coin grid is a real mechanism rather than a small-grid artefact, the same fixed rule on a 16-coin grid should still earn more on the 2 illiquid-and-strong coins than on the 2 liquid-and-weak ones, and beat the EW-16 basket net of 5 bps per side.

**Payer / mechanism:** illiquidity premium gated by momentum, tested for breadth.

**Honest expectation, declared in advance:** the 8-coin result was marginal on gate (b) and not leave-one-out robust, and every widened version so far (H335 on ETFs) failed, so a FAIL is plausible. A PASS here would also be a second look at the same rule, so it counts as replication evidence, not an independent promotion.

## 2. Data
`data_proof_x16/{BTC,ETH,SOL,ADA,DOGE,XRP,LTC,BCH,BNB,LINK,ETC,XLM,TRX,EOS,DASH,ZEC}-USD.csv` read exactly like `proof_lib.load_symbol` (OHLC scaled by adjclose/close, close = adjclose, non-positive rows dropped) plus the raw volume column. The 8 original files are the same `data_proof` files byte for byte; the 8 added ones were fetched from Yahoo on 2026-12-28 23:34Z into `data_proof_x16` (the shared `data_proof` folder is untouched). Common grid D = intersection of the 16 date sets. OOS = bars on or after 2018-01-01; a secondary 2025+ window is reported descriptively only.

## 3. Exact rule (fixed, zero parameters, no grid)
Identical to H334 with 16 coins: `amihud_s(i)` = mean over the 60 bars ending at i of `|r_s(t)| / (volume_s(t) * close_s(t) / 1e6)`; `sc_s(i) = close_s(D[i]) / close_s(D[i-20]) - 1`; at the last common date of each ISO week with i >= 60 rank by amihud DESC and by sc DESC (ties by ticker), `comb = rank_amihud + rank_sc`, rank ASCENDING by comb; base 1/16 each, the 2 LOWEST get 2/16, the 2 HIGHEST get 0 (fully invested, gross 1.0). Execute at the open of D[i+1]; hold to the next week's first execution date. Cost 5 bps per side on `sum |dw|`; 365 annualisation.

## 4. Benchmark
**B:** equal weight 1/16 across the 16 coins, daily rebalanced, one 5 bps entry at the first OOS bar.

## 5. Gates (all four required)
(a) book net SR 90% stationary-block CI lower > 0 (geometric blocks, mean block 20, B = 4,000, seed 20261228).
(b) net SR above benchmark B, SR-difference CI (same resampled indices) lower > 0.
(c) forecast content: over OOS holding periods, mean next-period return of the 2 lowest-comb coins minus the 2 highest-comb, 90% stationary-block CI lower > 0 (block 20, B = 4,000).
(d) placebo: 500 books, same dates and the same weight multiset each week (two at 2/16, two at 0, twelve at 1/16), weights randomly assigned among the 16 coins (seed 20261236), observed net SR above p95.
No-look-ahead check (reported, not a gate): 200 sampled decisions re-derived from raw per-asset date dicts using only dates <= D[i], 0 mismatches required (seed 20261236).
UNDERPOWERED if < 2,000 OOS bars.

## 6. Verdict and kill rules
PASS iff all four gates hold; FAIL otherwise. Kill rule: no other lookback, weighting of the two ranks, coin list, tilt size or rebalance-frequency variant is queued regardless of outcome. `CRYPTO:xs-amihud-mom-combo-16` is tested ONCE and CLOSES.

## 7. Attempt accounting
One attempt: trial 337, Bonferroni 5%/337 = 0.0148%.

## 8. Files
`research/h338/{PREREG_H338.md, PREREG_H338.md.sealed, PREREG_H338.sha256, lab_crypto_xs_amihud_mom_combo_16.py, lab_crypto_xs_amihud_mom_combo_16.json, run.log, verify_h338.py, verify_h338.json}`.
