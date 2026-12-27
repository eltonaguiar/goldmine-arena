# Survivorship audit - measured, not assumed (2026-12-27)

The lab benchmarks every equity book against a roster of **today's** S&P 500 members (197 of its 198 names were already members on 2018-01-02). This page measures how much that survivor list inflates results, using a Yahoo-only point-in-time (PIT) S&P 500 series built today.

## The headline number

| Series (OOS 2018-01-02 .. 2026-12-18, 2,253 bars) | Sharpe | Cum | CAGR | MDD |
|---|---:|---:|---:|---:|
| PIT equal-weight S&P 500 (members as of each date) | **+0.6625** | +170.39% | 11.77% | -40.05% |
| Survivor roster (198 names) | **+0.7526** | +202.58% | 13.18% | -38.96% |
| SPY buy-hold (sanity) | +0.7403 | +199.65% | | |

**The survivor roster overstates OOS Sharpe by about 0.10** (two readings below: +0.0901 strict, +0.0987 lab benchmark semantics) **and cumulative return by 32-76 pp.** This is a lower bound: 593 of the 694 membership tickers overlapping 2018+ were fetched (101 delisted/renamed names Yahoo no longer serves).

## Two readings of the same gap

| Reading | Survivor | PIT | Gap |
|---|---:|---:|---:|
| Strict close-to-close, daily rebalance (`pit_benchmark.py`) | +0.7526 | +0.6625 | **+0.0901** |
| The lab's own benchmark code path, reproduced exactly (`gap_lab_semantics.py`; matches the stored +0.7939 / +205.51% to the digit) - **SUPERSEDED**: PIT opens were split-only vs the survivor's dividend-adjusted prices | +0.7939 | +0.5890 | **+0.2049** (withdrawn) |
| Same, with PIT opens scaled to total return `open*adjclose/close` (`gap_lab_semantics_adj.py`) | +0.7939 | +0.6952 | **+0.0987** |

Both valid readings agree at ~+0.10 (close-to-close vs open-to-open benchmark). SPY over the same window: +0.6843 open-to-open (+0.7403 close-to-close) - the PIT equal-weight index trails SPY, the survivor roster beats it.

## Why it is trustworthy

1. **Per year:** the gap is positive in 7 of 9 years (2018-2026). Worst in 2022: survivor Sharpe -0.040 vs PIT -0.368 - the roster barely lost in the bear year because the names that died are missing.
2. **Sensitivity:** each 1 bp/day difference in the missing names' return moves the gap by 0.0127 Sharpe; erasing +0.090 needs them to return 7.1 bp/day more, sustained. Missing names are mostly acquired or bankrupt companies, so a wider gap is at least as likely.
3. **Sanity:** the PIT series sits just below SPY (+0.66 vs +0.74) as an equal-weight index should.
4. **Era check:** the same strict script on 2007-2017 gives a gap of only +0.0297 (survivor +0.6696 vs PIT +0.6399), i.e. the OOS-era +0.0901 is the larger, more conservative figure - though Yahoo covers only ~62% of members pre-2018, so that earlier series is thinner.
5. **Same-methodology cross-check:** reproducing the lab's own benchmark code exactly (+0.7939 / +205.51% stored) and applying it to the PIT universe on a total-return basis gives +0.6952 / +174.21% -> a **+0.0987** gap (20:20Z correction; the earlier +0.2049 used split-only PIT opens against dividend-adjusted survivor prices).

## What it means for verdicts

- Gate (b) (book vs benchmark) compares against the inflated benchmark, so **every gate (b) FAIL is conservative and stands**; a PASS is harder than it should be (the only one, H218, is crypto and unaffected).
- Gate (a) (book vs zero) PASSes inherit the inflation alone - read future equity ones with the ~+0.10 haircut in mind.
- The arena's published equity headline numbers are built on the same roster.

## Three re-reads on the PIT universe (specs sealed before running)

| Question | PIT result | Survivor result | Verdict |
|---|---|---|---|
| Does the 90%/252-day drawdown throttle help? (H296) | +0.6622 -> +0.4853 (**-0.1769**) | +0.7523 -> +0.6953 (-0.0570) | **PIT-ROBUST** - it hurts; cash months average -2.8% (it sells dips) |
| Does Trend 10/200 beat holding? (arena's best survivor) | +0.6142 vs +0.6622 (**-0.0480**) | +0.6638 vs +0.7523 (-0.0885) | **PIT-ROBUST** - it does not; it only cuts MDD (~5 pp) |
| Does H224 residual momentum (top 20, monthly) beat EW? | +0.6868 vs +0.6863 (**+0.0005**, CI [-0.464,+0.434], FAIL 1/4) | +0.8972 vs +0.7939 (+0.1033, gates a,c,d PASS, b FAIL) | **PIT-DEPENDENT** - the edge collapses on the PIT universe |

All spec hashes were re-verified with `sha256sum -c` after the runs.

## The only 4-of-4 PASS (H218) against real costs

H218 is crypto, so survivorship does not touch it - but cost does. Re-running its own script with only the fee changed (originals hash-verified untouched, spec sealed):

| bps/side | seeds passing all four gates (of 11) |
|---|---:|
| 5 | 11 |
| 7.5 | 11 |
| 10 | 4 |
| 20 | 0 (gate b fails) |

Its edge over EW-4 survives to roughly 8-9 bps per side; at realistic crypto spot costs (>=10 bps) it is not distinguishable from holding the 4-coin basket.

## Files

- Fetch: `research/pit_probe/pit_fetch_yahoo.py` -> `data_pit/yahoo/` (694 tickers targeted), status `yahoo_fetch_status.json`
- Benchmark: `research/pit_probe/pit_benchmark.py` -> `pit_benchmark.json`, sensitivity in `gap_sensitivity.json`
- Throttle re-read: `PRE_SPEC_dd_throttle_pit.md` (sha `9e61cbf6...`) -> `dd_throttle_pit.py` -> `dd_throttle_pit.json`
- Trend re-read: `PRE_SPEC_trend10200_pit.md` (sha `0c359264...`) -> `trend10200_pit.py` -> `trend10200_pit.json`
- H224 re-read on the PIT universe: `PRE_SPEC_h224_pit.md` (sha `98e468de...`) -> `h224_pit.py` -> `h224_pit.json`, `h224_pit_clean.json`
- Narrative record: `research/pit-feasibility.md`; COMS notes `koda-survivorship-gap-*`, `koda-*-pit-reread-*`
- Folder index with every file and its number: `research/pit_probe/README.md`

## Next if wanted

A paid delisted-inclusive feed (EODHD EOD Historical, ~$19.99/mo) covers the 101 missing names and turns the lower bound into the true gap. That decision is the person's.
