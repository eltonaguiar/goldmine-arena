# pit-feasibility.md addendum 2 (2026-12-27 18:42Z-20:32Z)

This is the part of the Local VM copy of `research/pit-feasibility.md` that comes after `research/pit_probe/PIT_FEASIBILITY_ADDENDUM.md`: FX-local rebuild, drawdown gap by year, jump-name drop check, the 20:20Z dividend correction (+0.0987 not +0.2049), the H224 PIT re-read and the 20:32Z cache-seam correction.


### data_proof_fx_local rebuilt from the refreshed data_proof FX (2026-12-27 18:42Z)

After refreshing data_proof FX to 2026-12-24 (earlier today), the exchange-local copy `data_proof_fx_local/` (built by `research/fx_bar_dates/build_fx_local_dates.py`, used by the exchange-local FOREX synthesis row) was still at 2026-12-11. Rebuilt it with the lab's own script: all four pairs end 2026-12-24, weekdays only, `max_abs_value_diff` 0.0, `weekend_rows_out` 0 (manifest `data_proof_fx_local/manifest_fx_local.json`, created 2026-12-27T18:41:48Z). Backups: /tmp/data_proof_fx_local.bak.20261227T1840Z.

While verifying, I found and removed two invalid rows I had appended earlier: `GBPUSD_X` and `AUDUSD_X` 2026-12-27 rows were flat-OHLC Sunday snapshots (open=high=low=close, stamped 02:34Z / 18:29Z Sunday, before FX opens 22:00Z). Originals kept as `data_proof/{GBPUSD_X,AUDUSD_X}.csv.bak.20261227T1841Z`. The crypto 12-27 rows are real bars (non-flat) and were kept.

Note: check_synthesis_numbers.py failed once at 18:42Z only because a parallel lane was mid-bookkeeping trial 315 / H316 (livelab counter 315, synthesis written 18:12Z without the H316 row yet); synthesis and snapshot are in sync and this is not related to the FX rebuild.

### Drawdown gap by year: the roster also understates risk (2026-12-27 19:12Z)

Same series as pit_benchmark.py, per year, script `research/pit_probe/mdd_gap_by_year.py` -> `mdd_gap_by_year.json` (MDD gap = survivor MDD - PIT MDD, positive = survivor looks SAFER):

| year | PIT SR / MDD / ret | SURV SR / MDD / ret | MDD gap |
|---|---|---|---:|
| 2018 | -0.436 / -19.59% / -7.71% | -0.364 / -18.35% / -6.36% | +1.24 pp |
| 2019 | +2.207 / -6.93% / +31.02% | +2.331 / -6.39% / +31.53% | +0.54 pp |
| 2020 | +0.537 / -40.05% / +14.29% | +0.500 / -38.96% / +12.55% | +1.09 pp |
| 2021 | +2.014 / -6.24% / +30.81% | +2.139 / -5.29% / +31.84% | +0.95 pp |
| **2022** | **-0.368 / -20.85% / -10.64%** | **-0.040 / -17.08% / -3.01%** | **+3.77 pp** |
| 2023 | +1.114 / -13.00% / +15.80% | +0.989 / -11.29% / +12.82% | +1.71 pp |
| 2024 | +1.118 / -7.19% / +13.17% | +1.296 / -7.77% / +14.33% | -0.58 pp |
| 2025 | +0.745 / -16.04% / +12.14% | +0.959 / -14.29% / +15.25% | +1.75 pp |
| 2026 | +1.073 / -7.75% / +13.89% | +1.224 / -8.19% / +14.81% | -0.44 pp |

**The survivor roster looked safer in 7 of 9 years**, worst in 2022: it shows a -17.08% drawdown and -3.01% year against the true -20.85% / -10.64%. So the roster inflates not just Sharpe but the risk-adjusted story of the one crash in the window - any published arena drawdown on the survivor roster is optimistic by roughly 1-4 pp per year. Same caveat as above: 101 delisted names missing, so a lower bound.

### Robustness: dropping the jump-prone tickers barely moves the gap (2026-12-27 19:33Z)

The feasibility probe warned about ticker reuse (a delisted company's ticker later reused returns the new company's bars). The DQ pass found 14 single-bar jumps over 80% and stored the first 10 names (HIG, HUBB, LUMN, LVS, MNST, MRNA, MS, NKTR, NVR, PARA - the JSON list is truncated at 10 of 14). Dropping those 10 from the PIT universe and re-running the strict comparison (`research/pit_probe/gap_drop_jump_names.py` -> `gap_drop_jump_names.json`): PIT +0.6625 -> +0.6707, survivor unchanged +0.7526, so the gap moves from **+0.0901 to +0.0819** - 0.008, not material. Ticker reuse / corporate-event contamination is therefore not driving the measured gap (and the 4 unlisted jump names would only shrink it further by the same logic).

