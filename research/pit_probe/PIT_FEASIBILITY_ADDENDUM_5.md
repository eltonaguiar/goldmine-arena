# PIT feasibility addendum 5 - membership-span convention check for H203/H224 (2026-12-27 23:52Z)

### Convention check: H203 and H224 PIT loaders used the last membership span only (2026-12-27 23:52Z)

`data_pit/sp500_ticker_start_end.csv` can have several rows per ticker (52 tickers join, leave and re-join the S&P 500). The `h203_pit.py` / `h224_pit.py` loaders built `mem[ticker] = (start, end)` in file order, so only the LAST span counted. The H226 re-read (`h226_pit.py`) reads ALL spans, and its `pit_lastspan` arm showed the two conventions give the same verdict. To make sure the earlier two verdicts do not depend on that convention, copies `research/pit_probe/h203_pit_allspans.py` and `h224_pit_allspans.py` (same code, loaders return every span) were run on the PIT universe; the original scripts and JSONs were not modified (`cmp` against `.bak.20261227T2350Z` OK).

| Trial | Arm | Book SR / cum / MDD | PIT benchmark SR / cum | Gate (a) | Gate (b) diff CI | Gate (c) | Gate (d) pct | Verdict |
|---|---|---|---|---|---|---|---|---|
| H203 | original (last span only) | +0.5814 / +235.94% / -47.14% | +0.6863 / +169.89% | PASS [+0.1399,+1.0378] | FAIL -0.1049 [-0.5748,+0.3144] | FAIL +34.99 bp [-34.30,+107.88] | FAIL 46.6 | FAIL 1/4 |
| H203 | all spans (`h203_pit_allspans.json`) | +0.5814 / +235.94% / -47.14% | +0.6844 / +168.99% | PASS [+0.1399,+1.0378] | FAIL -0.1031 [-0.5719,+0.3151] | FAIL +35.19 bp [-33.77,+108.04] | FAIL 45.8 | FAIL 1/4 |
| H224 | original (last span only) | +0.6868 / +327.10% / -44.49% | +0.6863 / +169.89% | PASS [+0.2362,+1.1554] | FAIL +0.0005 [-0.4641,+0.4344] | FAIL +57.5 bp (p 0.0655) | FAIL 81.2 | FAIL 1/4 |
| H224 | all spans (`h224_pit_allspans.json`) | +0.6829 / +322.94% / -44.49% | +0.6844 / +168.99% | PASS [+0.2316,+1.1543] | FAIL -0.0015 [-0.4678,+0.4318] | FAIL +56.8 bp (p 0.069) | FAIL 84.2 | FAIL 1/4 |

All-spans runs: 591 tickers, mean eligible 439.7 (vs 438.0), 2,253 OOS bars 2018-01-02..2026-12-17, no-look-ahead 200 re-checks 0 mismatches; both JSONs byte-identical on a second run (`h203_pit_allspans.json` sha256 `e8b02c87...`, `h224_pit_allspans.json` sha256 `c0b10543...`). **Verdict: both PIT-DEPENDENT conclusions stand unchanged** under the all-spans convention.
