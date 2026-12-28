#!/usr/bin/env python3
"""EXPLORATORY companion to the sealed pooled-evidence spec - NOT the sealed reading.

The sealed spec (PRE_SPEC_pooled_evidence_20261227.md, sha256 d10e48a5...8774) fixes the
unit set to the results JSON 'family' field. That field is null for 145 of the 242
current trials, so the sealed set silently drops them. This companion keeps the SAME
statistic (T = mean book-minus-benchmark SR, one earliest trial per family, sign-flip
null) but assigns families with research/family_map.json when the field is null, so the
unit set is 202 families instead of 97. It is a robustness check on the DEFINITION, not
a replacement: the sealed spec and its results file are not touched, and this output goes
to pooled_evidence_mapconv.json.
"""
import glob, json, os
import numpy as np

SEED = 20261227
MC = 200000
RES = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(RES)
fmap = {k: v['family'] for k, v in json.load(open(os.path.join(ROOT, 'family_map.json')))['families'].items() if v.get('family')}

families, excluded = {}, []
_SKIP = ('.bak', '_before', '_old', '_copy', 'verify', 'bookkeeping', 'readback', 'snapshot')
for p in sorted(glob.glob(os.path.join(ROOT, 'h*', '*.json'))):
    if any(x in os.path.basename(p) for x in _SKIP):
        continue
    try:
        j = json.load(open(p))
    except Exception as e:
        excluded.append((os.path.basename(p), 'unreadable %s' % e))
        continue
    if not isinstance(j.get('trial'), int) or not (isinstance(j.get('book_net'), dict) or isinstance(j.get('oos'), dict)):
        continue
    tr = j.get('trial')
    hid = j.get('h')
    fam = j.get('family') or (fmap.get(hid) if isinstance(hid, str) else None)
    if not fam or not isinstance(tr, int):
        excluded.append((os.path.basename(p), 'no family or trial'))
        continue
    bn = (j.get('book_net') or {}).get('sr')
    be = None
    for path in ('bench_ew_basket', 'bench_ew_buyhold', 'bench_spy_buyhold'):
        d = j.get(path)
        if isinstance(d, dict) and isinstance(d.get('sr'), (int, float)):
            be = d['sr']
            break
    if be is None and isinstance(j.get('oos'), dict):
        for k in ('C_ew_buyhold_net', 'C_ew_buyhold', 'C_spy_buyhold_net'):
            d = j['oos'].get(k)
            if isinstance(d, dict) and isinstance(d.get('sharpe'), (int, float)):
                be = d['sharpe']
                break
    if not isinstance(bn, (int, float)) or not isinstance(be, (int, float)):
        excluded.append((os.path.basename(p), 'no book or benchmark SR'))
        continue
    if fam not in families or tr < families[fam]['trial']:
        families[fam] = dict(trial=tr, d=bn - be, path=os.path.basename(p))

K = len(families)
ds = np.array([v['d'] for v in sorted(families.values(), key=lambda v: v['trial'])])
T = float(ds.mean())
rng = np.random.default_rng(SEED)
hits, done = 0, 0
while done < MC:
    chunk = min(20000, MC - done)
    signs = rng.integers(0, 2, size=(chunk, K)) * 2 - 1
    ts = signs.dot(ds) / K
    hits += int((ts >= T).sum())
    done += chunk
p = (1 + hits) / (MC + 1)

out = dict(note='EXPLORATORY companion to the sealed pooled spec - family assigned via family_map.json when the field is null; not the sealed reading',
           families=K, mean_d=T, median_d=float(np.median(ds)), positive=int((ds > 0).sum()), negative=int((ds < 0).sum()),
           mc_flips=MC, seed=SEED, p_one_sided=p, excluded=len(excluded))
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(RES, 'pooled_evidence_mapconv.json'), 'w'), indent=1)
