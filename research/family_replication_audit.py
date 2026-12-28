# Family-level replication audit (non-trial analysis; changes no record).
#
# Groups the current trial results by strategy family and asks whether a family's
# evidence agrees trial to trial: sign of gate (c) forecast content, sign of gate (b)
# Sharpe difference, and whether any trial in the family passed all four gates.
#
# Two family conventions are reported:
#   json - the trial's own `family` field only (the unit set the sealed pooled
#          evidence spec research/pooled/PRE_SPEC_pooled_evidence_20261227.md used)
#   map  - json, else the research/family_map.json sidecar (H id -> family parsed
#          from the livelab heading), else the livelab section of the trial
# A re-run that only fixed leg labels is collapsed to its later reading (it reports
# the same statistic mirrored, x -> -x, with the same n_periods).
# No record file is edited.
import glob, json, os, re, collections

RES = os.path.dirname(os.path.abspath(__file__))
FAM_RE = re.compile(r'[Nn]ew family `?([A-Z][A-Z0-9]*:[A-Za-z0-9:_.\-]+)')
HDR_RE = re.compile(r'(?:^### Trial (\d+) \((H\d+)\)|\*\*Trial (\d+) / (H\d+))', re.M)


def livelab_families():
    txt = open(os.path.join(RES, 'livelab.md'), encoding='utf-8', errors='replace').read()
    heads = list(HDR_RE.finditer(txt))
    out = {}
    for i, m in enumerate(heads):
        trial = int(m.group(1) or m.group(3))
        seg = txt[m.end():heads[i + 1].start() if i + 1 < len(heads) else len(txt)]
        f = FAM_RE.search(seg)
        if f and trial not in out:
            out[trial] = f.group(1).rstrip('.')
    return out


def load_trials():
    rows = {}
    for f in glob.glob(os.path.join(RES, 'h*', '*.json')):
        base = os.path.basename(f)
        if any(x in base for x in ('.bak', '_before', '_old', '_copy')):
            continue
        try:
            d = json.load(open(f))
        except Exception:
            continue
        t = d.get('trial')
        if not isinstance(t, int) or t in rows:
            continue
        gc, gb = d.get('gate_c') or {}, d.get('gate_b') or {}
        # gate (c) schemas differ across generations: take the first numeric point
        # estimate and the first numeric CI; sign and CI-excludes-0 is what matters
        mean = next((gc[k] for k in ('mean_hi_minus_lo', 'mean_active_diff', 'mean_top_minus_bottom',
                                     'mean_in_minus_out', 'diff_bp') if isinstance(gc.get(k), (int, float))), None)
        ci = next((gc[k] for k in ('ci90', 'ci90_bp') if isinstance(gc.get(k), list) and len(gc[k]) == 2), None)
        rows[t] = dict(h=d.get('h') or d.get('hypothesis'), family=d.get('family'),
                       path=os.path.relpath(f, RES), verdict=d.get('verdict'),
                       gc=mean, gc_ci=ci, gc_pass=gc.get('pass_'), gc_n=gc.get('n_periods'), gc_p=gc.get('p_le_0'),
                       gb=gb.get('sr_diff'), gb_ci=gb.get('ci90'), gb_p=gb.get('p_le_0'),
                       n_pass=sum(1 for k in ('gate_a', 'gate_b', 'gate_c', 'gate_d') if (d.get(k) or {}).get('pass_')))
    return rows


def sgn(x):
    return 0 if x is None or x == 0 else (1 if x > 0 else -1)


def group(trials, fam_of):
    g = collections.defaultdict(list)
    for t in sorted(trials):
        g[fam_of(t)].append(t)
    return g


def collapse_relabels(ts, trials):
    keep, dropped = [], {}
    for t in ts:
        r = trials[t]
        mirror = None
        for u in keep:
            q = trials[u]
            if (r['gc'] is not None and q['gc'] is not None and r['gc_n'] == q['gc_n']
                    and abs(r['gc'] + q['gc']) < 1e-12):
                mirror = u
                break
        if mirror is None:
            keep.append(t)
        else:
            dropped[t] = mirror
    return keep, dropped


