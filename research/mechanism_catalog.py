#!/usr/bin/env python3
"""Descriptive catalog of gate (c) - the mechanism/forecast-content gate - across every recorded trial.

Read-only over research/h*/h*_results.json; no new test, no trial number, no promotion. Reports, as-is:
  - every trial with a numeric gate_c point estimate and CI, grouped by whether the CI excluded 0 (PASS)
    or spanned it, and which side the point estimate fell on;
  - the same split for the 12-1 momentum family specifically, since that is the lab's most-repeated mechanism.
No p-value is interpreted here beyond what each trial already recorded; this changes no verdict.
"""
import json, glob, re
from collections import defaultdict

rows = []
def _norm(j):
    # 2026-12-28 (Koda-Trader): some lanes store results under another name and
    # schema (H321: lab_fx_vol_target_ew4.json, H324-H328: lab_*.json with
    # gates.{a,b,c,d}); normalise so their gate (c) is catalogued like the rest.
    if isinstance(j.get('gates'), dict):
        for _g in ('a', 'b', 'c', 'd'):
            _gg = dict(j['gates'].get(_g) or {})
            if 'ci90' not in _gg and isinstance(_gg.get('ci'), list):
                _gg['ci90'] = _gg['ci']
            if 'ci90_bp' not in _gg and isinstance(_gg.get('ci_bp'), list):
                _gg['ci90_bp'] = _gg['ci_bp']
            if 'diff_bp' not in _gg and isinstance(_gg.get('diff_bp'), (int, float)):
                _gg['diff_bp'] = _gg['diff_bp']
            if _g != 'c' or isinstance(_gg.get('ci90'), list) or isinstance(_gg.get('ci90_bp'), list):
                j.setdefault('gate_' + _g, _gg)
    if not j.get('h') and j.get('hypothesis'):
        j['h'] = j['hypothesis']
    return j

_paths = sorted(glob.glob('research/h*/h*_results.json'))
_seen = set()
for _p in _paths:
    try:
        _t = json.load(open(_p)).get('trial')
    except Exception:
        _t = None
    _seen.add(_t)
for _p in sorted(glob.glob('research/h*/*.json')):
    if _p.endswith('_results.json'):
        continue
    try:
        _j = json.load(open(_p))
    except Exception:
        continue
    if isinstance(_j.get('trial'), int) and isinstance(_j.get('verdict'), str) and _j.get('prereg_sha256') and _j['trial'] not in _seen:
        _paths.append(_p)
        _seen.add(_j['trial'])
for p in _paths:
    j = _norm(json.load(open(p)))
    gc = j.get('gate_c')
    if not isinstance(gc, dict):
        continue
    # gate (c) field names differ across trials; generalise with unit handling:
    #   ci90 (fraction) -> any numeric mean_* field ; ci90_bp (basis points) -> diff_bp
    mean, ci, unit = None, None, None
    if isinstance(gc.get('ci90'), list) and len(gc['ci90']) == 2:
        lo, hi = gc['ci90']
        cand = [(k, v) for k, v in gc.items() if k.startswith('mean_') and isinstance(v, (int, float))]
        inside = [(k, v) for k, v in cand if lo - 1e-12 <= v <= hi + 1e-12]
        if inside or cand:
            k, mean = (inside or cand)[0]
            ci, unit = gc['ci90'], 'frac'
        else:
            # the CI is stored but no numeric mean_* field: keep the row (its SIGN is still readable from the CI)
            mean, ci, unit = None, gc['ci90'], 'frac (mean not stored)'
    elif isinstance(gc.get('ci90_bp'), list) and len(gc['ci90_bp']) == 2 and isinstance(gc.get('diff_bp'), (int, float)):
        mean, ci, unit = gc['diff_bp'], gc['ci90_bp'], 'bp'
    if ci is None:
        continue
    # gate (c) must be a FORECAST-CONTENT test; a cost/turnover difference is a different gate
    kind = 'cost' if any(('cost' in k) or ('turnover' in k) for k in gc if k.startswith('mean_')) else 'mechanism'
    rows.append(dict(trial=j.get('trial'), h=j.get('h'), family=j.get('family'), mean=mean, lo=ci[0], hi=ci[1], unit=unit, kind=kind,
                     verdict=j.get('verdict')))

rows.sort(key=lambda r: (r['trial'] if isinstance(r['trial'], int) else 10**9))
mech = [r for r in rows if r['kind'] == 'mechanism']
cost = [r for r in rows if r['kind'] == 'cost']
pos = [r for r in mech if r['lo'] > 0]
neg = [r for r in mech if r['hi'] < 0]
span = [r for r in mech if r['lo'] <= 0 <= r['hi']]
print('trials with a numeric gate (c): %d (%d forecast-content, %d cost/turnover - the latter excluded from the mechanism counts)' % (len(rows), len(mech), len(cost)))
print('  CI entirely ABOVE 0 (mechanism significant, predicted direction): %d' % len(pos))
print('  CI entirely BELOW 0 (significant, OPPOSITE direction):            %d' % len(neg))
print('  CI spans 0 (no significant mechanism):                           %d' % len(span))
print()
sig = pos + neg
uniq = sorted(set((round(r['lo'], 6), round(r['hi'], 6)) for r in sig))
ne = [r for r in mech if not (r['lo'] > 0 or r['hi'] < 0 or r['lo'] <= 0 <= r['hi'])]  # NaN or undefined CI
print()
print('not evaluable (%d):' % len(ne))
for r in ne:
    print('  trial %-4s %-4s %-38s mean not stored CI [%s, %s]' % (r['trial'], r['h'], (r['family'] or '')[:38], r['lo'], r['hi']))
print()
print('significant mechanisms (CI excludes 0): %d trials but only %d DISTINCT CI intervals - repeated arms of the same mechanism are not independent confirmations' % (len(sig), len(uniq)))
for r in pos + neg:
    print('  trial %-4s %-4s %-38s mean %+12.6f CI [%+12.6f, %+12.6f] %-6s %s' % (r['trial'], r['h'], (r['family'] or '')[:38], float('nan') if r['mean'] is None else r['mean'], r['lo'], r['hi'], r['unit'], 'positive' if r['lo'] > 0 else 'NEGATIVE'))

m12 = [r for r in rows if r['family'] and '12-1' in r['family'] or (r['family'] and 'momentum-12' in r['family'])]
print()
print('12-1 momentum family trials: %d | CI above 0: %d | spans 0: %d | below 0: %d' % (
    len(m12), sum(1 for r in m12 if r['lo'] > 0), sum(1 for r in m12 if r['lo'] <= 0 <= r['hi']), sum(1 for r in m12 if r['hi'] < 0)))
for r in m12:
    print('  trial %-4s %-4s %-38s mean %+12.6f CI [%+12.6f, %+12.6f] %s' % (r['trial'], r['h'], (r['family'] or '')[:38], r['mean'], r['lo'], r['hi'], r['unit']))

json.dump(dict(trials_with_gate_c=len(rows), ci_above_zero=len(pos), ci_below_zero=len(neg), ci_spans_zero=len(span), rows=rows),
          open('research/mechanism_catalog.json', 'w'), indent=1)
print('\nwrote research/mechanism_catalog.json')
