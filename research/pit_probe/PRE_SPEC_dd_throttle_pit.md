# PRE-SPEC (sealed before any statistic was computed): drawdown throttle on the point-in-time universe

Non-trial re-read, 2026-12-27. Question: does H296's finding - a 90%-of-252-day-high drawdown throttle slightly raised Sharpe on the wide US equity roster (+0.8400 vs +0.7939) while lowering cumulative return - survive on a point-in-time S&P 500 universe?

## Spec (fixed before running; copied from H296, nothing tuned)

- **Universe PIT:** equal-weight S&P 500 members as of each date that have a Yahoo price on disk (`data_pit/yahoo/`, fetched by `pit_fetch_yahoo.py`), daily rebalanced - the exact series of `pit_benchmark.py`. Survivorship-limited (101 delisted names missing), so it is a lower bound on the true universe.
- **Universe SURV:** the 198-name wide roster (`data_eq_wide/`), equal weight - the series H296 used.
- **Window:** 2018-01-02 .. 2026-12-18 (the OOS window of the lab).
- **Throttle rule (H296, unchanged):** level(i) = cumulative index of the equal-weight daily return series. At each month-end decision (last trading day of a month), if level > 0.90 x max(level over the previous 252 trading days) hold the equal-weight universe for the next month, else hold cash (0% return).
- **Costs:** 5 bps per side applied to the traded fraction at each switch.
- **Reported:** net Sharpe (252 ann), cumulative %, MDD, vol, share of months invested, mean monthly return invested vs cash, and the throttle vs buy-hold Sharpe difference for each universe.
- **Verdict rule (fixed):** the H296 finding is called PIT-ROBUST if the throttle's Sharpe advantage has the same sign on the PIT universe as on the survivor universe; otherwise PIT-DEPENDENT. No promotion, no counter, no family.

Paper research only.
