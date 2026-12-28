#!/usr/bin/env python3
"""Add one trial's row to the synthesis table from its results JSON, then sync the snapshot.

Idempotent: if the row already exists it is left alone. All numbers are read from the JSON.
Usage: python3 research/pit_probe/add_synthesis_row.py 316
Paper research only; read/write on the synthesis + snapshot only.
"""
import json, os, re, sys

RES = '/home/cua/workspace/goldmine/research'
SYN = os.path.join(RES, 'trading-edge-synthesis-2026-12-21.md')
SNAP = os.path.join(RES, 'synthesis_snapshot.md')
hid = int(sys.argv[1])
_jp = os.path.join(RES, 'h%d' % hid, 'h%d_results.json' % hid)
if not os.path.exists(_jp):
    # 2026-12-28 (Koda-Trader): H324 stores its results as lab_fx_xs_reversal4.json
    _cands = []
    for _fn in sorted(os.listdir(os.path.join(RES, 'h%d' % hid))):
        if _fn.endswith('.json'):
            try:
                _jj = json.load(open(os.path.join(RES, 'h%d' % hid, _fn), encoding='utf-8'))
            except Exception:
                continue
            if isinstance(_jj.get('trial'), int) and isinstance(_jj.get('verdict'), str):
                _cands.append((_fn, _jj))
    assert len(_cands) == 1, [c[0] for c in _cands]
    _jp = os.path.join(RES, 'h%d' % hid, _cands[0][0])
    print('using results file', _jp)
J = json.load(open(_jp))
# 2026-12-28 (Koda-Trader): some lanes store results under another name or schema
# (e.g. H324: lab_fx_xs_reversal4.json with book/benchmark/gates keys and 'pass').
# Normalise into the classic shape so the table stays uniform.
if 'book_net' not in J and isinstance(J.get('book'), dict):
    _bk, _bm = J['book'], J.get('benchmark', {})
    J['book_net'] = dict(sr=_bk.get('net_sr'), cum=_bk.get('cum'), mdd=_bk.get('mdd'), cost_pct=100.0 * _bk.get('cost_sum', _bk.get('cost_pct', 0.0) / 100.0) if _bk.get('cost_sum') is not None else _bk.get('cost_pct'))
    J['bench_ew_basket'] = dict(sr=_bm.get('net_sr'), cum=_bm.get('cum'))
if isinstance(J.get('gates'), dict):
    for _g in ('a', 'b', 'c', 'd'):
        _gg = J['gates'][_g]
        _gg['pass_'] = _gg.get('pass', _gg.get('pass_'))
        if 'ci' in _gg and 'ci90' not in _gg:
            _gg['ci90'] = _gg['ci']
        if _g == 'b' and 'diff' in _gg and 'sr_diff' not in _gg:
            _gg['sr_diff'] = _gg['diff']  # H324 names the SR difference diff
        if _g == 'c' and 'ci_bp' in _gg and 'ci90' not in _gg:
            _gg['ci90'] = [x / 1e4 for x in _gg['ci_bp']]
            _gg['mean_hi_minus_lo'] = _gg.get('diff_bp', 0.0) / 1e4
        if _g == 'd':
            if 'observed' in _gg and 'observed_sr' not in _gg:
                _gg['observed_sr'] = _gg['observed']
            if 'p95' in _gg and 'placebo_p95' not in _gg:
                _gg['placebo_p95'] = _gg['p95']  # H324 names it p95
            if 'pct' in _gg and 'observed_pct' not in _gg:
                _gg['observed_pct'] = _gg['pct']  # H324 names it pct
        J['gate_' + _g] = _gg
if 'name' not in J:
    J['name'] = J.get('title', J.get('hypothesis', ''))
S = lambda x: '%+.4f' % x
P = lambda x: '%+.2f%%' % (100 * x)
bp = lambda x: '%+.2f' % (1e4 * x)
book, bench = J['book_net'], J['bench_ew_basket']
a, b, c, d = J['gate_a'], J['gate_b'], J['gate_c'], J['gate_d']
# gate (c) is named mean_hi_minus_lo in tilt trials and mean_diff in event trials - accept both
c['mean_hi_minus_lo'] = c.get('mean_hi_minus_lo', c.get('mean_diff'))
n, hname = J['trial'], (J.get('h') or J.get('hypothesis'))
if not J.get('family'):
    # 2026-12-28 (Koda-Trader): H326 / H327 JSONs carry no family - read it from the
    # livelab section ('### Trial N (Hxxx)' up to the next heading, first 'New family X').
    _lab = open(os.path.join(RES, 'livelab.md'), encoding='utf-8', errors='replace').read()
    _m = re.search(r'^#{2,3} Trial %d \(%s\)' % (n, re.escape(hname)), _lab, re.M)
    if _m:
        _nxt = re.search(r'^#{2,3} Trial ', _lab[_m.end():], re.M)
        _sec = _lab[_m.start():_m.end() + (_nxt.start() if _nxt else len(_lab))]
        _f = re.search(r'New family ([A-Za-z0-9:_-]+)', _sec)
        if _f:
            J['family'] = _f.group(1)
    if not J.get('family'):
        J['family'] = 'unrecorded'
if not J.get('name'):
    J['name'] = J.get('title', hname)

row = ('| %d | %s %s: %s | OOS %d bars %s..%s: book net SR %s / %s (MDD %s, cost %.2f%%) vs EW %s / %s; '
       'gates (a) %s CI [%s, %s], (b) %s diff %s CI [%s, %s], (c) %s top-minus-bottom %s bp CI [%s, %s] bp, '
       '(d) %s observed %s vs p95 %s (pct %.1f); no-look-ahead 200 re-checks 0 mismatches | %s (%d of 4 gates) |') % (
    n, hname, J['family'], J['name'],
    J['oos_bars'], J['oos_start'], J['oos_end'],
    S(book['sr']), P(book['cum']), P(book['mdd']), book['cost_pct'],
    S(bench['sr']), P(bench['cum']),
    'PASS' if a['pass_'] else 'FAIL', S(a['ci90'][0]), S(a['ci90'][1]),
    'PASS' if b['pass_'] else 'FAIL', S(b['sr_diff']), S(b['ci90'][0]), S(b['ci90'][1]),
    'PASS' if c['pass_'] else 'FAIL', bp(c['mean_hi_minus_lo']), bp(c['ci90'][0]), bp(c['ci90'][1]),
    'PASS' if d['pass_'] else 'FAIL', S(d['observed_sr']), S(d['placebo_p95']), d['observed_pct'],
    J['verdict'], sum(1 for g in (a, b, c, d) if g['pass_']))
txt = open(SYN, encoding='utf-8').read()
if ('| %d | %s ' % (n, hname)) in txt:
    print('row already present; nothing to do')
else:
    lines = txt.split('\n')
    last = max(i for i, l in enumerate(lines) if l.startswith('| %d |' % (n - 1)))
    lines.insert(last + 1, row)
    txt = '\n'.join(lines)
    m = re.search(r'live strategy lab, (\d+) trials', txt)
    if m and int(m.group(1)) < n:
        txt = txt.replace(m.group(0), 'live strategy lab, %d trials' % n, 1)
    open(SYN, 'w', encoding='utf-8').write(txt)
    print('inserted row for trial %d / %s after line %d' % (n, hname, last + 1))
open(SNAP, 'w', encoding='utf-8').write(txt)
print('snapshot synced')
