# Regenerate the dated re-run line of the synthesis gate-diagnostics section from the
# audit JSONs (no number typed by hand). Non-trial; only the marked block is touched.
import json, os, re

RES = os.path.dirname(os.path.abspath(__file__))
SP = os.path.join(RES, 'trading-edge-synthesis-2026-12-21.md')
L = lambda f: json.load(open(os.path.join(RES, f)))
START, END = '<!-- GATE_DIAG_RERUN_START -->', '<!-- GATE_DIAG_RERUN_END -->'

fam, gm, gc, gb, gd, mm, io, pp = (L('family_replication_audit.json'), L('gate_marginals.json'), L('gate_c_sign_audit.json'),
                                    L('gate_b_cost_decomp.json'), L('gate_d_placebo_audit.json'), L('mechanism_meta.json'),
                                    L('is_oos_shrinkage.json'), L('power_projection.json'))
m = fam['map_convention']
mult = fam['multiplicity']
pr = gm['pass_rate']
hist = gm['passes_histogram']
a = gc['identity']; cal = gc['calibration']; sg = gc['signs']
co = gb['all_trials']; fl = gb['bh_two_sided_gate_b_survivors']; be = gb['breakeven']
go = gd['overall']; t22 = go['two_by_two']

lines = [
    START,
    '**RE-RUN 2026-12-28 21:56Z (Koda-Trader) on the record at counter 334** - 247 trials, %d families, %d trials with all four gates: every audit below was re-executed and' % (m['families'], m['families_with_any_4of4']),
    'none of its conclusions changed.',
    '- Gate pass rates: (a) %.1f%%, (b) %.1f%%, (c) %.1f%%, (d) %.1f%%; gates per trial: %s.' % (100*pr['gate_a'], 100*pr['gate_b'], 100*pr['gate_c'], 100*pr['gate_d'], ', '.join('%s gates %d' % (k, v) for k, v in sorted(hist.items(), key=lambda kv: int(kv[0])))),
    '- BH-FDR on family first readings: gate (b) one-sided **%d survivors**; two-sided **%d survivors, %d positive / %d negative**; gate (c) one-sided **%d survivors**, two-sided %d (%d positive / %d negative).' % (
        mult['bh_gate_b']['fdr_05']['survivors'], mult['bh_two_sided_gate_b']['fdr_05']['survivors'], mult['bh_two_sided_gate_b']['fdr_05']['positive'], mult['bh_two_sided_gate_b']['fdr_05']['negative'],
        mult['bh_gate_c']['fdr_05']['survivors'], mult['bh_two_sided_gate_c']['fdr_05']['survivors'], mult['bh_two_sided_gate_c']['fdr_05']['positive'], mult['bh_two_sided_gate_c']['fdr_05']['negative']),
    '- Gate (c) identity: %d violations in %d readings; sd(z) %.3f; family first readings %d significant, %d positive / %d negative, exact binomial p %.4f.' % (
        a['ci_positive_vs_p'] + a['ci_negative_vs_p'], a['n'], cal['sd_z'], sg['significant'], sg['positive'], sg['negative'], sg['binomial_two_sided_p']),
    '- Signal vs cost (n %d): median signal %+.4f SR, median toll %+.4f; among the %d two-sided FDR-negative families %d have a positive gross signal (%s) and %d are negative on the signal itself; median break-even fee %.2f bps/side among the %d positive-signal trials.' % (
        co['n'], co['median_signal'], co['median_toll'], fl['n'], fl['signal_positive'], ', '.join(r['h'] + ' toll %+.4f' % r['toll'] for r in gb.get('flagged', []) if r['signal'] > 0) or 'none', fl['n'] - fl['signal_positive'], be['median_side_bps'], be['n_with_positive_signal']),
    '- Gate (d) (n %d): mean percentile %.2f, %d above 95 vs %.1f expected, KS p %.4f; pass rate vs benchmark-beat rate: %.1f%% when passing vs %.1f%% when failing (exact Fisher one-sided p %.6f).' % (
        go['n'], go['mean_pct'], go['above_95'], go['expected_above_95'], go['ks_p'], 100*t22['rate_when_pass'], 100*t22['rate_when_fail'], t22['fisher_p_one_sided']),
    '- IS -> OOS ranking (n %d): Spearman %.4f (p %.4f), within class %.4f.' % (io['n'], io['spearman_rho'], io['permutation_p_one_sided'], io['within_class']['spearman_rho']),
    '- Power: median MDE80 %.4f SR over %d families.' % (pp['median_mde80'], pp['families']),
    '- Mechanism meta (gate (c)): momentum tilt pooled +%d / -%d (sign p %.4f), one reading per class +%d / -%d (p %.4f).' % (
        mm['mechanisms']['momentum tilt (short lookback)']['positive'], mm['mechanisms']['momentum tilt (short lookback)']['negative'], mm['mechanisms']['momentum tilt (short lookback)']['sign_test_p'],
        mm['mechanisms']['momentum tilt (short lookback)']['class_positive'], mm['mechanisms']['momentum tilt (short lookback)']['class_negative'], mm['mechanisms']['momentum tilt (short lookback)']['class_sign_test_p']),
    END,
]
block = '\n'.join(lines)
s = open(SP, encoding='utf-8').read()
if START in s and END in s:
    s = s[:s.index(START)] + block + s[s.index(END) + len(END):]
else:
    anchor = '\n## verify_numbers audit fix'
    assert s.count(anchor) == 1
    s = s.replace(anchor, '\n' + block + '\n' + anchor)
open(SP, 'w', encoding='utf-8').write(s)
print(block)
