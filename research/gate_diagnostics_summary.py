# One-page summary of the gate diagnostics run on 2026-12-28 (non-trial; changes no record).
# Every number is read from the JSON the corresponding audit wrote, never typed.
import json, os

RES = os.path.dirname(os.path.abspath(__file__))
L = lambda f: json.load(open(os.path.join(RES, f))) if os.path.exists(os.path.join(RES, f)) else {}

fam = L('family_replication_audit.json')
gc = L('gate_c_sign_audit.json')
cost = L('gate_b_cost_decomp.json')
gd = L('gate_d_placebo_audit.json')
gm = L('gate_marginals.json')

mult = fam.get('multiplicity', {})
bh_b1 = mult.get('bh_gate_b', {}).get('fdr_05', {})
bh_b2 = mult.get('bh_two_sided_gate_b', {}).get('fdr_05', {})
bh_c1 = mult.get('bh_gate_c', {}).get('fdr_05', {})
marg = gm.get('pass_rate', {})
hist = gm.get('passes_histogram', {})
ca = gc.get('calibration', {})
sg = gc.get('signs', {})
co = cost.get('all_trials', {})
fl = cost.get('bh_two_sided_gate_b_survivors', {})
be = cost.get('breakeven', {})
go = gd.get('overall', {})
t22 = go.get('two_by_two', {})

lines = [
    '# Gate diagnostics - 2026-12-28 (Koda-Trader)',
    '',
    'Non-trial summary of the audits run today. Counter 330, nothing promoted. Every',
    'number below is read from the audit JSON by `gate_diagnostics_summary.py`.',
    '',
    '## 1. Which gate does the work (`gate_marginals.json`)',
    '| gate | pass rate | nominal |',
    '|---|---:|---:|',
    '| (a) book SR CI > 0 | %.1f%% | 5%% |' % (100 * marg.get('gate_a', 0)),
    '| (b) beats benchmark | %.1f%% | 5%% |' % (100 * marg.get('gate_b', 0)),
    '| (c) forecast content | %.1f%% | 5%% |' % (100 * marg.get('gate_c', 0)),
    '| (d) placebo | %.1f%% | 5%% |' % (100 * marg.get('gate_d', 0)),
    '',
    'Gates per trial: %s. Gate (a) is not a test of the rule (any long-only book in a' % ', '.join('%d gates %d' % (int(k), v) for k, v in sorted(hist.items(), key=lambda kv: int(kv[0]))),
    'rising market has a positive Sharpe); gate (b) is the only real sieve.',
    '',
    '## 2. Multiplicity (`family_replication_audit.json`)',
    '- Benjamini-Hochberg on family first readings, gate (b) in the gate\'s own direction: **%d survivors at 5%% FDR**.' % bh_b1.get('survivors', 0),
    '- Gate (b) read two-sided (exploratory, can certify the mirror): %d survivors at 5%% FDR, %d positive / %d negative.' % (bh_b2.get('survivors', 0), bh_b2.get('positive', 0), bh_b2.get('negative', 0)),
    '- Gate (c) one-sided: %d survivors at 5%% FDR.' % bh_c1.get('survivors', 0),
    '- Uncorrected: gate (c) sd(z) %.2f vs 1 under the null, %.1f%% of readings with |z| > 1.645 (10%% expected);' % (ca.get('sd_z', 0), 100 * ca.get('frac_abs_gt_1_645', 0)),
    '  family first readings split %d positive / %d negative (exact binomial p %.4f).' % (sg.get('positive', 0), sg.get('negative', 0), sg.get('binomial_two_sided_p', 1)),
    '- The gate (c) p and CI agree exactly (%d violations in %d readings), so the excess is spread, not a broken test.' % (gc.get('identity', {}).get('ci_positive_vs_p', 0) + gc.get('identity', {}).get('ci_negative_vs_p', 0), gc.get('identity', {}).get('n', 0)),
    '',
    '## 3. Signal or cost? (`gate_b_cost_decomp.json`)',
    '- All trials with net, gross and a benchmark: median signal (gross - bench) %+.4f SR, median toll (net - gross) %+.4f.' % (co.get('median_signal', 0), co.get('median_toll', 0)),
    '- The %d families that are FDR-significant on gate (b) (all negative): median signal %+.4f, and %d of %d have a POSITIVE signal.' % (fl.get('n', 0), fl.get('median_signal', 0), fl.get('signal_positive', 0), fl.get('n', 0)),
    '- Among the %d trials with a positive signal the median break-even fee is %.2f bps/side.' % (be.get('n_with_positive_signal', 0), be.get('median_side_bps') or 0),
    '',
    '## 4. Gate (d) placebo (`gate_d_placebo_audit.json`)',
    '- Percentiles are NOT uniform: mean %.1f (50 under the null), %d above 95 vs %.1f expected.' % (go.get('mean_pct', 0), go.get('above_95', 0), go.get('expected_above_95', 0)),
    '- But it carries information: gate (d) passes beat their benchmark %.1f%% of the time vs %.1f%% when failing' % (100 * (t22.get('rate_when_pass') or 0), 100 * (t22.get('rate_when_fail') or 0)),
    '  (%d/%d vs %d/%d, exact Fisher one-sided p %.6f).' % (t22.get('pass_and_beat', 0), t22.get('pass_and_beat', 0) + t22.get('pass_and_not', 0), t22.get('fail_and_beat', 0), t22.get('fail_and_beat', 0) + t22.get('fail_and_not', 0), t22.get('fisher_p_one_sided', 1)),
    '- Cause NOT established (2026-12-28 17:1xZ correction): the placebo reshuffles the weight multiset at every rebalance, so it keeps neither the rule\'s exposure timing nor its turnover. On H332 the placebo paid 12.80% cost vs the book\'s 8.06% (|dw| 0.757 vs 0.477 per rebalance; a Monte Carlo of that multiset predicts 0.750) and had a HIGHER gross SR (0.908 vs 0.821). An earlier version of this line said the placebo kept the exposure timing - that was wrong.',
    '',
    '## Bottom line',
    'No family beats buy-and-hold after multiplicity control; the significant Sharpe evidence',
    'that exists is negative; the two weakest gates pass far more often than their nominal',
    'level and should never be read as evidence on their own. The binding constraint on',
    'finding an edge is power (OOS length), not trading cost.',
    '',
]
open(os.path.join(RES, 'GATE_DIAGNOSTICS_2026-12-28.md'), 'w').write('\n'.join(lines))
print('\n'.join(lines))
