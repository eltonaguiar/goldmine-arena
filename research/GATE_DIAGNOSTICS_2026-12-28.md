# Gate diagnostics - 2026-12-28 (Koda-Trader)

Non-trial summary of the audits run today. Counter 330, nothing promoted. Every
number below is read from the audit JSON by `gate_diagnostics_summary.py`.

## 1. Which gate does the work (`gate_marginals.json`)
| gate | pass rate | nominal |
|---|---:|---:|
| (a) book SR CI > 0 | 55.1% | 5% |
| (b) beats benchmark | 0.8% | 5% |
| (c) forecast content | 13.0% | 5% |
| (d) placebo | 13.8% | 5% |

Gates per trial: 0 gates 95, 1 gates 113, 2 gates 28, 3 gates 9, 4 gates 2. Gate (a) is not a test of the rule (any long-only book in a
rising market has a positive Sharpe); gate (b) is the only real sieve.

## 2. Multiplicity (`family_replication_audit.json`)
- Benjamini-Hochberg on family first readings, gate (b) in the gate's own direction: **0 survivors at 5% FDR**.
- Gate (b) read two-sided (exploratory, can certify the mirror): 13 survivors at 5% FDR, 0 positive / 13 negative.
- Gate (c) one-sided: 7 survivors at 5% FDR.
- Uncorrected: gate (c) sd(z) 1.68 vs 1 under the null, 24.0% of readings with |z| > 1.645 (10% expected);
  family first readings split 22 positive / 12 negative (exact binomial p 0.1214).
- The gate (c) p and CI agree exactly (0 violations in 167 readings), so the excess is spread, not a broken test.

## 3. Signal or cost? (`gate_b_cost_decomp.json`)
- All trials with net, gross and a benchmark: median signal (gross - bench) -0.0579 SR, median toll (net - gross) -0.0148.
- The 13 families that are FDR-significant on gate (b) (all negative): median signal -0.3628, and 1 of 13 have a POSITIVE signal.
- Among the 72 trials with a positive signal the median break-even fee is 19.95 bps/side.

## 4. Gate (d) placebo (`gate_d_placebo_audit.json`)
- Percentiles are NOT uniform: mean 61.5 (50 under the null), 34 above 95 vs 10.5 expected.
- But it carries information: gate (d) passes beat their benchmark 58.8% of the time vs 22.7% when failing
  (20/34 vs 40/176, exact Fisher one-sided p 0.000054).
- Cause NOT established (2026-12-28 17:1xZ correction): the placebo reshuffles the weight multiset at every rebalance, so it keeps neither the rule's exposure timing nor its turnover. On H332 the placebo paid 12.80% cost vs the book's 8.06% (|dw| 0.757 vs 0.477 per rebalance; a Monte Carlo of that multiset predicts 0.750) and had a HIGHER gross SR (0.908 vs 0.821). An earlier version of this line said the placebo kept the exposure timing - that was wrong.

## Re-run on the record at counter 334 (2026-12-28 22:01Z)
After H334 (4-of-4 PASS) and H335 were booked, every audit above was re-executed on 247 trials / 206 families. The RE-RUN block in the synthesis carries the regenerated numbers; none of the conclusions changed. One number moved for a real reason: the 13 families that are significantly worse than their benchmark now include 1 with a POSITIVE gross signal (H309 1h reversal EW-4, gross +0.1998 vs benchmark) whose loss is pure trading cost (toll -4.0791, cost 1459.65%); the other 12 are negative on the signal itself.

## Bottom line
No family beats buy-and-hold after multiplicity control; the significant Sharpe evidence
that exists is negative; the two weakest gates pass far more often than their nominal
level and should never be read as evidence on their own. The binding constraint on
finding an edge is power (OOS length), not trading cost.
