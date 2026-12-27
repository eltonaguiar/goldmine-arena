# PRE-SPEC (sealed before any statistic): arena Trend 10/200 on the point-in-time universe

Non-trial re-read, 2026-12-27. Question: the arena's best-surviving equity idea is Trend fast=10 slow=200 (config index 4 in the EQUITY walk-forward). Does it still beat buy-hold when the universe is point-in-time instead of the survivor roster?

## Spec (fixed before running)

- **Rule (arena.py sig_trend, unchanged):** for each symbol, position(i) = 1 if mean(close, 10) > mean(close, 200) else 0, evaluated on the symbol's own bars and applied to the NEXT bar (shift 1; no look-ahead).
- **Book:** equal weight (1/|held|) across symbols with position 1 that have a return on the day; cash (0 return) if none. 5 bps per side on turnover sum|w_t - w_{t-1}|.
- **Universes:** PIT = S&P 500 members as of each date with Yahoo prices on disk (data_pit/yahoo/, 101 delisted names missing -> lower bound); SURV = the 198-name wide roster (data_eq_wide/). Both on the same master calendar.
- **Window:** 2018-01-02 .. 2026-12-18 (OOS), 252 ann.
- **Reported per universe:** book net Sharpe / cum / MDD / vol, buy-hold Sharpe / cum, mean fraction of members held, total cost.
- **Verdict rule (fixed):** the trend rule is called PIT-ROBUST if its Sharpe-minus-buy-hold has the same sign on PIT as on SURV; otherwise PIT-DEPENDENT. No promotion, no counter, no family.

Paper research only.
