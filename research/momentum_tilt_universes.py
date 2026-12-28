# The cross-sectional momentum tilt across five universes (non-trial; changes no record).
#
# H218 (4 coins), H219 (6 mega-caps), H220 (8 coins), H221 (27 ETFs), H222 (20 mutual funds)
# are the SAME mechanism (long recent winners, short recent losers, fully invested) on
# different universes. Under a true small edge all five point estimates should be
# positive even though few reach significance at these OOS lengths - which is what a
# replication test asks: how many of five have d > 0, and does the sign test reject 0?
import json, math, os

RES = os.path.dirname(os.path.abspath(__file__))
TRIALS = [(217, 'h218/h218_results.json', '4 coins'), (218, 'h219/h219_results.json', '6 mega-caps'),
          (219, 'h220/h220_results.json', '8 coins'), (220, 'h221/h221_results.json', '27 ETFs'),
          (221, 'h222/h222_results.json', '20 mutual funds')]


rows = []
for t, f, label in TRIALS:
    d = json.load(open(os.path.join(RES, f)))
    bn = (d.get('book_net') or {}).get('sr')
    be = None
    for k in ('bench_ew_basket', 'bench_ew_buyhold', 'bench_spy_buyhold'):
        v = d.get(k)
        if isinstance(v, dict) and isinstance(v.get('sr'), (int, float)):
            be = v['sr']
            break
    gb = d.get('gate_b') or {}
    rows.append(dict(trial=t, h=d.get('h'), family=d.get('family'), universe=label,
                     book=bn, bench=be, d=round(bn - be, 4), p=gb.get('p_le_0'), ci=gb.get('ci90'),
                     oos_bars=d.get('oos_bars')))

pos = sum(1 for r in rows if r['d'] > 0)
sig = [r['h'] for r in rows if isinstance(r['ci'], list) and r['ci'][0] > 0]
n = len(rows)
one_sided = sum(math.comb(n, i) for i in range(pos, n + 1)) / 2 ** n
out = dict(note='non-trial: the same XS momentum mechanism on five universes', rows=rows,
           positive=pos, n=n, one_sided_sign_test_p=round(one_sided, 4),
           significant=[r for r in rows if r['h'] in sig])
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(RES, 'momentum_tilt_universes.json'), 'w'), indent=1)
