import json, glob, collections

rows = []
for f in sorted(glob.glob('research/h*/h*_results.json')):
    try:
        d = json.load(open(f))
    except Exception:
        continue
    if 'trial' not in d:
        continue
    g = {k: (d.get(k) or {}) for k in ('gate_a','gate_b','gate_c','gate_d')}
    rows.append({
        'trial': d['trial'], 'h': d.get('h'), 'family': d.get('family'),
        'verdict': d.get('verdict'),
        'a': bool(g['gate_a'].get('pass_')), 'b': bool(g['gate_b'].get('pass_')),
        'c': bool(g['gate_c'].get('pass_')), 'd': bool(g['gate_d'].get('pass_')),
        'b_diff': g['gate_b'].get('sr_diff'),
        'b_lo': (g['gate_b'].get('ci90') or [None, None])[0],
        'd_pct': g['gate_d'].get('observed_pct'),
    })

# earliest trial per family (mirrors the pooled-evidence convention)
first = {}
for r in sorted(rows, key=lambda r: r['trial']):
    if r['family'] not in first:
        first[r['family']] = r
fam = list(first.values())

def stats(rs, label):
    n = len(rs)
    out = {'label': label, 'n_trials': n,
           'verdicts': dict(collections.Counter(r['verdict'] for r in rs)),
           'gate_pass': {k: sum(1 for r in rs if r[k]) for k in 'abcd'}}
    pat = collections.Counter(''.join(k for k in 'abcd' if r[k]) or 'none' for r in rs if r['verdict'] != 'PASS')
    out['fail_patterns'] = dict(pat.most_common())
    bs = [r['b_diff'] for r in rs if r['b_diff'] is not None]
    bs.sort()
    out['b_diff'] = {'n': len(bs), 'positive': sum(1 for x in bs if x > 0),
                     'median': round(bs[len(bs)//2], 4) if bs else None,
                     'min': round(bs[0], 4) if bs else None, 'max': round(bs[-1], 4) if bs else None}
    out['b_passed_but_overall_fail'] = sum(1 for r in rs if r['b'] and r['verdict'] != 'PASS')
    out['d_passed_but_overall_fail'] = sum(1 for r in rs if r['d'] and r['verdict'] != 'PASS')
    out['only_b_lost'] = sum(1 for r in rs if r['a'] and not r['b'] and r['c'] and r['d'])
    return out

def asset_class(family):
    fam = (family or '').upper()
    for c in ('CRYPTO', 'EQUITY', 'FX', 'FUT', 'ETF', 'CROSS'):
        if fam.startswith(c):
            return c
    return 'OTHER'

by = {}
for cls in sorted(set(asset_class(r['family']) for r in rows)):
    rs = [r for r in rows if asset_class(r['family']) == cls]
    bs = sorted(r['b_diff'] for r in rs if r['b_diff'] is not None)
    by[cls] = {'n': len(rs), 'b_median': round(bs[len(bs)//2], 4) if bs else None,
               'b_positive': sum(1 for x in bs if x > 0), 'b_n': len(bs)}

# a (b) CI lower bound inside -0.20..0 could in principle be explained by the
# survivorship haircut measured in the PIT audit (+0.09 strict .. +0.20 lab semantics)
los = [r['b_lo'] for r in rows if r['b_lo'] is not None]
in_win = [r for r in rows if r['b_lo'] is not None and -0.20 <= r['b_lo'] <= 0]
by_win = collections.Counter('unlabelled-early' if not r['family'] else asset_class(r['family']) for r in in_win)

res = {'source': 'research/h*/h*_results.json',
       'all_trials': stats(rows, 'all_trials'),
       'family_first': stats(fam, 'family_first'),
       'by_asset_class': by,
       'b_ci_lower': {'n': len(los), 'above_0': sum(1 for x in los if x > 0),
                      'in_pit_window_-0.20_to_0': sum(1 for x in los if -0.20 <= x <= 0),
                      'below_-0.20': sum(1 for x in los if x < -0.20),
                      'in_window_by_class': dict(sorted(by_win.items()))}}
json.dump(res, open('research/pit_probe/gate_binding_scan.json', 'w'), indent=1)
print(json.dumps(res, indent=1))
