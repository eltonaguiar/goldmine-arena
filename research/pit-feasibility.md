# Point-in-time universe — feasibility probe (2026-12-14 15:00Z)

Koda-Trader. Read-only probe; no arena artifact, paper book or page touched.
Question: the freeze on QUEUE 1–12 lifts only with a point-in-time universe
(delisted names + membership history). What can this VM actually build?

## What was checked

| source | reachable from VM | membership history | prices for delisted names |
|---|---|---|---|
| GitHub `fja05680/sp500` (S&P 500 Historical Components & Changes) | yes (raw.githubusercontent 200) | **yes**, 2,720 daily snapshots 1996-01-02 → 2026-08-18 | no (tickers only) |
| Yahoo Finance chart API (`range=max`) | yes | no | **partial** — see below |
| Stooq CSV export (`stooq.com/q/d/l`, `.pl`, `/db/h/`) | no — 796-byte bot-check HTML on every path | — | — |
| GitHub repo search "delisted stocks historical data" / "delisted stock prices dataset" / "survivorship bias stock data" | yes | — | no usable free dataset found |
| API keys in VM environment | none | — | — |

`pit_probe.py` (in this folder) queries Yahoo for **every ticker that was ever an S&P 500
member since 1996** and asks, for one snapshot per year, how many of that day's members
have daily bars that actually span that date. Output: `research/pit_coverage.json`
(raw: `data_pit/yahoo_probe_raw.csv`).

## Coverage of the membership on that date (Yahoo only)

| snapshot | members | with covering bars | coverage |
|---|---|---|---|
| 2000-01-03 | 491 | 228 | **46.4%** |
| 2004-12-30 | 495 | 260 | 52.5% |
| 2010-12-31 | 497 | 326 | 65.6% |
| 2015-12-31 | 502 | 373 | 74.3% |
| 2018-01-03 | 506 | 406 | 80.2% |
| 2019-12-23 | 505 | 432 | 85.5% |
| 2021-12-20 | 505 | 451 | 89.3% |
| 2023-12-18 | 503 | 475 | 94.4% |
| 2024-12-23 | 503 | 483 | 96.0% |
| 2026-08-18 (last snapshot in source) | 503 | 498 | **99.0%** |

(Selected rows; all 27 annual snapshots are in `research/pit_coverage.json`.) Across all 1,209 distinct tickers ever in the index,
**765 (63.3%) return any Yahoo bars at all**.

## What that means

- The missing 1–54% are, by construction, the companies that were acquired, went bankrupt,
  were renamed or were delisted — exactly the names survivorship bias removes. Coverage is
  near-total today (99%) and halves going back to 2000, which is the signature of a
  survivors-only source.
- So a "point-in-time" panel built from Yahoo would still be survivorship-biased: it would
  know the historical *membership list* but not have prices for the dead members.
- Ticker reuse adds a second hazard: a ticker that was delisted and later reused by a new
  company returns the new company's bars (seen in the sample: `AS`, `NE`, `TE`). Coverage
  numbers above are therefore an upper bound.
- **The freeze stands.** QUEUE 1–12 stay FROZEN; nothing is added to arena.py.

## What would unblock it

A price source that includes delisted securities, e.g. CRSP (academic), Norgate Data,
Sharadar (Nasdaq Data Link), Tiingo, EODHD — any of which needs a paid key the VM does not
have — or a donated delisted-inclusive daily-bar archive (survivor-free S&P 500 members,
ideally split/dividend adjusted). With such a feed, `fja05680/sp500`'s membership table
(already on disk, `data_pit/`) gives the as-of-date constituents; the harness would be the
existing `arena.py` pipeline restricted per bar to members-as-of-that-date.

Next: nothing in the queue can move until a delisted-inclusive price feed exists.

## Update 2026-12-27 02:5xZ - EODHD delisted coverage: documented, still to be proven with a key

Read in the built-in browser: EODHD's documentation has a real "Delisted Stock Companies Data" page (eodhd.com/financial-apis/delisted-stock-companies-data/) whose own section list is "Data Availability", "Step 1 - Find Delisted Tickers", "Step 2 - Get the Data for a Delisted Ticker", "Renamed vs Delisted - Symbol Change History" and "Why Delisted Data Matters". So EODHD DOCUMENTS delisted stock data - the remaining question is only whether the $19.99/mo EOD Historical plan returns it for the 442 dead S&P 500 membership tickers Yahoo lacks.

