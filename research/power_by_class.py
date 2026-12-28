# Where does the lab have power? (non-trial; changes no record)
#
# Per asset class (family prefix), the OOS length and the gate (b) CI half-width of the
# earliest trial of each family (the sealed unit convention), and the implied MDE80 =
# 1.5117 x half-width. Answers: which classes are long enough to detect an edge?
import glob, json, math, os

RES = os.path.dirname(os.path.abspath(__file__))
K = 1.5117


def load():
    fam, seen = {}, set()
    for p in sorted(glob.glob(os.path.join(RES, 'h*', '*.json'))):
        b = os.path.basename(p)
        if any(x in b for x in ('.bak', '_before', '_old', '_copy', 'verify', 'bookkeeping', 'readback', 'snapshot')):
            continue
        try:
            j = json.load(open(p))
        except Exception:
            continue
        tr = j.get('trial')
        if not isinstance(tr, int) or tr in seen:
            continue
        seen.add(tr)
        f = j.get('family')
        gb = j.get('gate_b') or {}
        ci = gb.get('ci90')
        n = j.get('oos_bars')
        if not f or not (isinstance(ci, list) and len(ci) == 2) or not isinstance(n, int) or n <= 0:
            continue
        bn = (j.get('book_net') or {}).get('sr')
        be = None
        for k in ('bench_ew_basket', 'bench_ew_buyhold', 'bench_spy_buyhold'):
            dd = j.get(k)
            if isinstance(dd, dict) and isinstance(dd.get('sr'), (int, float)):
                be = dd['sr']
                break
        d = bn - be if isinstance(bn, (int, float)) and isinstance(be, (int, float)) else None
        if f not in fam or tr < fam[f]['trial']:
            fam[f] = dict(trial=tr, cls=f.split(':')[0], bars=n, half=(ci[1] - ci[0]) / 2, h=j.get('h'), d=d)
    return fam


def main():
    fam = load()
    groups = {}
    for v in fam.values():
        v['mde'] = K * v['half']
        groups.setdefault(v['cls'], []).append(v)
    med = lambda xs: sorted(xs)[len(xs) // 2]
    out = {}
    for c, rs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        if len(rs) < 2:
            continue
        bars = [r['bars'] for r in rs]
        mdes = [r['mde'] for r in rs]
        best = min(rs, key=lambda r: r['mde'])
        withd = [r for r in rs if r['d'] is not None]
        # a tiny MDE can be a degenerate comparison (book ~= benchmark, so the paired SE
        # is tiny) rather than power - flag families whose |d| and MDE are both small
        degenerate = [r['h'] for r in withd if abs(r['d']) < 0.05 and r['mde'] < 0.05]
        out[c] = dict(families=len(rs), median_oos_bars=med(bars), max_oos_bars=max(bars),
                      median_mde80=round(med(mdes), 4), best_mde80=round(best['mde'], 4),
                      best_family=best['h'], best_family_d=None if best['d'] is None else round(best['d'], 4),
                      median_abs_d_over_mde=None if not withd else round(med([abs(r['d']) / r['mde'] for r in withd]), 3),
                      detectable_own_edge=sum(1 for r in withd if abs(r['d']) >= r['mde']),
                      degenerate_tiny_both=degenerate, bars_per_year=252)
    print(json.dumps(out, indent=1))
    json.dump(dict(note='non-trial: OOS length and MDE80 by class, earliest trial per family', classes=out),
              open(os.path.join(RES, 'power_by_class.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
