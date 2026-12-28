# Why is gate (d) miscalibrated? Test the turnover explanation (non-trial; changes no record).
#
# The placebo reshuffles the weight multiset at every rebalance, so it trades MORE than a
# persistent book (measured on H332: |dw| 0.757 vs 0.477 per rebalance) and pays more cost.
# If that is the cause, trials that PASS gate (d) should be the ones with LOWER book cost
# per bar. This compares cost per 1,000 OOS bars (and gross SR minus benchmark) between
# gate (d) passes and failures, with an exact permutation test on the median difference.
import glob, json, os, random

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
        bn, bg = d.get('book_net') or {}, d.get('book_gross') or {}
        n = d.get('oos_bars')
        if not isinstance(gd.get('observed_pct'), (int, float)) or not isinstance(n, int) or n <= 0:
            continue
        cost = bn.get('cost_pct')
        be = None
        for k in ('bench_ew_basket', 'bench_ew_buyhold', 'bench_spy_buyhold'):
            v = d.get(k)
            if isinstance(v, dict) and isinstance(v.get('sr'), (int, float)):
                be = v['sr']
                break
        rows.append(dict(trial=t, h=d.get('h') or d.get('hypothesis'), pass_=bool(gd.get('pass_')),
                         pct=gd['observed_pct'],
                         cost_per_kbars=None if not isinstance(cost, (int, float)) else 1000.0 * cost / n,
                         gross_vs_bench=None if not (isinstance(bg.get('sr'), (int, float)) and isinstance(be, (int, float))) else bg['sr'] - be))
    return rows


def med_perm(rows, key, seed=20261228):
    a = [r[key] for r in rows if r['pass_'] and r[key] is not None]
    b = [r[key] for r in rows if not r['pass_'] and r[key] is not None]
    med = lambda xs: sorted(xs)[len(xs) // 2]
    obs = med(a) - med(b)
    pool, rng, cnt = a + b, random.Random(seed), 0
    for _ in range(20000):
        rng.shuffle(pool)
        if med(pool[:len(a)]) - med(pool[len(a):]) >= obs:
            cnt += 1
    return dict(key=key, n_pass=len(a), n_fail=len(b), median_pass=round(med(a), 4), median_fail=round(med(b), 4),
                diff=round(obs, 4), permutation_p_one_sided=round((1 + cnt) / 20001, 5))


def main():
    rows = load()
    out = dict(note='non-trial: is gate (d) miscalibration a turnover effect?', n=len(rows),
               n_pass=sum(1 for r in rows if r['pass_']),
               cost_per_kbars=med_perm(rows, 'cost_per_kbars'),
               gross_vs_bench=med_perm(rows, 'gross_vs_bench'))
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(RES, 'gate_d_turnover.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
