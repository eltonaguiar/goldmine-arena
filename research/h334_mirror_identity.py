# What the queued mirror-sign arm (livelab queue item 199) can and cannot show.
# Non-trial; changes no record.
#
# H334 book: 2 LOWEST combined rank at 2/8, 2 HIGHEST at 0. Gate (c) = mean return of
# its high-weight legs minus its low-weight legs. The mirror holds the 2 HIGHEST at 2/8
# and the 2 LOWEST at 0, so on the SAME dates its high-weight legs are exactly H334's
# low-weight legs. Therefore:
#   mirror gate (c) point estimate = - H334 gate (c) point estimate
#   mirror gate (c) bootstrap CI  = [-hi, -lo] of H334's CI, p_mirror = 1 - p_H334
# because the stationary-block bootstrap resamples the same periods and the difference
# series is negated. This script checks that against the H334 JSON and states what an
# independent confirmation would have to look like.
import json, os

RES = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(RES, 'h334', 'lab_crypto_xs_amihud_mom_combo_8.json')))
gc = d['gate_c']
x, (lo, hi), p = gc['mean_hi_minus_lo'], gc['ci90'], gc['p_le_0']
mirror = dict(mean_hi_minus_lo=-x, ci90=[-hi, -lo], p_le_0=1 - p,
               note='algebraic prediction for queue item 199 on the same grid and dates')
out = dict(h334=dict(trial=d['trial'], h=d['h'], gate_c=dict(mean_hi_minus_lo=x, ci90=[lo, hi], p_le_0=p),
                     gate_b=dict(sr_diff=d['gate_b']['sr_diff'], ci90=d['gate_b']['ci90'], p_le_0=d['gate_b']['p_le_0'])),
           mirror_prediction=mirror,
           why='the mirror holds exactly the weights H334 avoids, on the same dates, so its gate (c) series is the negation of H334\'s; the bootstrap distribution is the mirror image too',
           what_would_be_independent=[
               'a different asset panel (H335 already ran the combo on 27 ETFs: FAIL 1 of 4, gate (c) +7.14 bp CI [-15.85, +30.98] bp, p 0.31075, gate (b) -0.0106)',
               'future weeks (forward paper book) rather than the cached 2020-2026 grid',
               'more OOS bars: MDE80 for this family is %.4f SR, above the observed d %.4f' % (1.5117 * (d['gate_b']['ci90'][1] - d['gate_b']['ci90'][0]) / 2, d['gate_b']['sr_diff'])])
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(RES, 'h334_mirror_identity.json'), 'w'), indent=1)