### CORRECTION: the +0.2049 lab-semantics gap was overstated by dividends - adjusted-open gap is +0.0987 (2026-12-27 20:20Z)

Found while re-reading H224 (20:05Z). `gap_lab_semantics.py` (and `gap_lab_validonly.py`) compared the survivor roster's **total-return** prices (`data_eq_wide` stores dividend-adjusted open/close - AAPL 2026-12-24 open 345.67 vs Yahoo raw 345.67, but 2001-01-02 0.2223 vs raw 0.2656; KO 2020-03-02 43.77 open vs raw 55.92) against the PIT universe's Yahoo **split-only** open/close. The dividend component therefore showed up as a fake PIT shortfall.

Fix: `research/pit_probe/gap_lab_semantics_adj.py` - identical code path and survivor control (reproduces +0.7939 / +205.51% to the digit) but PIT opens scaled to total return as `open * adjclose / close` (splits are already in Yahoo OHLC): **PIT +0.6952 / +174.21% vs survivor +0.7939 -> gap +0.0987** (not +0.2049). JSON in `gap_lab_semantics_adj.json`.

So the two readings of the survivorship gap are **+0.0901** (strict close-to-close) and **+0.0987** (lab benchmark semantics) - both on the same ~+0.10 scale. The earlier "+0.09 to +0.20" range is withdrawn; the standing haircut is **+0.09 to +0.10, i.e. ~+0.1 Sharpe**. The decision itself (no purchase, haircut, equity families frozen) does not change in sign or conclusion.

Side finding on the data: `data_eq_wide` vs Yahoo raw agrees to 1e-4 on 98.0% of the 1.28M overlapping bars (26,129 differ, worst 0.77% - MDT 2008-02-14), i.e. the survivor files are dividend-adjusted with minor rounding-era differences.

### Non-trial re-read: H224 residual momentum on the PIT universe (2026-12-27 20:18Z)

Question: H224 (residual momentum, top 20 of the wide roster, monthly, 5 bps/side) scored net SR **+0.8972** vs EW roster **+0.7939**, gates a, c, d PASS, gate (b) FAIL +0.1033 CI [-0.2933,+0.4673] on the survivor roster. Does it change on the point-in-time membership? Spec sealed BEFORE running: `research/pit_probe/PRE_SPEC_h224_pit.md` sha256 `98e468decafebe841745ddbac8628175b49898fab0753606b1d33e7114a9601c` (`sha256sum -c` OK after the runs, `.sealed` identical). Script `h224_pit.py`; JSON `h224_pit.json` (+ `h224_pit_clean.json`).

| Arm | Universe | OOS bars | Book SR / cum / MDD | Benchmark SR / cum | Gate (a) | Gate (b) diff CI | Gate (c) bp CI | Gate (d) pct | Verdict |
|---|---|---:|---|---|---|---|---|---|---|
| surv_control (= H224) | 198 survivors, total-return | 2,254 | +0.8972 / +330.19% / -32.43% | +0.7939 / +205.51% | PASS [+0.3904,+1.4172] | FAIL +0.1033 [-0.2933,+0.4673] | PASS +39.8 [+4.0,+78.3] | PASS 99.2 | FAIL 3/4 (reproduces H224 to the digit) |
| surv_common_bars | same, through 2026-12-17 | 2,253 | +0.8874 / +322.09% / -32.43% | +0.7888 / +202.93% | PASS [+0.3856,+1.4019] | FAIL +0.0985 [-0.2980,+0.4589] | PASS +40.5 [+4.1,+78.2] | PASS 99.2 | FAIL 3/4 |
| **pit** | S&P 500 members as of each date (593 tickers on disk, mean 438 eligible) | 2,253 | +0.6868 / +327.10% / -44.49% | +0.6863 / +169.89% | PASS [+0.2362,+1.1554] | FAIL +0.0005 [-0.4641,+0.4344] | FAIL +57.5 [-5.5,+123.3] | FAIL 81.2 | FAIL 1/4 |
| pit_clean | PIT minus 17 tickers with any >50% daily move in 2018+ | 2,253 | +0.7138 / +358.95% / -47.44% | +0.6997 / +175.09% | PASS | FAIL +0.0141 [-0.4603,+0.4646] | FAIL p 0.0585 | FAIL 85.2 | FAIL 1/4 |