def summarize(g, trials):
    multi = {k: v for k, v in g.items() if len(v) > 1 and k != 'UNASSIGNED'}
    rows = []
    for name, ts in sorted(multi.items()):
        readings, relabels = collapse_relabels(ts, trials)
        gc = [(t, trials[t]['gc'], trials[t]['gc_ci']) for t in readings if trials[t]['gc'] is not None]
        gb = [(t, trials[t]['gb']) for t in readings if trials[t]['gb'] is not None]
        sc = {sgn(x) for _, x, _ in gc}
        sb = {sgn(x) for _, x in gb}
        rows.append(dict(family=name, trials=ts, readings=readings, relabelled=relabels, k=len(ts),
                         c_signs=sorted(sc), c_conflict=len(sc) > 1,
                         b_signs=sorted(sb), b_conflict=len(sb) > 1,
                         c_significant=[t for t, x, ci in gc if ci and (ci[0] > 0 or ci[1] < 0)],
                         any_4of4=[t for t in ts if trials[t]['n_pass'] == 4]))
    out = dict(trials=len(trials), families=len(g),
               single_trial_families=sum(1 for k, v in g.items() if len(v) == 1),
               multi_trial_families=len(multi),
               relabelled_reruns=sum(len(r['relabelled']) for r in rows),
               multi_trial_c_conflict=sum(r['c_conflict'] for r in rows),
               multi_trial_b_conflict=sum(r['b_conflict'] for r in rows),
               families_with_significant_c=sum(1 for r in rows if r['c_significant']),
               families_with_any_4of4=sum(1 for k, v in g.items() if k != 'UNASSIGNED' and any(trials[t]['n_pass'] == 4 for t in v)),
               unassigned=len(g.get('UNASSIGNED', [])))
    return out, rows