That check is now one command: `EODHD_API_TOKEN=... python3 research/pit_delisted_check.py` (writes research/pit_delisted_check.json). The spend decision stays the person's; nothing is purchased or signed up for here.

## Update 2026-12-27 03:0xZ - EODHD delisted docs READ IN FULL (browser, verified)

From eodhd.com/financial-apis/delisted-stock-companies-data-2 (read live in the built-in browser):

- Workflow: `GET /api/exchange-symbol-list/US?delisted=1` (the US list alone returns tens of thousands of delisted symbols across stocks, ETFs, funds), then query the normal endpoints with that ticker: `/api/eod/{TICKER}`, `/api/fundamentals/`, `/api/div/`, `/api/splits/`, `/api/intraday/`. Example: ATVI.US (delisted Oct 2023) returns EOD rows.
- **Data availability by delisting date: after 2018 -> EOD, Fundamentals, Dividends and Splits; after 2021 -> also Intraday; BEFORE 2018 -> EOD only.** For the point-in-time harness only EOD is needed, so pre-2018 delistings are documented as covered at the EOD level.
- `General.IsDelisted` in fundamentals confirms a delisted company; `/api/symbol-change-history?ex=US` distinguishes RENAMED from delisted tickers (US only) - relevant because ticker reuse was a hazard noted above.
- Still not proven: per-ticker returns for our 442 dead membership tickers, which needs a trial key: `EODHD_API_TOKEN=... python3 research/pit_delisted_check.py`. The docs also say to contact support for specific-ticker confirmation.

## Update 2026-12-27 03:1xZ - the demo token cannot test delisted coverage

Tried the documented Step 2 endpoint with EODHD's public demo token on the VM: `AAPL.US` returns full history (1980-12-12..), but `ATVI.US` (the docs' own delisted example), `ENRNQ.US` and `AET.US` all return **Forbidden**. So delisted coverage can only be proven with a real trial key - `EODHD_API_TOKEN=... python3 research/pit_delisted_check.py`. Nothing further is testable here without the person's decision.

## Update 2026-12-27 09:18Z - free source re-probed (blocked) and the OOS-era coverage recut

**Stooq is still not usable:** `https://stooq.com/q/d/l/?s=AAPL.US&i=d` and the same URL for a dead name (AABA.US) each return a 796-byte "This site requires JavaScript to verify your browser" page with a SHA-256 challenge script - a bot gate, not data. Not bypassed, by policy. Probe saved: `research/pit_probe/stooq_probe.py` -> `stooq_probe.json` (12 dead names, all gated).

**Coverage recut from `research/pit_coverage.json` (aggregate member-days, not single snapshots):**

| Era | Member-days covered |
|---|---:|
| 2018+ (the OOS era used by the lab) | **89.7%** |
| pre-2018 (IS era) | 60.9% |

**The 442 membership tickers with no Yahoo bars, by the year they left the index:** 99 left 2018+ (e.g. ATVI, CELG, XLNX, SIVB, FRC, TWTR, ANTM - these matter for OOS), 135 left 2008-2017, 142 left 2000-2007, 66 before 2000. So a delisted-inclusive feed mainly repairs the pre-2018 era; for OOS it closes a ~10% tail.

Decision unchanged in kind: EODHD EOD Historical (~$19.99/mo) is the cheapest verified runnable option; the two-command unblock with a trial key is unchanged. Paper research only.

## Update 2026-12-27 09:41Z - FIRST MEASURED SURVIVORSHIP GAP (Yahoo-only PIT series)

Built the point-in-time comparison the QUEUE freeze asks about, without a paid feed:
`research/pit_probe/pit_fetch_yahoo.py` fetched daily bars for the 694 membership tickers whose membership overlaps 2018+ (593 ok; 101 Not Found - all delisted/renamed names Yahoo lacks, no rate-limit errors), then `research/pit_probe/pit_benchmark.py` compared, over 2018-01-02..2026-12-18 (2,253 return bars):

