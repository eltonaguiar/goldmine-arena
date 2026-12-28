# How much more out-of-sample data would the gates need? (non-trial; changes no record)
#
# The measured MDE80 = 1.5117 * gate (b) CI half-width (the sealed family-power spec).
# SE(SR) shrinks as 1/sqrt(T) for T bars, so MDE80 also scales as 1/sqrt(T): to reach a
# target edge delta the family needs T * (MDE80/delta)^2 bars, i.e. (factor - 1) times
# its current OOS length more. One earliest trial per family, same unit set as the
# sealed pooled spec (trial family field; benchmark fallback order as there).
import glob, json, math, os

RES = os.path.dirname(os.path.abspath(__file__))
K_MDE = 1.5117
TARGETS = (0.5, 0.3, 0.2, 0.1)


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
        if not f:
            continue
        bn = (j.get('book_net') or {}).get('sr')
        be = None
        for k in ('bench_ew_basket', 'bench_ew_buyhold', 'bench_spy_buyhold'):
            d = j.get(k)
            if isinstance(d, dict) and isinstance(d.get('sr'), (int, float)):
                be = d['sr']
                break
        gb = j.get('gate_b') or {}
        ci = gb.get('ci90')
        n = j.get('oos_bars') or ((j.get('oos') or {}).get('A', {}) or {}).get('bars') if isinstance(j.get('oos'), dict) else j.get('oos_bars')
        if not (isinstance(bn, (int, float)) and isinstance(be, (int, float)) and isinstance(ci, list) and len(ci) == 2 and isinstance(n, int) and n > 0):
            continue
        if f not in fam or tr < fam[f]['trial']:
            fam[f] = dict(trial=tr, d=bn - be, half=(ci[1] - ci[0]) / 2, bars=n, path=b)
    return fam


def main():
    fam = load()
    rows = [v for v in fam.values()]
    mdes = sorted(K_MDE * r['half'] for r in rows)
    bars = sorted(r['bars'] for r in rows)
    med = lambda xs: xs[len(xs) // 2]
    out = dict(note='non-trial power projection from the stored gate (b) CIs',
               families=len(rows), median_mde80=round(med(mdes), 4), median_oos_bars=med(bars),
               targets={})
    for tgt in TARGETS:
        factors = sorted((m / tgt) ** 2 for m in mdes)
        reach = sum(1 for m in mdes if m <= tgt)
        out['targets'][str(tgt)] = dict(
            families_already_reaching=reach,
            median_extra_factor=round(med(factors), 3),
            median_extra_bars=int(round(med(bars) * (med(factors) - 1))) if med(factors) > 1 else 0,
            p25_extra_factor=round(factors[len(factors) // 4], 3),
            p75_extra_factor=round(factors[len(factors) * 3 // 4], 3),
            median_extra_years=round(med(bars) * (med(factors) - 1) / 252.0, 1) if med(factors) > 1 else 0.0)
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(RES, 'power_projection.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