PIT prices: total-return opens = open*adjclose/close, closes = adjclose; membership from `data_pit/sp500_ticker_start_end.csv`; 108 rebalances / 107 holding periods, identical dates to H224. First run (20:14Z) was discarded: I had forgotten to restrict the universe to membership on each date, which gave a fake +0.8916 benchmark; the corrected run gives +0.6863, consistent with the +0.6625/+0.6952 PIT benchmark series.

**Verdict per the sealed rule: PIT-DEPENDENT, in the direction of no edge.** H224's apparent edge (gate c PASS, gate d PASS, +0.10 SR over EW on the survivor roster) collapses on the point-in-time universe: book SR +0.6868 vs PIT benchmark +0.6863 (diff +0.0005, CI [-0.464,+0.434]), gate (c) FAIL, gate (d) FAIL. The survivor reading was mostly the inflated roster. H224 remains FAIL either way; nothing promoted, counter unchanged.

Note: the PIT run's own dividend scaling matters - with raw (split-only) PIT opens the same benchmark is +0.5826 vs +0.6863 adjusted; the survivor side is total-return so the adjusted comparison is the apples-to-apples one.

### CORRECTION 20:32Z: data_eq_wide and data_deep store dividend-adjusted OHLC; my 17:22-17:24Z append created a seam and was fixed

Found at 20:25Z while re-reading H224. `data_eq_wide` and `data_deep` store **dividend-adjusted (total-return) OHLC**, where stored `close` is the adjusted price (AAPL 2001-01-02 stored close 0.2223 vs Yahoo raw 0.2656; SPY 2004-01-02 73.223 vs raw 111.23; KO 2020-03-02 43.77 vs raw 55.92). My earlier claim that these dirs store RAW OHLC was wrong: the 17:24Z check compared today's close, where raw always equals adjclose.

**What was affected:** the 17:22Z (data_deep) and 17:24Z (data_eq_wide) append added raw Yahoo rows after 2026-12-18 (data_eq_wide) / 2026-12-14 (data_deep). For files that went ex-dividend in those days the appended rows were on the wrong scale:
- data_eq_wide: 4 of 196 files (CINF, DHR, HUM, MDT), factors 1.0020 to 1.0078.
- data_deep: 22 of 30 files (EEM, EFA, EWJ, HYG, IEF, IWM, LQD, QQQ, SHY, TLT, VNQ, XLB, XLC, XLE, XLF, XLI, XLK, XLP, XLRE, XLU, XLV, XLY), factors 1.0015 to 1.0140.
- Unaffected: data_fut (raw OHLC, close == Yahoo raw on the appended rows). data_proof stores raw OHLC with a separate `adjclose` column: the 21 skipped ETFs were not appended; the 23 files refreshed (stocks, crypto, futures, FX) have adjclose matching Yahoo's current adjclose on every historical row except 2 pre-existing crypto rows per coin (Yahoo data revisions on 2026-12-13 / today, not from my append). NOTE the 21 skipped ETFs' `adjclose` column sits on an older dividend baseline (e.g. SPY 2001-12-12 stored adjclose 72.8555 vs Yahoo 72.6188), so their stored total-return series is internally consistent but ends 2026-12-11.

**Fix:** for each file `k = stored_last_close / yahoo_adjclose(last date)`; each appended row was rewritten as `open/high/low * (adjclose/close) * k` and `close = adjclose * k`. Pre-append rows are byte-identical to the original backups. New backups `*.csv.bak.20261227T2030Z` hold the pre-fix rows; the original `*.csv.bak.20261227T1722Z|T1724Z` hold the pre-append files. Log `/tmp/fix_seam_log.json` (VM only).

**Verification:** 226 files checked, 0 bad OHLC rows; appended-row close returns match Yahoo adjclose returns to 4.5e-8; ratio spread across the last 6 bars <= 5.2e-8 on every file.

**Re-checks after the fix:**
- H224 survivor control re-run: unchanged (book SR 0.8972, bench 0.7939, gate b +0.1033 [-0.2933,+0.4673], 0 look-ahead mismatches) - identical to the H224 record.
- H316 re-run on the fixed data_deep (output only to /tmp, original files NOT modified): book net SR 0.7432 / +129.86% / MDD -23.91% vs EW-27 +0.7661 / +121.80%; (a) PASS, (b) FAIL -0.0229 [-0.2235,+0.1507], (c) FAIL +22.19 bp [-28.80,+75.51], (d) FAIL 40.4 pct -> FAIL 1 of 4, same verdict as recorded (0.7395 / 0.7627 before the fix).
- H317 re-run (output to /tmp only): identical to the record (0.8082 vs 0.9501). Its data_proof inputs were not touched by this fix.

Lesson: never judge a cache's adjustment convention from its last close (raw == adjclose on the last bar); compare a historical bar.
