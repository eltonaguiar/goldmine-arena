# PRE-SPEC (sealed before any statistic was computed): H224 residual momentum re-read on the point-in-time universe

Non-trial re-read, 2026-12-27. Question: does H224's result - residual momentum top-20 of the wide US equity roster: book net SR +0.8972 vs EW roster +0.7939, gates a, c, d PASS, gate (b) FAIL at diff +0.1033 CI [-0.2933, +0.4673] - change when the roster is the point-in-time S&P 500 membership instead of today's survivor list?

## Spec (fixed before running; the H224 rule is copied verbatim, nothing tuned)

- **Universe PIT:** S&P 500 members as of each date (`data_pit/sp500_ticker_start_end.csv`) that have a Yahoo price on disk (`data_pit/yahoo/`), 593 of 694 tickers that ever overlap 2018+, so a lower bound on the true PIT universe. Prices: adjusted open = open * adjclose / close (dividend-adjusted, splits already in Yahoo OHLC), adjusted close = adjclose. Survivorship-limited, as in the rest of `research/pit_probe/`.
- **Universe SURV:** the 198-name wide roster (`data_eq_wide/`), raw open/close - the universe H224 used.
- **Window:** OOS >= 2018-01-01, data through 2026-12-18 (the shared PIT cutoff; the survivor panel may trade a few days later). Master calendar for the PIT run: union of dates 2015-01-01..2026-12-18 so the first decision has 252 returns before it; first OOS date is the first panel date >= 2018-01-01.
- **Rule (H224, unchanged):** monthly (last master-calendar date of each month with i >= 252). Eligible E(i) = members at cal[i] with >= 253 valid bars up to i, valid close at i-252 and i, close > 0. On the forward-filled close series rc, beta_s = cov(rc_s, rm)/var(rm) over t = i-251..i against the equal-weight market proxy rm of E(i); resid_s = sum_t (rc_s(t) - beta_s * rm(t)); rank DESCENDING (ties by ticker); top 20 at 1/20 each, long-only, always invested, gross 1.0; execute at the next master date's open; 5 bps/side turnover cost; 252 annualisation.
- **Benchmark:** equal weight across E(j) (eligible, open > 0), daily rebalanced, one 5 bps entry at the first OOS bar, same OOS bars.
- **Gates (identical definitions to H224, seed 20261226, B = 4,000, block 20, 500 placebos):** (a) book net SR 90% CI lower > 0; (b) book minus PIT benchmark SR diff CI lower > 0; (c) selected-20 mean minus other eligible mean over OOS holding periods; (d) placebo p95.
- **Control (must reproduce H224 before the PIT run is trusted):** the same code on the survivor roster must return book net SR +0.8972, bench +0.7939, gate (b) diff +0.1033 CI [-0.2933, +0.4673], gate (c) +41.33 bp, gate (d) 99.2 pct.
- **Reported:** book net SR/cum/MDD/vol, PIT benchmark SR/cum, survivor benchmark SR on the same bars, the four gates vs the PIT benchmark, the book-minus-PIT-benchmark difference, eligible counts, and a no-look-ahead re-check (200 sampled decisions).
- **Verdict rule (fixed):** the H224 finding is called PIT-ROBUST if the PIT book's Sharpe versus the PIT benchmark has the same sign as the survivor diff (+0.1033) and the gate (a)/(c)/(d) pass pattern is unchanged; otherwise PIT-DEPENDENT. Either way H224 remains FAIL (it did not pass gate b). No promotion, no counter, no family.

Paper research only.
