# Gate (c) sign audit (non-trial; changes no record).
#
# Question: the family-level multiplicity block shows gate (c) significant far more
# often than chance, in BOTH directions. Is that excess a broken test, or genuine
# heterogeneity between families?
#
# 1. Internal consistency: a percentile bootstrap must satisfy CI excludes 0  <=>
#    p < 0.05 or p > 0.95 (same draws for both). Checked exactly.
# 2. Calibration: from the CI width, SE = half-width / 1.645, z = x / SE; compare the
#    distribution of z with a standard normal (sd 1, 10% with |z| > 1.645).
# 3. Sign split of family first readings with q = min(p, 1-p) < 0.05, exact two-sided
#    binomial p under a fair coin.
# 4. Dispersion at family level.
import glob, json, math, os

RES = os.path.dirname(os.path.abspath(__file__))
Phi = lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2)))


def binom_two_sided(k, n):
    tail = sum(math.comb(n, i) for i in range(min(k, n - k) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def load():
    rows, seen, bad = [], set(), []
    for f in glob.glob(os.path.join(RES, 'h*', '*.json')):
        if any(x in os.path.basename(f) for x in ('.bak', '_before', '_old', '_copy')):
            continue
        try:
            d = json.load(open(f))
        except Exception:
            continue
        t = d.get('trial')
        if not isinstance(t, int) or t in seen:
            continue
        seen.add(t)
        gc = d.get('gate_c') or {}
        x = next((gc[k] for k in ('mean_hi_minus_lo', 'mean_active_diff', 'mean_top_minus_bottom',
                                 'mean_in_minus_out', 'diff_bp') if isinstance(gc.get(k), (int, float))), None)
        ci = next((gc[k] for k in ('ci90', 'ci90_bp') if isinstance(gc.get(k), list) and len(gc[k]) == 2), None)
        p = gc.get('p_le_0')
        if x is None or ci is None or not isinstance(p, (int, float)):
            continue
        if not all(map(math.isfinite, [x, p, *ci])) or ci[1] == ci[0]:
            bad.append(dict(trial=t, h=d.get('h') or d.get('hypothesis'), family=d.get('family'),
                            path=os.path.relpath(f, RES), x=x, ci=ci, p=p))
            continue
        half = (ci[1] - ci[0]) / 2
        rows.append(dict(trial=t, family=d.get('family'), h=d.get('h') or d.get('hypothesis'),
                         x=x, ci=ci, p=p, z=x / half * 1.645, q=min(p, 1 - p)))
    return rows, bad


def sd(vs):
    m = sum(vs) / len(vs)
    return (sum((v - m) ** 2 for v in vs) / (len(vs) - 1)) ** 0.5


def main():
    rows, bad = load()
    identity = dict(n=len(rows),
                    ci_positive_vs_p=sum(1 for r in rows if (r['ci'][0] > 0) != (r['p'] < 0.05)),
                    ci_negative_vs_p=sum(1 for r in rows if (r['ci'][1] < 0) != (r['p'] > 0.95)))

    zs = [r['z'] for r in rows]
    calib = dict(n=len(zs), sd_z=round(sd(zs), 3), null_sd=1.0,
                 frac_abs_gt_1_645=round(sum(1 for v in zs if abs(v) > 1.645) / len(zs), 3),
                 frac_pos_gt=round(sum(1 for v in zs if v > 1.645) / len(zs), 3),
                 frac_neg_gt=round(sum(1 for v in zs if v < -1.645) / len(zs), 3),
                 expected_abs=0.10)

    fmap = {k: v['family'] for k, v in json.load(open(os.path.join(RES, 'family_map.json')))['families'].items() if v.get('family')}
    first = {}
    for r in sorted(rows, key=lambda r: r['trial']):
        fam = r['family'] or (fmap.get(r['h']) if r['h'] else None)
        if fam and fam not in first:
            first[fam] = r
    fr = list(first.values())
    sig = [r for r in fr if r['q'] < 0.05]
    pos = sum(1 for r in sig if r['p'] < 0.5)
    signs = dict(families=len(fr), significant=len(sig), positive=pos, negative=len(sig) - pos,
                 binomial_two_sided_p=round(binom_two_sided(pos, len(sig)), 4) if sig else None)
    fz = [r['z'] for r in fr]
    fam_disp = dict(n=len(fz), sd_z=round(sd(fz), 3), frac_abs_gt_1_645=round(sum(1 for v in fz if abs(v) > 1.645) / len(fz), 3),
                    frac_q_below_05=round(sum(1 for r in fr if r['q'] < 0.05) / len(fr), 3), expected_frac=0.05)

    nonfinite = dict(n=len(bad), items=[dict(trial=b['trial'], h=b['h'], family=b['family'], path=b['path']) for b in bad])
    out = dict(note='non-trial audit of the existing gate (c) numbers',
               identity=identity, calibration=calib, signs=signs, family_dispersion=fam_disp, non_finite=nonfinite)
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(RES, 'gate_c_sign_audit.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
