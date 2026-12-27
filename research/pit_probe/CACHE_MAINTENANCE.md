# Cache maintenance note (2026-12-27)

- `refresh.sh` ages only `data/*.csv` (`find data -maxdepth 1 -name '*.csv' -exec touch -d '7 hours ago' {} +`), so every other cache stays stale until something else rewrites it.
- Staleness sweep (`data_staleness_2026-12-27.json`): data 2026-12-21 (newest 12-27), data_eq_wide 12-21, data_deep 12-14, data_proof 12-11 (FX refreshed), data_proof_fx_local/data_fund/data_fut 12-11, data_60m 12-22, data_binance* 12-21..12-24.
- Append-only refreshes done on 2026-12-27 with backups and integrity checks (0 issues):
  - data_proof FX majors (`fx_append_verify.json`)
  - data_proof 35 files, data_fut 24 (`cache_refresh_2026-12-27.json`, `cache_refresh_2026-12-27_fut.json`) - futures need the `_F` -> `=F` Yahoo mapping (`CL_F` = `CL=F`)
  - data_deep 30 (`cache_refresh_data_deep_2026-12-27.json`), data_eq_wide 196 (`cache_refresh_data_eq_wide_2026-12-27.json`)
- **21 data_proof ETFs were skipped on purpose** (SPY, QQQ, TLT, IEF, HYG, ...): those files store adjusted OHLC and a dividend has occurred since their last bar, so appending new adjusted rows would mix two price scales. A consistent refresh means refetching the full history, which changes historical rows and breaks reproducibility of past trials - a decision for the person, not a routine step.
- Yahoo chart API note: always use explicit `period1`/`period2`; `range=max` silently downsamples to ~165 bars.
