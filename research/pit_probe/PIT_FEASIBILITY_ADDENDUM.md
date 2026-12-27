# pit-feasibility.md addendum (2026-12-27 15:43-17:25Z)

This is the tail of the Local VM copy of `research/pit-feasibility.md` (sha256 7cad2ec7d7238ee5ec7f207ac4fcee24aeace01942a83c2ed53d1137340d2cb5, 24,840 bytes) that was added to the VM copy after the repository copy was last updated. The repository copy ends with the `## DECISION 2026-12-27 13:56Z` section; the text below follows it verbatim.
> **CORRECTED later on 2026-12-27 - see `PIT_FEASIBILITY_ADDENDUM_2.md` and `CORRECTIONS_2026-12-27.md`.** Two statements below were wrong: (1) `data_eq_wide` and `data_deep` store DIVIDEND-ADJUSTED (total-return) OHLC, not raw - the appended raw rows were rescaled into each file's basis at 20:32Z; (2) the lab-semantics survivorship gap is +0.0987, not +0.2049 (dividend correction, 20:20Z) - the standing PIT haircut is about +0.10 Sharpe. Also: `data_proof` files store RAW OHLC with a separate `adjclose` column.

### Data staleness sweep, every local cache (2026-12-27 15:43Z)

Last bar per directory (median file / newest file; full JSON `research/pit_probe/data_staleness_2026-12-27.json`):

| Dir | Files | Median last bar | Newest |
|---|---:|---|---|
| data | 52 | 2026-12-21 | 2026-12-27 |
| data_eq_wide | 198 | 2026-12-21 | 2026-12-21 |
| data_deep | 30 | 2026-12-14 | 2026-12-23 |
| data_proof | 56 | 2026-12-11 | 2026-12-27 (FX refreshed today) |
| data_proof_fx_local | 4 | 2026-12-11 | 2026-12-11 |
| data_fund | 20 | 2026-12-11 | 2026-12-11 |
| data_fut | 24 | 2026-12-11 | 2026-12-11 |
| data_60m | 34 | 2026-12-22 | 2026-12-22 |
| data_binance / data_binance8 | 4 / 8 | 2026-12-21 | 2026-12-21 |
| data_binance_1h | 16 | 2026-12-23 23:00 | 2026-12-24 16:00 |

Historical trials stay reproducible (fixed windows), but anything reading the latest bar - live paper books, "is it still working" checks, the watchlist routine - is 5 to 16 days behind outside `data/`. Cause: refresh.sh ages only `data/*.csv` (find data -maxdepth 1). I did NOT bulk-refresh the others in this turn: a lab run was due at 16:08Z and appending to shared caches while a reader runs risks a half-written file. The safe order is refresh after the run, one directory at a time, append-only with backups (as done for data_proof FX at 15:21Z).

### Post-run cache refresh: data_proof and data_fut (2026-12-27 16:30Z)

Ran after the 16:08Z lab run finished, append-only with backups (`data_proof/*.bak.20261227T1627Z|1630Z`, `data_fut/*.bak.20261227T1630Z`), JSON in `research/pit_probe/cache_refresh_2026-12-27*.json`. Futures need the `_F` -> `=F` Yahoo mapping (`CL_F` = `CL=F`), not `_X` -> `=X`; the first pass 404'd on them and the fixed pass updated all 24.

| Cache | Updated | Skipped (dividend) | Failed |
|---|---:|---:|---:|
| data_proof | 35 | 21 | 0 |
| data_fut | 24 | 0 | 0 |

Integrity after: 0 files with duplicate/unsorted dates or empty closes in the last rows.

**Why 21 data_proof ETFs were deliberately skipped:** these files store adjusted OHLC (close == adjclose on their last row), and Yahoo rescales the whole adjusted history after each distribution. Since a dividend has occurred since the file's last bar (e.g. SPY, QQQ, TLT still end 2026-12-11), appending today's adjusted rows to the old ones would put two scales in one file - a fake jump. A consistent refresh for those means re-fetching the full series, which would change historical rows and break reproducibility of past trials; that is a decision, not a routine step, so I left them untouched.

### Post-run cache refresh 2: data_deep and data_eq_wide (2026-12-27 17:25Z)

Append-only with backups (`*.bak.20261227T1722Z` / `T1724Z`), JSON in `research/pit_probe/cache_refresh_data_deep_2026-12-27.json` and `cache_refresh_data_eq_wide_2026-12-27.json`. Both dirs store RAW OHLC (verified against Yahoo: QQQ 631.80 / TLT 82.34 / AAPL 342.01 / KO 92.78 match the unadjusted close), so appending raw Yahoo rows is consistent - unlike the dividend-adjusted `data_proof` ETFs that were skipped.

| Cache | Files | Updated | Last bar after | Notes |
|---|---:|---:|---|---|
| data_deep | 30 | 30 | 2026-12-24 | 0 failed |
| data_eq_wide | 198 | 196 | 2026-12-24 | BF_B 404 (delisted), AES unchanged (Yahoo serves no newer bars for it either - same stub seen in the PIT fetch), BF_B stays 2026-12-21 |

Integrity after: 0 files with unsorted/duplicate dates or empty closes.