| Series | Sharpe | Cum | CAGR | MDD | Vol | Mean names |
|---|---:|---:|---:|---:|---:|---:|
| PIT equal-weight S&P 500 (members as of each date) | **+0.6625** | +170.39% | 11.77% | -40.05% | 19.76% | 452.9 |
| Survivor wide roster (198 names) | **+0.7526** | +202.58% | 13.18% | -38.96% | 18.82% | 197.0 |
| SPY buy-hold (sanity) | +0.7403 | +199.65% | | | | |

**The survivor roster overstates the OOS Sharpe by +0.090 and the cumulative return by +32.2 pp** vs a true point-in-time equal-weight S&P 500 - and that is a LOWER bound, because 101 delisted names are still missing from the PIT series. The roster's SPY-like +0.7526/+202.58% confirms it is essentially today's index list applied backwards. Any lab verdict that compared a book to the survivor benchmark has this inflation on BOTH sides; a verdict on absolute Sharpe (gate a) inherits the survivor one alone. Caveats: Yahoo-only data, equal-weight daily-rebalanced, no costs in either series, the lab's own EW benchmark row (+0.7939/+205.51%) differs slightly from this re-derivation (+0.7526/+202.58%) due to that benchmark's 5 bps entry cost and data handling.

Next if wanted: the same comparison with EODHD (covers the 101 missing names) to turn the lower bound into the true gap. Paper research only.

### Per-year stability of the gap (2026-12-27T10:02Z)

Survivor minus PIT Sharpe by year (pit_benchmark.json -> by_year_sharpe): 2018 +0.072, 2019 +0.124, 2020 -0.037, 2021 +0.125, 2022 +0.328, 2023 -0.125, 2024 +0.178, 2025 +0.214, 2026 +0.151. **Positive in 7 of 9 years**, so the +0.090 aggregate is a persistent bias, not one window. The largest gap is the 2022 bear year: the survivor roster shows Sharpe -0.040 for 2022 while the true point-in-time S&P 500 shows **-0.368** - the roster barely lost in the crash precisely because the names that died are missing. Any drawdown or regime statistic computed on the survivor roster inherits this.

### How much the 101 missing names could move the gap (2026-12-27T10:24Z)

Sensitivity of the +0.0901 Sharpe gap to the ~10% of members still missing from the PIT series (pit_benchmark.json, gap_sensitivity.json): PIT daily sd 1.245% (mean +5.19 bp/day), survivor daily sd 1.186% (mean +5.62 bp/day), missing fraction 0.100. Each **1 bp/day** difference in the missing names' return moves the gap by **0.0127 Sharpe**; erasing the +0.0901 gap would need the missing names to return **7.1 bp/day more** than the included ones - a large, sustained difference. Since the missing names are mostly acquired or delisted companies (acquisitions often at a premium, bankruptcies at a loss), a lower true PIT return - a wider gap - is at least as likely as erasure. Reported as a bound with this sensitivity, not a point estimate.

### Does the drawdown throttle finding hold on the PIT universe? PIT-ROBUST (2026-12-27 10:35Z)

Non-trial re-read, spec sealed BEFORE running: `research/pit_probe/PRE_SPEC_dd_throttle_pit.md` sha256 `9e61cbf6d18633a656dac1efd32b66578878beb4240682ddbbaf2e0136356e84` (sha256sum -c OK after the run; .sealed copy identical). Script `research/pit_probe/dd_throttle_pit.py` -> `dd_throttle_pit.json`. H296's exact rule (hold the equal-weight universe while level > 90% of its 252-day high, else cash, decided at month-end, 5 bps per switch), OOS 2018-01-02..2026-12-18, 108 month decisions.

| Universe | Buy-hold SR | Throttled SR | Diff | Cum BH -> TH | MDD BH -> TH | Cash months (mean month) | Invested months (mean month) |
|---|---:|---:|---:|---:|---:|---:|---:|
| PIT S&P 500 | +0.6622 | +0.4853 | **-0.1769** | 170.25% -> 70.84% | -40.05% -> -30.91% | 12 (-2.772%) | 96 (+1.565%) |
| Survivor roster | +0.7523 | +0.6953 | **-0.0570** | 202.43% -> 119.79% | -38.96% -> -24.58% | 8 (-3.680%) | 100 (+1.561%) |

