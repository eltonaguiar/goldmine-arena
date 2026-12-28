# Does in-sample performance predict out-of-sample performance? (non-trial; changes no record)
#
# For every current trial that stores an in-sample Sharpe and a book net Sharpe, this
# measures the shrinkage (OOS - IS) and the rank correlation across trials. If IS were
# informative about OOS, the rank correlation would be clearly positive; the classic
# overfitting fingerprint is a correlation at or below zero. Spearman rho with an exact
# permutation null (10,000 shuffles, fixed seed). Read-only.
import glob, json, math, os, random

RES = os.path.dirname(os.path.abspath(__file__))
SEED, PERM = 20261228, 10000


def load():
    rows, seen = [], set()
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
        isr = (d.get('in_sample') or {}).get('sr')
        osr = (d.get('book_net') or {}).get('sr')
        if isinstance(isr, (int, float)) and isinstance(osr, (int, float)) and math.isfinite(isr) and math.isfinite(osr):
            rows.append(dict(trial=t, h=d.get('h') or d.get('hypothesis'), family=d.get('family'), is_sr=isr, oos_sr=osr))
    return rows


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    for pos, i in enumerate(order):
        r[i] = float(pos)
    return r


def pearson(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den if den else 0.0


def spearman(x, y):
    return pearson(ranks(x), ranks(y))


def main():
    rows = load()
    xs = [r['is_sr'] for r in rows]
    ys = [r['oos_sr'] for r in rows]
    rho = spearman(xs, ys)
    rng = random.Random(SEED)
    idx = list(range(len(xs)))
    hits = 0
    for _ in range(PERM):
        rng.shuffle(idx)
        if spearman(xs, [ys[i] for i in idx]) >= rho:
            hits += 1
    # the raw rho can be a PANEL effect: trials on the same data share both readings.
    # Residualise each reading inside its class (family prefix), then correlate again.
    fmap = {k: v['family'] for k, v in json.load(open(os.path.join(RES, 'family_map.json')))['families'].items() if v.get('family')}
    groups = {}
    for r in rows:
        fam = r['family'] or fmap.get(r['h']) or '?'
        groups.setdefault(fam.split(':')[0], []).append(r)
    rx, ry = [], []
    for g, rs in groups.items():
        if len(rs) < 2:
            continue
        mi = sum(r['is_sr'] for r in rs) / len(rs)
        mo = sum(r['oos_sr'] for r in rs) / len(rs)
        for r in rs:
            rx.append(r['is_sr'] - mi)
            ry.append(r['oos_sr'] - mo)
    rho_within = spearman(rx, ry) if len(rx) > 2 else None
    hits_w = 0
    if rho_within is not None:
        idx2 = list(range(len(rx)))
        for _ in range(PERM):
            rng.shuffle(idx2)
            if spearman(rx, [ry[i] for i in idx2]) >= rho_within:
                hits_w += 1
    # selection question: do the TOP in-sample trials stay on top OOS?
    k = max(1, len(rows) // 10)
    top_is = sorted(rows, key=lambda r: -r['is_sr'])[:k]
    ranked_oos = sorted(rows, key=lambda r: -r['oos_sr'])
    oos_rank = {r['trial']: i for i, r in enumerate(ranked_oos)}
    top_is_oos_median_rank = sorted(oos_rank[r['trial']] for r in top_is)[k // 2]
    top_is_in_top_decile = sum(1 for r in top_is if oos_rank[r['trial']] < k)
    shrink = sorted(r['oos_sr'] - r['is_sr'] for r in rows)
    med = shrink[len(shrink) // 2]
    out = dict(note='non-trial: IS -> OOS information audit', n=len(rows), spearman_rho=round(rho, 4),
               permutation_p_one_sided=round((1 + hits) / (PERM + 1), 4), permutations=PERM, seed=SEED,
               median_shrinkage=round(med, 4), shrinkage_negative=sum(1 for v in shrink if v < 0),
               median_is_sr=round(sorted(xs)[len(xs) // 2], 4), median_oos_sr=round(sorted(ys)[len(ys) // 2], 4),
               selection=dict(top_decile=k, top_is_in_top_oos_decile=top_is_in_top_decile,
                                expected_if_independent=round(k * k / len(rows), 2),
                                median_oos_rank_of_top_is=top_is_oos_median_rank, expected_rank_if_independent=round((len(rows) - 1) / 2, 1)),
               within_class=dict(n=len(rx), spearman_rho=None if rho_within is None else round(rho_within, 4),
                                 permutation_p_one_sided=None if rho_within is None else round((1 + hits_w) / (PERM + 1), 4)))
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(RES, 'is_oos_shrinkage.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
