# PIT probe folder - index (2026-12-27)

Everything here supports the survivorship audit: how much the lab's survivor-only equity roster inflates results, measured against a Yahoo-only point-in-time S&P 500 series.

## Data
- `pit_fetch_yahoo.py` -> `data_pit/yahoo/<TICKER>.csv` (593 of 694 membership tickers overlapping 2018+; 101 are delisted/renamed names Yahoo no longer serves), status `yahoo_fetch_status.json`, quality `yahoo_dq.json` (19 tickers under 250 bars, refetch-verified unavailable).
- `stooq_probe.py` / `stooq_probe.json` - the free alternative, blocked by a JavaScript proof-of-work gate (not bypassed).

## Measurements
| File | What it shows |
|---|---|
| `roster_survivorship.json` | The 198-name roster is today's index list: 197 members on 2018-01-02, 187 on 2002-01-02 |
| `pit_benchmark.json` | Strict close-to-close: survivor +0.7526 vs PIT +0.6625 -> gap **+0.0901** (2018-2026) |
| `pit_benchmark_IS.json` | Same for 2007-2017: +0.6696 vs +0.6399 -> +0.0297 (only 62% of members covered there) |
| `pit_benchmark_allspans.json` | Strict gap with ALL membership spans per ticker (2026-12-28): PIT +0.6635 vs survivor +0.7526 -> gap **+0.0891** (record +0.0901) - the ~+0.10 haircut is not a span-convention artifact |
| `gap_lab_semantics.json` | The lab's own benchmark code path, reproduced exactly (+0.7939/+205.51%): PIT +0.5890 -> gap **+0.2049** - **SUPERSEDED 20:20Z**, PIT opens were split-only vs the survivor's dividend-adjusted prices |
| `gap_lab_semantics_adj.json` | CORRECTED lab-semantics gap, PIT opens scaled by adjclose/close: PIT +0.6952/+174.21% -> gap **+0.0987** |
| `h224_pit.json` | H224 residual momentum re-read (spec sealed, `PRE_SPEC_h224_pit.md`): survivor control reproduces H224 (+0.8972 vs +0.7939); PIT book +0.6868 vs PIT bench +0.6863 -> PIT-DEPENDENT, FAIL 1/4 |
| `h224_pit_clean.json` | PIT minus 17 tickers with any >50% daily move: book +0.7138 vs bench +0.6997, FAIL 1/4 |
| `h203_pit.json` | H203 12-1 momentum re-read (spec sealed, `PRE_SPEC_h203_pit.md`): survivor control reproduces H203 (+0.8249 vs +0.7939, gate c +41.74 bp PASS); PIT book +0.5814 vs PIT bench +0.6863 -> gate c FAIL +34.99 bp [-34.30,+107.88], gate d FAIL 46.6 -> PIT-DEPENDENT, FAIL 1/4 |
| `h203_pit_clean.json` | PIT minus 17 tickers with any >50% daily move: book +0.5945 vs bench +0.6997, FAIL 1/4 |
| `h203_pit_surv.json`, `h203_pit_surv_common.json` | Survivor control on H203's exact calendar, and the same survivor roster on the PIT run's 2,253 bars (+0.8150 vs +0.7888, gate c +41.74 bp PASS) |
| `gap_lab_semantics_validonly.json` | Same restricted to members trading that day - identical, so not a stale-price artifact |
| `h226_pit.json` | H226 wide-roster minimum-variance re-read (spec sealed, `PRE_SPEC_h226_pit.md`): survivor control reproduces H226 (+0.6692 vs +0.7939, gates a,c PASS; b,d FAIL); PIT book +0.6818 vs PIT bench +0.6860, gate c vol diff +0.0590 [+0.0474,+0.0713] PASS, gate d 83.8 pct FAIL -> **PIT-ROBUST**, FAIL 2/4 |
| `h226_pit_lastspan.json` | Same PIT universe with last membership span only: +0.6707 vs +0.6878, gate c PASS, FAIL 2/4 (unchanged) |
| `h226_pit_clean.json` | PIT minus 17 tickers with any >50% daily move: +0.7599 vs +0.7013, gate c PASS, gate d PASS 96.2 (p 0.0399), gate b FAIL -> FAIL 3/4 (post-hoc exclusion, not a gate result) |
| `h226_pit_surv_common.json` | Survivor roster on the PIT run's 2,253 bars: +0.6631 vs +0.7888, gates a,c PASS; b,d FAIL |
| `h203_pit_allspans.json` | H203 re-run with ALL membership spans per ticker (52 tickers have >1 span; the original loaders kept only the last span): book +0.5814 vs PIT bench +0.6844, gates a PASS; b,c,d FAIL -> still PIT-DEPENDENT, FAIL 1/4 |
| `h224_pit_allspans.json` | H224 re-run with ALL membership spans: book +0.6829 vs PIT bench +0.6844, gate a PASS; b,c,d FAIL -> still PIT-DEPENDENT, FAIL 1/4 |
| `gap_sensitivity.json` | Erasing the gap needs the missing 101 names to beat the included ones by **7.1 bp/day** |
| `dd_throttle_pit.json` | H296's drawdown throttle re-read: PIT **PIT-ROBUST** (hurts on both universes) |
| `trend10200_pit.json` | Trend 10/200 re-read: PIT **PIT-ROBUST** (loses to holding on both) |
| `h218_cost_10/20_results.json`, `h218_cost_seed_summary.json`, `h218_cost75_seed_summary.json` | H218 cost work: 11/11 seeds at 5 and 7.5 bps, 4/11 at 10 bps, gate (b) FAIL at 20 bps |
| `gap_drop_jump_names.json` | Dropping the 10 jump-prone PIT tickers moves the strict gap +0.0901 -> +0.0819 (ticker reuse is not driving it) |
| `gate_binding_scan.json` | All 230 stored trials scored per gate: gate (b) passed 1 of 196, median book-minus-benchmark SR -0.0876, 8 trials lost only (b) |

