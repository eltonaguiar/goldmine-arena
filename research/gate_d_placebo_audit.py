# Gate (d) placebo calibration audit (non-trial; changes no record).
#
# Gate (d) passes when the book's observed net SR sits at or above the 95th percentile
# of the placebo distribution (same dates, same weight multiset, shuffled assignment).
# If the placebo is honest and the rules have no edge, the observed percentile should be
# UNIFORM on 0..100: mean 50, 5% of trials above 95, 5% below 5. This checks that, overall
# and per asset class, and reports which trials sit at the top.
import glob, json, math, os

RES = os.path.dirname(os.path.abspath(__file__))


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
        gd = d.get('gate_d') or {}
        pct = gd.get('observed_pct')
        if not isinstance(pct, (int, float)):
            continue
        name = d.get('name') or ''
        fam = d.get('family') or ''
        cls = (fam or name).split(':')[0].split('_')[0].upper() or '?'
        bn = (d.get('book_net') or {}).get('sr')
        be = None
        for k in ('bench_ew_basket', 'bench_ew_buyhold', 'bench_spy_buyhold'):
            v = d.get(k)
            if isinstance(v, dict) and isinstance(v.get('sr'), (int, float)):
                be = v['sr']
                break
        rows.append(dict(trial=t, h=d.get('h') or d.get('hypothesis'), pct=pct, cls=cls,
                         pass_=gd.get('pass_'), p=gd.get('p_one_sided'), n=gd.get('n'),
                         beats_bench=None if not (isinstance(bn, (int, float)) and isinstance(be, (int, float))) else bn > be,
                         net=bn, bench=be))
    return rows


def ks_uniform(ps):
    # one-sample Kolmogorov-Smirnov against U(0,1) with the asymptotic p-value
    xs = sorted(p / 100.0 for p in ps)
    n = len(xs)
    d = max(max((i + 1) / n - x, x - i / n) for i, x in enumerate(xs))
    lam = (math.sqrt(n) + 0.12 + 0.11 / math.sqrt(n)) * d
    p = 2 * sum((-1) ** (k - 1) * math.exp(-2 * k * k * lam * lam) for k in range(1, 100))
    return d, max(0.0, min(1.0, p))


def main():
    rows = load()
    pcts = [r['pct'] for r in rows]
    n = len(pcts)
    d, p = ks_uniform(pcts)
    mean = sum(pcts) / n
    over = dict(n=n, mean_pct=round(mean, 2), median_pct=round(sorted(pcts)[n // 2], 2),
                above_95=sum(1 for x in pcts if x >= 95), expected_above_95=round(0.05 * n, 2),
                below_05=sum(1 for x in pcts if x <= 5), expected_below_05=round(0.05 * n, 2),
                ks_D=round(d, 4), ks_p=round(p, 4),
                binom_p_above_95=None, pass_=sum(1 for r in rows if r['pass_']))
    # one-sided binomial p for >= above_95 successes at 5%
    k = over['above_95']
    over['binom_p_above_95'] = round(sum(math.comb(n, i) * 0.05 ** i * 0.95 ** (n - i) for i in range(k, n + 1)), 4)
    dp = [r for r in rows if r['pass_']]
    over['gate_d_passes'] = len(dp)
    over['gate_d_passes_beating_bench'] = sum(1 for r in dp if r['beats_bench'])
    over['gate_d_passes_known'] = sum(1 for r in dp if r['beats_bench'] is not None)
    over['all_trials_beating_bench'] = sum(1 for r in rows if r['beats_bench'])
    over['all_trials_known'] = sum(1 for r in rows if r['beats_bench'] is not None)
    # 2x2: gate (d) pass vs actually beating the benchmark (exact Fisher one-sided)
    tab = {(1, 1): 0, (1, 0): 0, (0, 1): 0, (0, 0): 0}
    for r in rows:
        if r['beats_bench'] is not None:
            tab[(1 if r['pass_'] else 0, 1 if r['beats_bench'] else 0)] += 1

    def fisher(a, b, c, d):
        # one-sided p for the table [[a, b], [c, d]] (a = pass and beat)
        n = a + b + c + d
        row1, col1 = a + b, a + c
        def hyp(x):
            return math.comb(row1, x) * math.comb(n - row1, col1 - x) / math.comb(n, col1)
        obs = hyp(a)
        return sum(hyp(x) for x in range(max(0, col1 - (n - row1)), min(row1, col1) + 1) if hyp(x) <= obs + 1e-12)

    a, b, c, d = tab[(1, 1)], tab[(1, 0)], tab[(0, 1)], tab[(0, 0)]
    over['two_by_two'] = dict(pass_and_beat=a, pass_and_not=b, fail_and_beat=c, fail_and_not=d,
                              rate_when_pass=round(a / (a + b), 3) if a + b else None,
                              rate_when_fail=round(c / (c + d), 3) if c + d else None,
                              fisher_p_one_sided=round(fisher(a, b, c, d), 6))
    per_class = {}
    for c in sorted({r['cls'] for r in rows}):
        sub = [r['pct'] for r in rows if r['cls'] == c]
        per_class[c] = dict(n=len(sub), mean_pct=round(sum(sub) / len(sub), 2), above_95=sum(1 for x in sub if x >= 95))
    top = sorted(rows, key=lambda r: -r['pct'])[:10]
    out = dict(note='non-trial audit of the existing gate (d) placebo percentiles', overall=over,
               per_class=per_class, top=[dict(trial=r['trial'], h=r['h'], cls=r['cls'], pct=r['pct'], pass_=r['pass_']) for r in top])
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(RES, 'gate_d_placebo_audit.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