def main():
    fm = json.load(open(os.path.join(RES, 'family_map.json')))
    fmap = {k: v['family'] for k, v in fm['families'].items() if v.get('family')}
    lab, trials = livelab_families(), load_trials()

    g_json = group(trials, lambda t: trials[t]['family'] or 'UNASSIGNED')

    def fam_map(t):
        r = trials[t]
        if r['family']:
            return r['family']
        if r['h'] and r['h'] in fmap:
            return fmap[r['h']]
        return lab.get(t, 'UNASSIGNED')
    g_map = group(trials, fam_map)

    s_json, rows_json = summarize(g_json, trials)
    s_map, rows_map = summarize(g_map, trials)
    print('== convention json (trial family field only; the sealed pooled unit set)')
    print(json.dumps(s_json, indent=1))
    print('== convention map (json, else family_map sidecar, else livelab section)')
    print(json.dumps(s_map, indent=1))
    for label, rows in (('json', rows_json), ('map', rows_map)):
        print('\n-- [%s] multi-trial families (family | trials | gate(c) signs | significant c | gate(b) signs | relabel):' % label)
        for r in sorted(rows, key=lambda r: -r['k']):
            print(' %-40s %-18s c=%-8s sig=%-10s b=%-8s relabel=%s' % (r['family'], r['trials'], r['c_signs'], r['c_significant'] or '-', r['b_signs'], r['relabelled'] or '-'))
        ap = [(r['family'], r['any_4of4']) for r in rows if r['any_4of4']]
        print(' 4-of-4 families among the multi-trial ones: %s (families_with_any_4of4 in the summary counts every family)' % (ap or 'none'))
    # multiplicity: one first reading per family, one-sided p-values (uniform under the null)
    def multiplicity(fam_of, key_p, key_x):
        first = {}
        for t in sorted(trials):
            f = fam_of(t)
            if f == 'UNASSIGNED' or f in first:
                continue
            r = trials[t]
            if r[key_p] is not None:
                first[f] = (t, r[key_p], r[key_x])
        n = len(first)
        # two-sided-style q: the gate is one-sided, and a big p means the effect is strong
        # in the OTHER direction (p > 0.95 = the mean is significantly negative)
        q = {f: min(v[1], 1 - v[1]) for f, v in first.items()}
        qs = sorted(q.values())
        thr = 0.05 / n if n else None
        best_f = min(q, key=lambda f: (q[f], first[f][1] > 0.5)) if first else None
        return dict(families=n, q_below_05=sum(1 for v in qs if v < 0.05),
                    expected_below_05=round(0.05 * n, 2), q_below_01=sum(1 for v in qs if v < 0.01),
                    expected_below_01=round(0.01 * n, 2),
                    positive_direction=sum(1 for v in first.values() if v[1] < 0.05),
                    negative_direction=sum(1 for v in first.values() if v[1] > 0.95),
                    min_q=qs[0] if qs else None, bonferroni_threshold=thr,
                    min_q_survives_bonferroni=(qs[0] < thr) if qs else None, min_q_family=best_f,
                    min_q_family_p=first[best_f][1] if best_f else None)

    def bh(pvals, alpha):
        # Benjamini-Hochberg: largest k with p(k) <= k/m*alpha; report the q-values and the
        # set that survives. One-sided p, so the direction of each survivor is reported too.
        ps = sorted(pvals)
        m = len(ps)
        cut, qs = 0, [1.0] * m
        for i in range(m - 1, -1, -1):
            q = min(qs[i + 1] if i + 1 < m else 1.0, ps[i] * m / (i + 1))
            qs[i] = q
            if cut == 0 and ps[i] <= (i + 1) / m * alpha:
                cut = i + 1
        return dict(alpha=alpha, m=m, survivors=cut, q_at_cut=qs[cut - 1] if cut else None, sorted_p=ps)

    def fdr(fam_of, key_p, two_sided=False):
        # two_sided=False: BH on the gate's own one-sided p (it can only certify the
        # intended direction). two_sided=True: BH on q = min(p, 1-p), an exploratory
        # reading that can also certify the MIRROR direction (the book is worse).
        first = {}
        for t in sorted(trials):
            f = fam_of(t)
            r = trials[t]
            if f == 'UNASSIGNED' or f in first or r[key_p] is None:
                continue
            p = r[key_p]
            first[f] = (min(p, 1 - p) if two_sided else p, p)
        ps = [v[0] for v in first.values()]
        out = {}
        for alpha in (0.05, 0.10):
            r = bh(ps, alpha)
            cut = r['sorted_p'][r['survivors'] - 1] if r['survivors'] else None
            surv = [f for f, v in first.items() if cut is not None and v[0] <= cut]
            r.pop('sorted_p')
            r['positive'] = sum(1 for f in surv if first[f][1] < 0.5)
            r['negative'] = sum(1 for f in surv if first[f][1] > 0.5)
            r['survivors_named'] = sorted(surv)
            out['fdr_%02d' % round(alpha * 100)] = r
        return out

    mult = {'gate_c': multiplicity(fam_map, 'gc_p', 'gc'), 'gate_b': multiplicity(fam_map, 'gb_p', 'gb'),
            'bh_gate_c': fdr(fam_map, 'gc_p'), 'bh_gate_b': fdr(fam_map, 'gb_p'),
            'bh_two_sided_gate_c': fdr(fam_map, 'gc_p', True), 'bh_two_sided_gate_b': fdr(fam_map, 'gb_p', True)}
    print('== multiplicity over family first readings (map convention)')
    print(json.dumps(mult, indent=1))
    json.dump(dict(note='non-trial audit over current results JSONs', multiplicity=mult, json_convention=s_json, map_convention=s_map,
                   json_families=rows_json, map_families=rows_map),
              open(os.path.join(RES, 'family_replication_audit.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
