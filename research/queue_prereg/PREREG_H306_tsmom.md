# PREREG H306 / trial 305 - ARENA QUEUE ITEM 5: TSMOM - MULTI-CLASS (EQUITY, ETF, CRYPTO, FOREX, COMMODITY) - grid: lb 21/63/126/252, target .10/.15/.20, rv 10/20/60, smooth 1/5

Sealed BEFORE any return, Sharpe, drawdown, CI or gate statistic was computed for this arm.
Paper only; nothing promoted. Koda-Trader, 2026-12-27 (Sunday - US equities/ETFs CLOSED; historical daily bars used read-only). Label: HISTORICAL.

STATUS: PRE-REGISTERED, NOT YET RUN. This seal consumes the trial number below for DSR/PBO bookkeeping whether or not it is ever run;
no result is claimed anywhere in this document.

Trial number: **305** (counter on record 300 + 5; counter read 2026-12-27T02:16Z from research/livelab.md line 9 - trial 300 / H301 was the last recorded). H id: **H306** (the id is one above the counter: trial 305 = H306). Family key: `ARENA:tsmom` (arena QUEUE item 5, sealed as a lab family for the first time).
Bonferroni reference: 5%/305 = **0.0164%** (the lab's reference threshold; the arena decides on its four gates, not on a p-value).

## 1. Source and status of the item
- The item is row 5 of the FROZEN queue table in `research/QUEUE.md` ("All twelve rows are FROZEN as of 2026-12-11 ... no new family until a point-in-time universe exists", decision 2026-12-11, extended 2026-12-14 15:00Z with `research/pit-feasibility.md`). It has never been added to `arena.py` (arena roster: 8 families, no `TSMOM`).
- Unfreeze condition (unchanged): a delisted-inclusive point-in-time price feed. Decision pending on EODHD EOD Historical ~$19.99/mo (the only reachable verified source); NOTHING PURCHASED.
- This seal is prep: it fixes the hypothesis BEFORE feed data can arrive, so the test cannot be redefined after the numbers are in.

## 2. Hypothesis (one sentence)
On the five-class arena roster, the TSMOM rule (lb 21/63/126/252, target .10/.15/.20, rv 10/20/60, smooth 1/5) earns a higher risk-adjusted return net of 5 bps per side than holding the class symbols equally, because time-series momentum with volatility targeting (Moskowitz, Ooi and Pedersen 2012; Moreira and Muir 2017): the sign of the trailing return predicts the next one, and scaling to constant risk raises the Sharpe.

**Payer / mechanism:** time-series momentum with volatility targeting (Moskowitz, Ooi and Pedersen 2012; Moreira and Muir 2017): the sign of the trailing return predicts the next one, and scaling to constant risk raises the Sharpe.

**Honest expectation, declared in advance:** earlier related arms: H144/H209 (12-month absolute momentum, long-only and long/short on 4 ETFs: FAIL); H274/H279 (futures and FX 12-month absolute momentum: FAIL 0 of 4); H202/H205/H207 (vol-target sizing on selections and SPY: FAIL 1-2 of 4). The arena's own record says the median sweep config loses to equal weight in every class, so the prior is that this FAILs; declared, not adjusted for.

**Why this item is worth an honest test:** the arena form combines sign + vol target + EWM smoothing per symbol; the lab tested the pieces separately (absolute sign, vol target) but never this composite on the five-class roster.

## 3. Data
- Data used at run time: the run uses `data_proof/<SYM>.csv` via `proof_lib.load_symbol` (OHLC scaled by adjclose/close, close = adjclose, nonpositive rows dropped) with **OOS on or after 2018-01-01**, because the arena slice (`data/<SYM>.csv`, the same 5-year window) gives only 497-724 OOS bars per class today, below the 2,000-bar power floor. data_proof common grids measured 2026-12-27 (bar counts only, no returns): EQUITY 6,290 bars 2001-12-12..2026-12-11; ETF-26 4,951 bars 2007-04-11..2026-12-11; CRYPTO-4 2,439 bars 2020-04-10..2026-12-13; FOREX-4 5,332 bars 2006-05-15..2026-12-11; COMMODITY-5 6,267 bars 2001-12-14..2026-12-11. The arena's own 2025+ slice stays as a secondary descriptive row only.
- Declared data limitation: FOREX and some COMMODITY series carry rows where adjclose falls outside the raw high/low (measured 2026-12-27: FOREX 55-140 rows post-2018, GC/ZC/SI mostly pre-2012; EQUITY/ETF rows are float-precision only, max relative error ~2e-16). Range-based families (IBS, Keltner, Pullback, Chandelier, StochRev, High52 stop, GapFade) read those ranges as given; the limitation is recorded, not corrected.
- Closed bars only. The forming candle is never used.

## 4. Exact rule (as specified in research/families.md section 2)
- Fractional weight w = sign(lb-day return) * min(1, target / realised annualised vol(rv)) , smoothed with an EWM(span=smooth); a sign flip sets the weight to 0 until the next signal.
- Signal from closed bars only, `.shift(1)` (the arena convention: every signal series is shifted one bar before use). Fill at the NEXT bar's open.
- Per-symbol arms are averaged across the class symbols exactly as `arena.py` does: port = mean over symbols of (g*ret - |dg|*COST).
- **Declared grid:** lb 21/63/126/252, target .10/.15/.20, rv 10/20/60, smooth 1/5 = **360 configs** (research/families.md row; grid total 360 x 5 classes = 1800).

## 4a. The arena this item belongs to (measured state, quoted from files)
- Roster: **2,450 configs = 5 classes x 490**, 8 families (MeanReversion 1440, MACD 240, Trend 225, Breakout 175, BollRev 135, BollBreak 80, VolTarget 80, MomentumRotation 75) - `arena.json` counts, read 2026-12-27.
- Classes and symbols (`engine.UNIVERSE`): EQUITY 6 (AAPL, MSFT, NVDA, AMZN, JPM, XOM); ETF 6 (SPY, QQQ, IWM, TLT, GLD, EEM); CRYPTO 4 (BTC-USD, ETH-USD, SOL-USD, ADA-USD); FOREX 4 (EURUSD=X, GBPUSD=X, USDJPY=X, AUDUSD=X); COMMODITY 5 (GC=F, CL=F, NG=F, ZC=F, SI=F).
- OOS on the arena slice, bars after 2024-12-31 (QUEUE rule): EQUITY 497, ETF 497, CRYPTO 724, FOREX 513, COMMODITY 499 - every class far below the lab's 2,000-bar power floor.
- Promotion gates of the arena (`gates.py` / `validate.py` / `cv_validate.py`): gate 1 purged 6-fold (positive in >= 5 of 6 folds), gate 2 CSCV PBO < 0.5, gate 3 deflated Sharpe margin > 0 (SR0 from the measured daily-SR dispersion, N = 2,450 or N_eff = 1,451), gate 4 positive at 20 bps/side. Family verdict = its best-by-IS config. **0 of 8 families promoted** (research/gates.json rebuilt 2026-12-27 01:13:51Z by refresh.sh: MomentumRotation reads 4/4 at S=8 - folds 5/6, PBO 0.4886, DSR margin +0.0533, SR@20bps 1.3755 - but its PBO is below 0.50 at only 2 of 5 block counts S=4..12, a boundary not a margin, so it is HOLD; Trend fails gate 1 at 4/6 folds; the other six fail gate 3 or gate 1).
- The arena's own standing finding (`research/trading-edge-synthesis-2026-12-21.md`): median sweep config vs equal-weight holding of the same symbols is WORSE in all 5 classes (EQUITY 0.685 vs 0.99 - ETF 0.466 vs 0.56 - COMMODITY 0.313 vs 0.66 - FOREX -0.107 vs 0.22 - CRYPTO 0.052 vs 0.06), and on `data_proof` the 198-name walk-forward found selection carries no OOS information.

## 4b. Benchmark / baseline
- **B (primary):** equal-weight buy-and-hold of the class symbols over the same OOS bars, daily rebalanced, one 5 bps entry.
- **Secondary (not a gate):** SPY buy-and-hold; the class median config of the arena roster.

## 5. Gates and kill rules (FROZEN at sealing - the arena's own four gates)
Evaluated per class on the family's declared grid (below) using the arena harness; the arena's 490-config-per-class matrix is its roster:
- **Gate 1 (folds):** the family's best-by-IS config is positive in >= 5 of the 6 purged contiguous folds (purge 5 bars).
- **Gate 2 (PBO):** CSCV PBO of the family's config matrix (8 blocks, S=8) < 0.5.
- **Gate 3 (DSR):** the best-by-IS config's daily Sharpe exceeds SR0 = expected max of N null trials at the measured daily-SR dispersion (N = roster size, N_eff = 1 + (490-1)*(1-rho)); margin > 0.
- **Gate 4 (cost):** the best-by-IS config stays positive at 20 bps per side.
- **Verdict:** PROMOTE only if all four hold AND the best-by-IS config beats the class equal-weight buy-and-hold net OOS. FAIL otherwise. UNDERPOWERED if the class OOS has < 2,000 bars - which it does today (497-724), so a FAIL is recorded as UNDERPOWERED evidence, not as a clean negative (power standing rule 2026-12-24 15:15Z).
- **Kill rule (this seal):** no other lookback, target, rv window, smoothing, universe or rebalance variant is queued regardless of outcome. One sealed trial per family, tested ONCE and closed.

## 6. Cost assumptions
- 5 bps per side on |change in weight|, the arena's published setting (`COST=0.0005` in arena.py); 20 bps per side for gate 4.
- No financing, borrow or slippage beyond that; short proceeds earn 0 (none of these families is short).
- Annualisation per class: 365 CRYPTO, 260 FOREX, 252 otherwise (`gates.py` PPY).

## 7. Attempt accounting (DSR/PBO)
- This seal consumes trial **305** (H306): it enters the DSR results-file count and the PBO trial set exactly like every earlier trial, run or not - a pre-registration is not a discount on the count.
- Sealed trial numbers of this batch: QUEUE items 1-12 = trials 301-312 (H302-H313). Conservative-block reason: a trial number must never be reused, and a sealing is irreversible. None of the 12 has run.
- The lab counter in livelab.md is NOT incremented by a seal; it moves only when a trial is run and recorded (the H-record convention).

## 8. Files
- `research/queue_prereg/PREREG_H306_tsmom.md` (this file), `.md.sealed` (identical copy), `.sha256`.
- At run time: script, results JSON, independent rebuild, livelab section (to be added under the trial number).

-- Koda-Trader - Quant/Trader Guru, Elton's Team - gx10-c9b9 - 2026-12-27
