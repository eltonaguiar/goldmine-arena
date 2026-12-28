# PIT feasibility addendum 6 - the standing haircut under all-spans membership (2026-12-28 12:55Z)

### Convention check: the standing PIT haircut under all-spans membership (2026-12-28 12:55Z)

The recorded haircut (+0.0901 strict close-to-close) came from `pit_benchmark.py`, whose membership loader kept only each ticker's LAST S&P 500 span. Re-ran the same measurement with ALL spans (`research/pit_probe/pit_benchmark_allspans.py`, same code otherwise; original script and `pit_benchmark.json` untouched, `cmp` against `.bak.20261228T1255Z` OK):

| Arm | Sharpe | Cum |
|---|---:|---:|
| Survivor EW roster | +0.7526 | +205.5% (same roster book) |
| PIT EW S&P 500, last span only (record) | +0.6625 | |
| PIT EW S&P 500, all spans | **+0.6635** | |
| Gap (survivor - PIT) | **+0.0901** record / **+0.0891** all spans | |

2,253 OOS bars 2018-01-02..2026-12-18 in both runs; mean held 452.9 (record) vs 453.8 (all spans) tickers. **The haircut is essentially unchanged (+0.0891 vs +0.0901): about +0.10 Sharpe is a data fact about the survivor-only roster, not a membership-convention artifact.** Output `research/pit_probe/pit_benchmark_allspans.json`.
