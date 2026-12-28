# Cross-class mechanism meta-analysis (non-trial; changes no record).
#
# The lab tests the same mechanism on different asset classes under different family
# names (e.g. 12-1 momentum on 8 proxies, crypto, futures, FX, ETFs). One family at a
# time that is noise; if a mechanism has real forecast content its gate (c) leg spread
# should keep its SIGN across classes. This groups families by mechanism, lists each
# class reading, and runs an exact sign test (under the null each sign is a fair coin).
# Magnitudes are never pooled across classes - the units differ (bp/wk, bp/mo, %).
import glob, json, math, os, re, collections

RES = os.path.dirname(os.path.abspath(__file__))

# ordered: the first pattern that matches names the mechanism
MECH = [
    ('12-1 momentum', r'12[-_]?1|12-1'),
    ('momentum tilt (short lookback)', r'xs-mom|momentum-tilt|mom28|mom-persist|rank-stability'),
    ('low-vol tilt / portfolio', r'lowvol'),
    ('reversal tilt', r'reversal'),
    ('min-variance portfolio', r'minvar'),
    ('drawdown control overlay', r'dd-control|drawdown'),
    ('inverse-vol portfolio', r'invvol'),
    ('trend / tsmom overlay', r'tsmom|trend'),
    ('skewness tilt', r'skew'),
    ('max diversification', r'maxdiv'),
    ('correlation tilt', r'lowcorr|corr'),
    ('vol targeting', r'voltarget|vol-target|voltarget'),
    ('12-1 + trend/dd gate', r'12-1.*(gate|dd)'),
]


def mechanism(family):
    f = family or ''
    for label, pat in MECH:
        if re.search(pat, f, re.I):
            return label
    return 'other: ' + f.split(':')[-1]


def load():
    rows, p_rows, seen = [], [], set()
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
        p = gc.get('p_le_0')
        fam = d.get('family')
        if fam and isinstance(p, (int, float)) and math.isfinite(p):
            p_rows.append(dict(family=fam, cls=fam.split(':')[0], p=p))
        if x is None or not isinstance(p, (int, float)) or not math.isfinite(x):
            continue
        if not fam:
            continue
        rows.append(dict(trial=t, h=d.get('h') or d.get('hypothesis'), family=fam,
                         cls=fam.split(':')[0], mech=mechanism(fam), x=x, p=p,
                         unit='bp' if abs(x) > 1 else 'frac'))
    return rows, p_rows


def binom_two_sided(k, n):
    tail = sum(math.comb(n, i) for i in range(min(k, n - k) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def main():
    rows, p_rows = load()
    groups = collections.defaultdict(list)
    for r in rows:
        groups[r['mech']].append(r)
    out, lines = {}, []
    for mech, rs in sorted(groups.items(), key=lambda kv: -len({r['cls'] for r in kv[1]})):
        classes = sorted({r['cls'] for r in rs})
        fams = sorted({r['family'] for r in rs})
        if len(fams) < 3:
            continue
        signs = [1 if r['x'] > 0 else (-1 if r['x'] < 0 else 0) for r in rs]
        pos, neg = signs.count(1), signs.count(-1)
        n = pos + neg
        p = binom_two_sided(pos, n) if n else None
        # conservative variant: one reading per class (its earliest trial), because the
        # same panels are reused across families and the readings are not independent
        per_class = {}
        for r in sorted(rs, key=lambda r: r['trial']):
            per_class.setdefault(r['cls'], r)
        cs = [1 if r['x'] > 0 else (-1 if r['x'] < 0 else 0) for r in per_class.values()]
        cp, cn = cs.count(1), cs.count(-1)
        pc = binom_two_sided(cp, cp + cn) if cp + cn else None
        out[mech] = dict(n_readings=len(rs), n_families=len(fams), classes=classes,
                         positive=pos, negative=neg, sign_test_p=None if p is None else round(p, 4),
                         class_positive=cp, class_negative=cn, class_sign_test_p=None if pc is None else round(pc, 4),
                         readings=[dict(family=r['family'], trial=r['trial'], h=r['h'], x=r['x'], unit=r['unit'], p=r['p']) for r in sorted(rs, key=lambda r: (r['cls'], r['trial']))])
        lines.append('%-30s %d families / %d classes  +%d / -%d  sign-test p %s  | per-class +%d / -%d p %s' % (
            mech, len(fams), len(classes), pos, neg, 'n/a' if p is None else '%.4f' % p, cp, cn, 'n/a' if pc is None else '%.4f' % pc))
        for r in out[mech]['readings']:
            lines.append('    %-34s trial %3d %-12s %+12.4f %s' % (r['family'], r['trial'], r['h'], r['x'], r['unit']))
    # where does the forecast-content evidence concentrate? per asset class, count the
    # readings with q = min(p, 1-p) < 0.05 against 5% of that class's readings.
    cls_rows = collections.defaultdict(list)
    for r in p_rows:
        cls_rows[r['cls']].append(r)
    concentration = {}
    for c, rs in sorted(cls_rows.items(), key=lambda kv: -len(kv[1])):
        if len(rs) < 10:
            continue
        qs = [min(r['p'], 1 - r['p']) for r in rs]
        concentration[c] = dict(n=len(rs), q_below_05=sum(1 for v in qs if v < 0.05),
                                expected=round(0.05 * len(rs), 2),
                                positive=sum(1 for r in rs if r['p'] < 0.05),
                                negative=sum(1 for r in rs if r['p'] > 0.95))
        lines.append('class %-9s n=%-3d q<0.05 %-2d (expected %.2f)  positive %d / negative %d' % (
            c, len(rs), concentration[c]['q_below_05'], concentration[c]['expected'],
            concentration[c]['positive'], concentration[c]['negative']))
    print('\n'.join(lines))
    json.dump(dict(note='cross-class mechanism sign test over gate (c) leg spreads; magnitudes not pooled', mechanisms=out, class_concentration=concentration), open(os.path.join(RES, 'mechanism_meta.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
