# Gate marginals and co-occurrence (non-trial; changes no record).
#
# For every current trial: which of the four gates passed, how many, and how often each
# gate passes alone vs together with each other gate. With 242 trials and gates that are
# nominally one-sided 5% tests, the question is which gate is the sieve and whether the
# gates are independent of each other (under independence P(x and y) = P(x) P(y)).
import glob, json, itertools, os

RES = os.path.dirname(os.path.abspath(__file__))
GATES = ('gate_a', 'gate_b', 'gate_c', 'gate_d')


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
        flags = tuple(bool((d.get(g) or {}).get('pass_')) for g in GATES)
        rows.append(dict(trial=t, h=d.get('h') or d.get('hypothesis'), flags=flags, n=sum(flags)))
    return rows


def main():
    rows = load()
    n = len(rows)
    p = {g: sum(1 for r in rows if r['flags'][i]) / n for i, g in enumerate(GATES)}
    both = {}
    for i, j in itertools.combinations(range(4), 2):
        k = sum(1 for r in rows if r['flags'][i] and r['flags'][j])
        both['%s+%s' % (GATES[i][-1], GATES[j][-1])] = dict(
            observed=k, expected=round(p[GATES[i]] * p[GATES[j]] * n, 2),
            lift=round(k / (p[GATES[i]] * p[GATES[j]] * n), 2) if p[GATES[i]] * p[GATES[j]] else None)
    hist = {k: sum(1 for r in rows if r['n'] == k) for k in range(5)}
    out = dict(note='non-trial audit of the existing gate flags', n=n,
               pass_rate={g: round(p[g], 4) for g in GATES}, expected_rate=0.05,
               passes_histogram=hist, pair_observed_vs_independent=both,
               none_pass=hist[0], all_pass=hist[4])
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(RES, 'gate_marginals.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
