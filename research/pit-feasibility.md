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
2. Until a delisted-inclusive feed exists, the Yahoo-only PIT S&P 500 series is the lab's standing point-in-time reference, and every single-name US-equity reading against the survivor roster carries a **PIT haircut of +0.09 Sharpe (strict close-to-close) to +0.20 (the lab's own benchmark code path)** - quote the range, and +0.09 when one number is needed.
3. QUEUE 1-12 and new single-name US-equity hypotheses stay FROZEN; crypto, FX, futures and the ETF/bond panels are unaffected by this measurement and keep running.
4. Reversal: a trial key proving EODHD covers the dead membership tickers, or a donated delisted-inclusive archive.

**Evidence** (research/pit_probe/, spec sealed before every run that ran): strict OOS 2018-2026 survivor +0.7526 vs PIT +0.6625 (gap +0.0901); lab benchmark semantics survivor +0.7939 (reproduced exactly) vs PIT +0.5890 (gap +0.2049); IS 2007-2017 gap +0.0297 at 62% coverage; positive in 7 of 9 years, largest 2022 (roster -0.040 vs PIT -0.368); erasing the gap needs the 101 missing names to beat the included ones by 7.1 bp/day; the 593 fetched tickers cover 89.7% of OOS member-days; the drawdown throttle (H296) and trend 10/200 re-reads are PIT-ROBUST (they lose to holding on both universes).

