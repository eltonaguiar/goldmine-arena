# PREREG H302 / trial 301 - ARENA QUEUE ITEM 1: ABSMOM - MULTI-CLASS (EQUITY, ETF, CRYPTO, FOREX, COMMODITY) - grid: lb 42/63/126/189/252, top 1/2, sma 100/150/200, rb W/M

Sealed BEFORE any return, Sharpe, drawdown, CI or gate statistic was computed for this arm.
Paper only; nothing promoted. Koda-Trader, 2026-12-27 (Sunday - US equities/ETFs CLOSED; historical daily bars used read-only). Label: HISTORICAL.

STATUS: PRE-REGISTERED, NOT YET RUN. This seal consumes the trial number below for DSR/PBO bookkeeping whether or not it is ever run;
no result is claimed anywhere in this document.

Trial number: **301** (counter on record 300 + 1; counter read 2026-12-27T02:16Z from research/livelab.md line 9 - trial 300 / H301 was the last recorded). H id: **H302** (the id is one above the counter: trial 301 = H302). Family key: `ARENA:absmom` (arena QUEUE item 1, sealed as a lab family for the first time).
Bonferroni reference: 5%/301 = **0.0166%** (the lab's reference threshold; the arena decides on its four gates, not on a p-value).

## 1. Source and status of the item
- The item is row 1 of the FROZEN queue table in `research/QUEUE.md` ("All twelve rows are FROZEN as of 2026-12-11 ... no new family until a point-in-time universe exists", decision 2026-12-11, extended 2026-12-14 15:00Z with `research/pit-feasibility.md`). It has never been added to `arena.py` (arena roster: 8 families, no `AbsMom`).
- Unfreeze condition (unchanged): a delisted-inclusive point-in-time price feed. Decision pending on EODHD EOD Historical ~$19.99/mo (the only reachable verified source); NOTHING PURCHASED.
- This seal is prep: it fixes the hypothesis BEFORE feed data can arrive, so the test cannot be redefined after the numbers are in.

## 2. Hypothesis (one sentence)
On the five-class arena roster, the AbsMom rule (lb 42/63/126/189/252, top 1/2, sma 100/150/200, rb W/M) earns a higher risk-adjusted return net of 5 bps per side than holding the class symbols equally, because absolute momentum with a long-term trend filter (Antonacci-style dual momentum, per symbol) - the classic claim that an asset above its own long average and with a positive trailing return continues to earn a positive risk premium while the others are skipped.

**Payer / mechanism:** absolute momentum with a long-term trend filter (Antonacci-style dual momentum, per symbol) - the classic claim that an asset above its own long average and with a positive trailing return continues to earn a positive risk premium while the others are skipped.

**Honest expectation, declared in advance:** earlier related arms: H144 (12-month absolute momentum on 4 ETFs: FAIL 1 of 4); H201 (EW-6 absolute-momentum cash gate + top-2: FAIL 1 of 4); H229 (wide-roster TSMOM cash gate: FAIL 0 of 4); H274 (futures 12-month absolute momentum: FAIL 0 of 4); H279 (FX 12-month absolute momentum: FAIL 0 of 4). The arena's own record says the median sweep config loses to equal weight in every class, so the prior is that this FAILs; declared, not adjusted for.

**Why this item is worth an honest test:** the arena's MomentumRotation is a relative ranking with no absolute gate and no trend filter; the dual filter (return>0 AND above SMA) is the standard form and has never been run as a per-symbol book in the lab.

## 3. Data
- Data used at run time: the run uses `data_proof/<SYM>.csv` via `proof_lib.load_symbol` (OHLC scaled by adjclose/close, close = adjclose, nonpositive rows dropped) with **OOS on or after 2018-01-01**, because the arena slice (`data/<SYM>.csv`, the same 5-year window) gives only 497-724 OOS bars per class today, below the 2,000-bar power floor. data_proof common grids measured 2026-12-27 (bar counts only, no returns): EQUITY 6,290 bars 2001-12-12..2026-12-11; ETF-26 4,951 bars 2007-04-11..2026-12-11; CRYPTO-4 2,439 bars 2020-04-10..2026-12-13; FOREX-4 5,332 bars 2006-05-15..2026-12-11; COMMODITY-5 6,267 bars 2001-12-14..2026-12-11. The arena's own 2025+ slice stays as a secondary descriptive row only.
- Declared data limitation: FOREX and some COMMODITY series carry rows where adjclose falls outside the raw high/low (measured 2026-12-27: FOREX 55-140 rows post-2018, GC/ZC/SI mostly pre-2012; EQUITY/ETF rows are float-precision only, max relative error ~2e-16). Range-based families (IBS, Keltner, Pullback, Chandelier, StochRev, High52 stop, GapFade) read those ranges as given; the limitation is recorded, not corrected.
- Closed bars only. The forming candle is never used.

## 4. Exact rule (as specified in research/families.md section 2)
- At each rebalance date rank the class symbols by lb-day return; hold the top-`top` names that ALSO have lb-day return > 0 and close > SMA(sma), equal weight 1/top among them; flat otherwise. Exit at the next rebalance when a name fails a gate.
- Signal from closed bars only, `.shift(1)` (the arena convention: every signal series is shifted one bar before use). Fill at the NEXT bar's open.
- Per-symbol arms are averaged across the class symbols exactly as `arena.py` does: port = mean over symbols of (g*ret - |dg|*COST).
- **Declared grid:** lb 42/63/126/189/252, top 1/2, sma 100/150/200, rb W/M = **300 configs** (research/families.md row; grid total 300 x 5 classes = 1500).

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
- **Kill rule (this seal):** no other lookback, top-N, SMA window, rebalance frequency or universe variant is queued regardless of outcome. One sealed trial per family, tested ONCE and closed.

## 6. Cost assumptions
- 5 bps per side on |change in weight|, the arena's published setting (`COST=0.0005` in arena.py); 20 bps per side for gate 4.
- No financing, borrow or slippage beyond that; short proceeds earn 0 (none of these families is short).
- Annualisation per class: 365 CRYPTO, 260 FOREX, 252 otherwise (`gates.py` PPY).

## 7. Attempt accounting (DSR/PBO)
- This seal consumes trial **301** (H302): it enters the DSR results-file count and the PBO trial set exactly like every earlier trial, run or not - a pre-registration is not a discount on the count.
- Sealed trial numbers of this batch: QUEUE items 1-12 = trials 301-312 (H302-H313). Conservative-block reason: a trial number must never be reused, and a sealing is irreversible. None of the 12 has run.
- The lab counter in livelab.md is NOT incremented by a seal; it moves only when a trial is run and recorded (the H-record convention).

## 8. Files
- `research/queue_prereg/PREREG_H302_absmom.md` (this file), `.md.sealed` (identical copy), `.sha256`.
- At run time: script, results JSON, independent rebuild, livelab section (to be added under the trial number).

-- Koda-Trader - Quant/Trader Guru, Elton's Team - gx10-c9b9 - 2026-12-27
