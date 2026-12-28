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
                       gc=mean, gc_ci=ci, gc_pass=gc.get('pass_'), gc_n=gc.get('n_periods'),
                       gb=gb.get('sr_diff'), gb_ci=gb.get('ci90'),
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
    json.dump(dict(note='non-trial audit over current results JSONs', json_convention=s_json, map_convention=s_map,
                   json_families=rows_json, map_families=rows_map),
              open(os.path.join(RES, 'family_replication_audit.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