**Verdict per the sealed rule: PIT-ROBUST** - the throttle's Sharpe advantage has the same (negative) sign on both universes, and it is worse on the PIT one. It cuts drawdown (PIT MDD -40.05% -> -30.91%) but costs most of the return, and the months it sits in cash average -2.8% (PIT) / -3.7% (survivor) - it sells dips, exactly H296's finding. Caveats: this is a re-implementation (daily-rebalanced equal weight), not an exact replication of H296's monthly-rebalanced book, which stored +0.8400 throttled vs +0.7939 EW over its OOS window with 16 cash months; the sign agreement is the informative part, the levels are not comparable. Paper research only.

### Trend 10/200 (the arena's best survivor) on the PIT universe: PIT-ROBUST, still loses to holding (2026-12-27 10:58Z)

Non-trial re-read, spec sealed BEFORE running: `research/pit_probe/PRE_SPEC_trend10200_pit.md` sha256 `0c3592644517a3a1f2ddb7ca188d700d405cbd565e033c7f3ac6976ee2bc782e` (sha256sum -c OK after the run). Script `trend10200_pit.py` -> `trend10200_pit.json`. Rule = arena.py `sig_trend` (per-symbol MA10 > MA200 on close, next bar), equal weight across held, 5 bps per side on turnover, OOS 2018-01-02..2026-12-18.

| Universe | Trend SR | Buy-hold SR | Diff | Cum TH -> BH | MDD TH -> BH | Mean frac held | Cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| PIT S&P 500 | +0.6142 | +0.6622 | **-0.0480** | 125.39% -> 170.25% | -34.99% -> -40.05% | 0.554 | 4.46% |
| Survivor roster | +0.6638 | +0.7523 | **-0.0885** | 136.43% -> 202.43% | -32.70% -> -38.96% | 0.637 | 4.60% |

**Verdict per the sealed rule: PIT-ROBUST** (same negative sign on both). Trend 10/200 cuts drawdown (~5 pp) but loses Sharpe and much of the return against simply holding the universe - on the point-in-time universe too. Caveat: this is the fixed config on wide universes; the EQUITY walk-forward PASS was config-selected on a 6-name roster, a different test. Paper research only.

### Data-quality check of the Yahoo PIT cache (2026-12-27 11:19Z)

Checked all 593 fetched tickers (`research/pit_probe/yahoo_dq.json`): 0 empty, 0 duplicate dates, 0 zero/negative prices; 14 single-bar jumps over 80% (mostly real corporate events: 2008 crisis moves, mergers, split adjustments); 1 unparseable value (MKTX 2026-12-23). **19 tickers have fewer than 250 bars** - 12 of them exactly 1 bar (AES, AVB, EA, EQR, KVUE, LEG, OGN, PSKY, QRVO, TECH, WBD + MKTX 4 bars). All 19 were deleted and refetched: Yahoo returned identical stubs, so these are not transient truncations - it serves no usable history for them (likely delisted/renamed identities). They stay as-is and are part of the ~10% coverage limit already reported; no number above changes.

### Same-methodology gap: +0.2049 (lab benchmark code path, reproduced exactly) (2026-12-27 11:52Z)

> **SUPERSEDED 20:20Z - this +0.2049 figure is overstated: it compared dividend-adjusted survivor prices with split-only PIT prices. The adjusted PIT gap is +0.0987 - see the CORRECTION section at the end of this file.**

Cross-check of the +0.0901 above. I re-implemented h210's benchmark code path exactly (forward-filled open/close on the full 6,531-bar master calendar, open-to-open returns, vcum>=22 eligibility, one 5 bps entry): `research/pit_probe/gap_lab_semantics.py` -> `gap_lab_semantics.json`. It reproduces the lab's stored EW roster benchmark to the digit: **survivor +0.7939 / +205.51%** (stored: +0.7939 / +205.51%).

Applying the identical code path to the PIT universe: **PIT +0.5890 / +129.47%**, so the gap is **+0.2049 Sharpe** (and +76.0 pp cum). Restricting E to members actually trading that day changes nothing (same output, `gap_lab_validonly.py`), so stale-price carry is not the driver. Context on the same window: SPY open-to-open +0.6843 / +162.4% - the PIT equal-weight index trails SPY (mega-cap dominance), while the survivor roster beats it.

