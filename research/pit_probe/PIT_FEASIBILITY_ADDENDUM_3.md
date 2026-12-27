# pit-feasibility.md addendum 3 (2026-12-27 21:10Z)

Continuation of `PIT_FEASIBILITY_ADDENDUM_2.md`: the H203 12-1 momentum re-read on the PIT universe.

### Non-trial re-read: H203 12-1 momentum on the PIT universe (2026-12-27 21:10Z)

Question: H203 (12-1 skip-month momentum, top 20 of the wide roster, monthly, 5 bps/side) scored net SR **+0.8249** vs EW roster **+0.7939**, gates (a) and (c) PASS, (b) and (d) FAIL (gate b +0.0310 CI [-0.3597,+0.3689]; gate c +41.74 bp CI [+8.15,+77.20]; gate d 90.6 pct) on the survivor roster. It is the lab's strongest equity selection signal and the parent of H224. Spec sealed BEFORE running: `research/pit_probe/PRE_SPEC_h203_pit.md` sha256 `1dad23464d3abb386af0d89f93143722e4f6daf818834a828c0292daad36220c` (`sha256sum -c` OK after the runs, `.sealed` identical). Script `h203_pit.py` -> `h203_pit.json`, `h203_pit_clean.json`, `h203_pit_surv.json`, `h203_pit_surv_common.json`.

| Arm | Universe | OOS bars | Book SR / cum / MDD | Benchmark SR / cum | Gate (a) | Gate (b) diff CI | Gate (c) bp CI | Gate (d) pct | Verdict |
|---|---|---:|---|---|---|---|---|---|---|
| surv_control (= H203) | 198 survivors, total-return | 2,254 | +0.8249 / +322.90% / -32.65% | +0.7939 / +205.51% | PASS [+0.3509,+1.3117] | FAIL +0.0310 [-0.3597,+0.3689] | PASS +41.74 [+8.15,+77.20] | FAIL 90.6 | FAIL 2/4 (reproduces H203 to the digit) |
| surv_common_bars | same, through 2026-12-17 | 2,253 | +0.8150 / +314.17% / -32.65% | +0.7888 / +202.93% | PASS [+0.3485,+1.2958] | FAIL +0.0262 [-0.3630,+0.3774] | PASS +41.74 [+7.83,+76.94] | FAIL 89.8 | FAIL 2/4 |
| **pit** | S&P 500 members as of each date (591 tickers on disk, mean 438 eligible) | 2,253 | +0.5814 / +235.94% / -47.14% | +0.6863 / +169.89% | PASS [+0.1399,+1.0378] | FAIL -0.1049 [-0.5748,+0.3144] | FAIL +34.99 [-34.30,+107.88] | FAIL 46.6 | FAIL 1/4 |
| pit_clean | PIT minus 17 tickers with any >50% daily move in 2018+ | 2,253 | +0.5945 / +247.81% / -47.83% | +0.6997 / +175.09% | PASS [+0.1479,+1.0596] | FAIL -0.1051 [-0.5790,+0.3175] | FAIL +37.37 [-34.45,+114.82] | FAIL 48.0 | FAIL 1/4 |

PIT prices: total-return opens = open*adjclose/close, closes = adjclose; membership from `data_pit/sp500_ticker_start_end.csv`; 108 rebalances / 107 holding periods, same dates as H224. Determinism: running `h203_pit.py both` twice gives byte-identical JSON; `h203_pit.py pit_clean` gives byte-identical JSON.

**Verdict per the sealed rule: PIT-DEPENDENT.** On the point-in-time universe H203's gate (c) forecast content is no longer significant (+34.99 bp CI [-34.30,+107.88], p 0.2038; survivor +41.74 bp CI [+8.15,+77.20]) and the book's Sharpe falls below the PIT benchmark (+0.5814 vs +0.6863, diff -0.1049). The pass pattern changes from (a,c) to (a) only. H203 remains FAIL either way; nothing promoted, counter unchanged. Together with H224 (residual momentum, PIT +0.0005 vs survivor +0.1033) this says the survivor-roster tilt evidence for cross-sectional momentum on the wide equity roster does not survive point-in-time membership.
