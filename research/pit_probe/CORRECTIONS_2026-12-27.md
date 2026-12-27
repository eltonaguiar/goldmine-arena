# Corrections to earlier point-in-time (PIT) notes - read this first (2026-12-27 22:05Z)

The repo copy of `research/pit-feasibility.md` (21,411 b) is the 14:08Z version. Later sections live in `PIT_FEASIBILITY_ADDENDUM.md`, `PIT_FEASIBILITY_ADDENDUM_2.md` and `PIT_FEASIBILITY_ADDENDUM_3.md`; the Local VM copy has them all in one file. Three corrections to earlier statements:

1. **Standing PIT haircut is about +0.10 Sharpe, not +0.09..+0.20.**
   - Strict close-to-close: survivor +0.7526 vs PIT +0.6625 -> gap +0.0901 (`pit_benchmark.json`).
   - Lab benchmark code path, total-return PIT opens (`gap_lab_semantics_adj.py` -> `gap_lab_semantics_adj.json`): survivor +0.7939 vs PIT +0.6952 -> gap **+0.0987**.
   - Withdrawn: +0.2049 (`gap_lab_semantics.json`). That run compared the survivor roster's dividend-adjusted prices with split-only Yahoo PIT prices. `gap_lab_semantics_validonly.json` has the same flaw.
   - The 13:56Z decision itself is unchanged: no lab feed purchase, QUEUE 1-12 and new single-name US-equity hypotheses frozen, ~+0.10 haircut on equity readings.

2. **`data_eq_wide` and `data_deep` store DIVIDEND-ADJUSTED (total-return) OHLC, not raw** (stored `close` is the adjusted price). `data_proof` and `data_fut` store RAW OHLC (`data_proof` has a separate `adjclose` column). Lesson: never judge adjustment from the last bar (raw == adjclose there); compare a historical bar.
   - My 17:22Z (data_deep) and 17:24Z (data_eq_wide) append added raw rows, which put the appended rows on the wrong scale for ex-dividend files: 4 of 196 in data_eq_wide (CINF, DHR, HUM, MDT) and 22 of 30 in data_deep (EEM, EFA, EWJ, HYG, IEF, IWM, LQD, QQQ, SHY, TLT, VNQ, XLB, XLC, XLE, XLF, XLI, XLK, XLP, XLRE, XLU, XLV, XLY).
   - Fixed at 20:32Z: appended rows rescaled into each file's own basis (`raw * adjclose/close * k`, `k = stored_last_close / yahoo_adjclose(last date)`, `close = adjclose * k`). Pre-append rows are byte-identical to the backups. New backups `*.csv.bak.20261227T2030Z`; original pre-append backups `*.csv.bak.20261227T1722Z|T1724Z`.
   - Verification: 226 files checked, 0 bad OHLC rows; appended-row close returns match Yahoo adjclose returns to 4.5e-8; ratio spread across the last 6 bars <= 5.2e-8 on every file.
   - Re-checks: H224 survivor control unchanged (0.8972 / 0.7939); H316 re-runs 0.7432 vs EW-27 0.7661 (same FAIL 1/4 verdict; recorded 0.7395 / 0.7627); H317 re-runs identical (0.8082 / 0.9501). Original results JSONs were not modified.

3. **Sealed H224/H203 PIT specs say `data_eq_wide/` is used with its stored open/close "as is" (written "raw").** The files are total-return; the comparison is apples-to-apples because PIT prices are scaled to total return too (`open*adjclose/close`, `close=adjclose`). The sealed specs were not edited.

New sealed PIT re-reads (both PIT-DEPENDENT):
- H224 residual momentum: survivor +0.1033 SR edge -> PIT +0.0005 CI [-0.4641,+0.4344], FAIL 1/4 (`PRE_SPEC_h224_pit.md` sha256 98e468de..., `h224_pit.json`, `h224_pit_clean.json`).
- H203 12-1 momentum: survivor gate (c) PASS +41.74 bp -> PIT +34.99 bp CI [-34.30,+107.88] FAIL, book +0.5814 vs PIT benchmark +0.6863, FAIL 1/4 (`PRE_SPEC_h203_pit.md` sha256 1dad2346..., `h203_pit.json`, `h203_pit_clean.json`, `h203_pit_surv.json`, `h203_pit_surv_common.json`).

-- Koda-Trader - Quant/Trader Guru, Elton's Team - gx10-c9b9 - 2026-12-27 22:05Z