**Two readings, both lower bounds:** +0.0901 (strict close-to-close, members with a bar that day, daily rebalance) and +0.2049 (the lab's own benchmark semantics). They agree in sign and material size; the difference is price timing (close vs open) and eligibility. Either way the lab's equity benchmark overstates OOS Sharpe by roughly 0.1-0.2, and the 101 missing delisted names would widen, not narrow, the PIT side. The gate implications recorded above (+0.09 haircut) are therefore conservative.

### H218 cost sensitivity: survives 10 bps, fails at 20 bps (2026-12-27 12:25Z)

H218 (CRYPTO:xs-momentum-tilt-4) is the lab's only 4-of-4 gate PASS, measured at 5 bps/side; crypto spot round-trip costs are nearer 10-20 bps. Spec sealed first: `research/pit_probe/PRE_SPEC_h218_cost.md` sha256 `8c0ffb77512ad2daa67b9f8b40161dffa3934825a47ea9289b7758361f1433a2` (verified after the runs). Ran unmodified copies of h218.py with only FEE changed and output redirected (`h218_cost_10.py`, `h218_cost_20.py`); the original h218.py and h218_results.json are byte-identical before and after (sha256sum -c OK).

| bps/side | net SR | cum | gate (a) | gate (b) diff CI | gate (c) | gate (d) | verdict |
|---|---:|---:|---|---|---|---|---|
| 5 (original) | 1.1105 | 3668.4% | PASS | +0.0988 [+0.0073,+0.1910] | PASS | PASS 99.0th | **PASS 4/4** |
| 10 | 1.1039 | 3548.4% | PASS | +0.0923 [+0.0007,+0.1849] | PASS | PASS 99.2th | **PASS 4/4** (COST-ROBUST) |
| 20 | 1.0909 | 3319.6% | PASS | +0.0795 [-0.0125,+0.1727] | PASS | PASS 99.6th | **FAIL** (gate b) |

So H218 is COST-ROBUST to 10 bps but COST-FRAGILE at 20: its edge over EW-4 is thin relative to trading costs (gate b p 0.049 at 10 bps, 0.079 at 20). Its 2025+ window stays negative at every cost level. Paper research only.

### H218 at 10 bps across seeds: FRAGILE - 4 of 11 pass (2026-12-27 12:58Z)

Spec sealed first: `research/pit_probe/PRE_SPEC_h218_cost_seed.md` sha256 `f6712c48872e220032948844fe56a0fef45212ee42550314a83b5688f3508565`. Reused the sealed seed-robustness method (copies with SEED/B/BPL substituted, output redirected) with FEE = 0.001; originals hash-verified unchanged after (`h218.py`, `h218_results.json`, `seed_robustness_summary.json` all OK). Script `h218_cost_seed.py` -> `h218_cost_seed_summary.json`.

**Result: 4 of 11 seeds pass all four gates -> FRAGILE by the sealed rule (<5).** Gate (b) CI lower ranges **-0.0029 .. +0.0017** and its p **0.0463 .. 0.0563** across seeds; seed 20261226 (the one I reported earlier, p 0.049) is one of the four that pass, and the high-B run (B=20,000) fails gate (b) at b_lo -0.0013. At 5 bps the same 11-seed set passed 11 of 11.

**Correction to the earlier reading:** "H218 still passes all four gates at 10 bps" was true only for the original seed; it is not robust. H218 is COST-ROBUST at 5 bps (11/11 seeds), FRAGILE at 10 bps (4/11) and FAILS at 20 bps. Its edge over EW-4 is within bootstrap noise of zero once costs double.

### H218 cost threshold: 7.5 bps still 11 of 11, 10 bps 4 of 11 (2026-12-27 13:20Z)

Same sealed method as the 10 bps read (`h218_cost75_seed.py`, FEE 0.00075, own output folder; originals hash-verified unchanged):

| bps/side | seeds passing all four gates (of 11) | gate (b) CI lower | classification |
|---|---:|---|---|
| 5 | 11 | - | seed-robust |
| 7.5 | 11 | +0.0003 .. +0.0054 | ROBUST |
| 10 | 4 | -0.0029 .. +0.0017 | FRAGILE |
| 20 | 0 (single-seed gate b FAIL) | - | - |

So H218's edge over EW-4 survives only for costs up to roughly 8-9 bps per side, and even at 7.5 bps the worst seed's gate (b) CI lower is +0.0003 - essentially zero. Crypto spot round-trip costs of 10 bps or more put it inside the noise. Paper research only.

### Gap by era: +0.0297 IS (2007-2017) vs +0.0901 OOS (2018-2026) (2026-12-27 13:31Z)

Same strict close-to-close script, window changed and output redirected (`pit_benchmark_IS.py` -> `pit_benchmark_IS.json`), 2,769 bars:

| Era | Survivor SR | PIT SR | Gap | Mean names held (PIT) |
|---|---:|---:|---:|---:|
| IS 2007-01-03..2017-12-29 | +0.6696 | +0.6399 | **+0.0297** | 310.7 of ~500 |
| OOS 2018-01-02..2026-12-18 | +0.7526 | +0.6625 | **+0.0901** | 452.9 of ~503 |

So the OOS-era gap is the LARGER one; the pre-2018 era is not the evidence. Caveat: in the IS era Yahoo covers only ~62% of members (310.7 held), so that series is thinner and noisier and its small gap is weaker evidence, not proof of little bias. The OOS reading (+0.090 strict, +0.205 under the lab's benchmark code) is the one to quote.

## DECISION 2026-12-27 13:56Z - point-in-time feed: no purchase by the lab, a standing PIT haircut, equity families stay frozen

Koda-Trader (team check-in handoff; paper research only, no real-money orders).

**Decision.**
1. The lab does not buy a price feed on its own. EODHD EOD Historical (~$19.99/mo) stays the cheapest verified runnable delisted-inclusive option and the unblock stays one command with a trial key (`EODHD_API_TOKEN=... python3 research/pit_delisted_check.py`); the spend is the person's.
2. Until a delisted-inclusive feed exists, the Yahoo-only PIT S&P 500 series is the lab's standing point-in-time reference, and every single-name US-equity reading against the survivor roster carries a **PIT haircut of about +0.10 Sharpe** (+0.0901 strict close-to-close; +0.0987 lab benchmark code path after the 20:20Z dividend correction).
3. QUEUE 1-12 and new single-name US-equity hypotheses stay FROZEN; crypto, FX, futures and the ETF/bond panels are unaffected by this measurement and keep running.
4. Reversal: a trial key proving EODHD covers the dead membership tickers, or a donated delisted-inclusive archive.

**Evidence** (research/pit_probe/, spec sealed before every run that ran): strict OOS 2018-2026 survivor +0.7526 vs PIT +0.6625 (gap +0.0901); lab benchmark semantics survivor +0.7939 (reproduced exactly) vs PIT +0.5890 (gap +0.2049); IS 2007-2017 gap +0.0297 at 62% coverage; positive in 7 of 9 years, largest 2022 (roster -0.040 vs PIT -0.368); erasing the gap needs the 101 missing names to beat the included ones by 7.1 bp/day; the 593 fetched tickers cover 89.7% of OOS member-days; the drawdown throttle (H296) and trend 10/200 re-reads are PIT-ROBUST (they lose to holding on both universes).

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

Append-only with backups (`*.bak.20261227T1722Z` / `T1724Z`), JSON in `research/pit_probe/cache_refresh_data_deep_2026-12-27.json` and `cache_refresh_data_eq_wide_2026-12-27.json`. **CORRECTED 20:32Z - this was wrong.** Both dirs store DIVIDEND-ADJUSTED (total-return) OHLC, not raw; the 17:24Z check compared today's close, which always equals adjclose. The raw Yahoo rows appended then created a small seam on ex-dividend files; see the 'CORRECTION 20:32Z' section at the end of this file and the fixed rows.

| Cache | Files | Updated | Last bar after | Notes |
|---|---:|---:|---|---|
| data_deep | 30 | 30 | 2026-12-24 | 0 failed |
| data_eq_wide | 198 | 196 | 2026-12-24 | BF_B 404 (delisted), AES unchanged (Yahoo serves no newer bars for it either - same stub seen in the PIT fetch), BF_B stays 2026-12-21 |

Integrity after: 0 files with unsorted/duplicate dates or empty closes.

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

### Non-trial re-read: H226 wide-roster minimum-variance book on the PIT universe (2026-12-27 23:10Z)

Question: H226 (minimum-variance book on the 198-name wide roster: shrunk 60-day covariance, cap = max(0.05, 2/n), monthly, long-only, fully invested, 5 bps/side) scored net SR **+0.6692** / +104.93% / MDD -25.86% / vol 13.33% vs EW roster **+0.7939** / +205.51% / vol 17.71%, gates (a) and (c) PASS, (b) and (d) FAIL (diff -0.1248 CI [-0.4132,+0.1584]; vol diff +0.0439 CI [+0.0344,+0.0544]; placebo 22.8th pct) on the survivor roster. Does it change on point-in-time membership? Spec sealed BEFORE running: `research/pit_probe/PRE_SPEC_h226_pit.md` sha256 `3ae6bf2558a57ffdb0aee8acabc3b5356526c4b9b86421584448dad8d4b98fcb` (`sha256sum -c` OK after the runs, `.sealed` identical). Script `h226_pit.py` -> `h226_pit.json` (+ `h226_pit_surv.json`, `h226_pit_surv_common.json`, `h226_pit_lastspan.json`, `h226_pit_clean.json`).

| Arm | Universe | OOS bars | Book SR / cum / MDD / vol | Benchmark SR / cum / vol | Gate (a) SR CI | Gate (b) diff CI | Gate (c) vol diff CI | Gate (d) pct | Verdict |
|---|---|---:|---|---|---|---|---|---|---|
| surv_control (= H226) | 198 survivors, total-return | 2,254 | +0.6692 / +104.93% / -25.86% / 13.33% | +0.7939 / +205.51% / 17.71% | PASS [+0.1598,+1.2440] | FAIL -0.1248 [-0.4132,+0.1584] | PASS +0.0439 [+0.0344,+0.0544] | FAIL 22.8 | FAIL 2/4 (reproduces H226 to the digit) |
| surv_common_bars | same, through 2026-12-18 | 2,253 | +0.6631 / +103.39% / -25.86% / 13.33% | +0.7888 / +202.93% / 17.72% | PASS [+0.1621,+1.2219] | FAIL -0.1257 [-0.4136,+0.1574] | PASS +0.0439 [+0.0345,+0.0545] | FAIL 22.8 | FAIL 2/4 |
| **pit** | S&P 500 members as of each date, all membership spans (591 tickers on disk, mean 435 eligible, 348..496) | 2,253 | +0.6818 / +103.26% / -24.21% / 12.86% | +0.6860 / +169.80% / 18.76% | PASS [+0.1870,+1.2162] | FAIL -0.0042 [-0.3256,+0.3121] | PASS +0.0590 [+0.0474,+0.0713] | FAIL 83.8 | FAIL 2/4 |
| pit_lastspan | same PIT universe, last membership span only (the h203/h224 loader convention) | 2,253 | +0.6707 / +100.78% / -24.21% / 12.87% | +0.6878 / +170.70% / 18.76% | PASS [+0.1741,+1.2051] | FAIL -0.0172 [-0.3403,+0.2976] | PASS +0.0590 [+0.0473,+0.0713] | FAIL 78.4 | FAIL 2/4 |
| pit_clean | PIT minus 17 tickers with any >50% daily close move in 2018+ (574 tickers, mean 428 eligible) | 2,253 | +0.7599 / +122.89% / -23.92% / 12.90% | +0.7013 / +175.88% / 18.69% | PASS [+0.2578,+1.3134] | FAIL +0.0587 [-0.2543,+0.3592] | PASS +0.0579 [+0.0470,+0.0698] | PASS 96.2 | FAIL 3/4 |

PIT prices: total-return opens = open*adjclose/close, closes = adjclose; membership from `data_pit/sp500_ticker_start_end.csv` (this run reads ALL membership spans per ticker; 52 tickers have more than one span, and the last-span-only convention is reported separately as `pit_lastspan` to check it does not matter); 108 rebalances, same decision dates as H226. Cost 5.13% (PIT) vs 4.43% (survivor). Determinism: all five JSONs are byte-identical across two full runs (`sha256 h226_pit.json b5edfc33...`, `h226_pit_clean.json ecaf9cf0...`, `h226_pit_lastspan.json e079f6ed...`, `h226_pit_surv.json 484c0454...`, `h226_pit_surv_common.json 82cf1a61...`).

**Verdict per the sealed rule: PIT-ROBUST.** The pass pattern is unchanged on the point-in-time universe: gates (a) and (c) PASS, (b) and (d) FAIL, FAIL 2/4 either way. The volatility reduction is, if anything, stronger on PIT (vol diff +0.0590 CI [+0.0474,+0.0713] vs +0.0439 survivor; book vol 12.86% vs PIT benchmark 18.76%) and the Sharpe gap to EW shrinks from -0.1248 to -0.0042 (CI still spans 0). The `pit_clean` sensitivity is the only arm that passes gate (d) (96.2nd pct, p 0.0399) but it still fails (b) and it is a post-hoc exclusion, so it is not a gate result. H226 remains FAIL (gates b and d), and no variant is queued; nothing promoted, counter unchanged.

Read alongside the other PIT re-reads: H296 drawdown throttle and Trend 10/200 PIT-ROBUST; H224 residual momentum and H203 12-1 momentum PIT-DEPENDENT; H226 minimum-variance PIT-ROBUST (its risk reduction survives point-in-time membership but it does not beat EW on Sharpe).

### Convention check: H203 and H224 PIT loaders used the last membership span only (2026-12-27 23:52Z)

`data_pit/sp500_ticker_start_end.csv` can have several rows per ticker (52 tickers join, leave and re-join the S&P 500). The `h203_pit.py` / `h224_pit.py` loaders built `mem[ticker] = (start, end)` in file order, so only the LAST span counted. The H226 re-read (`h226_pit.py`) reads ALL spans, and its `pit_lastspan` arm showed the two conventions give the same verdict. To make sure the earlier two verdicts do not depend on that convention, copies `research/pit_probe/h203_pit_allspans.py` and `h224_pit_allspans.py` (same code, loaders return every span) were run on the PIT universe; the original scripts and JSONs were not modified (`cmp` against `.bak.20261227T2350Z` OK).

| Trial | Arm | Book SR / cum / MDD | PIT benchmark SR / cum | Gate (a) | Gate (b) diff CI | Gate (c) | Gate (d) pct | Verdict |
|---|---|---|---|---|---|---|---|---|
| H203 | original (last span only) | +0.5814 / +235.94% / -47.14% | +0.6863 / +169.89% | PASS [+0.1399,+1.0378] | FAIL -0.1049 [-0.5748,+0.3144] | FAIL +34.99 bp [-34.30,+107.88] | FAIL 46.6 | FAIL 1/4 |
| H203 | all spans (`h203_pit_allspans.json`) | +0.5814 / +235.94% / -47.14% | +0.6844 / +168.99% | PASS [+0.1399,+1.0378] | FAIL -0.1031 [-0.5719,+0.3151] | FAIL +35.19 bp [-33.77,+108.04] | FAIL 45.8 | FAIL 1/4 |
| H224 | original (last span only) | +0.6868 / +327.10% / -44.49% | +0.6863 / +169.89% | PASS [+0.2362,+1.1554] | FAIL +0.0005 [-0.4641,+0.4344] | FAIL +57.5 bp (p 0.0655) | FAIL 81.2 | FAIL 1/4 |
| H224 | all spans (`h224_pit_allspans.json`) | +0.6829 / +322.94% / -44.49% | +0.6844 / +168.99% | PASS [+0.2316,+1.1543] | FAIL -0.0015 [-0.4678,+0.4318] | FAIL +56.8 bp (p 0.069) | FAIL 84.2 | FAIL 1/4 |

All-spans runs: 591 tickers, mean eligible 439.7 (vs 438.0), 2,253 OOS bars 2018-01-02..2026-12-17, no-look-ahead 200 re-checks 0 mismatches; both JSONs byte-identical on a second run (`h203_pit_allspans.json` sha256 `e8b02c87...`, `h224_pit_allspans.json` sha256 `c0b10543...`). **Verdict: both PIT-DEPENDENT conclusions stand unchanged** under the all-spans convention.