## Sealed specs (sha256 in the matching `.sha256` file, `.sealed` copy identical)
- `PRE_SPEC_dd_throttle_pit.md` `9e61cbf6...`
- `PRE_SPEC_trend10200_pit.md` `0c359264...`
- `PRE_SPEC_h218_cost.md` `8c0ffb77...`
- `PRE_SPEC_h218_cost_seed.md` `f6712c48...`
- `PRE_SPEC_h224_pit.md` `98e468de...` (H224 residual-momentum re-read on the PIT universe)
- `PRE_SPEC_h203_pit.md` `1dad2346...` (H203 12-1 momentum re-read on the PIT universe)
- `PRE_SPEC_h226_pit.md` `3ae6bf25...` (H226 wide-roster min-variance book re-read on the PIT universe)
- `h218_originals.sha256` - the H218 originals, checked unchanged after every cost run.

Narrative record: `research/pit-feasibility.md`. All paper research; no real-money orders.

Standing survivorship haircut on single-name US-equity readings vs the survivor roster: **about +0.10 Sharpe** (20:20Z correction; the earlier +0.09..+0.20 range was withdrawn).

Terminology note: the sealed `PRE_SPEC_h224_pit.md` and `PRE_SPEC_h203_pit.md` say `data_eq_wide/` is used with its stored open/close "as is" (written "raw open/close"). The files are dividend-adjusted (total-return) OHLC - the comparison is apples-to-apples because PIT prices are scaled to total return too (`open*adjclose/close`, `close=adjclose`). The specs are sealed and were not edited.

Note on `*_allspans.py` (2026-12-27 23:52Z): the `h203_pit_allspans.py` and `h224_pit_allspans.py` copies are the sealed scripts changed only in three places - `load_members()` keeps every membership span per ticker instead of only the last, `in_universe()` checks any span, and the output path is `<name>_allspans.json` so the original results are never overwritten. They are a convention check, not new sealed specs; the original sealed scripts and JSONs are byte-identical to their `.bak.20261227T2350Z` backups.
