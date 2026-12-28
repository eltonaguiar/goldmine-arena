# Forward paper ledger for the two 4-of-4 PASS rules (non-trial; changes no record).
#
# H218 (trial 217): 4-coin XS momentum tilt - 28-day return rank, top 3/8, bottom 1/8,
# other two 1/4, weekly, 5 bps/side.
# H334 (trial 333): 8-coin Amihud+momentum combo tilt - 60-bar Amihud rank + 20-bar
# momentum rank, 2 lowest combined at 2/8, 2 highest at 0, rest 1/8, weekly, 5 bps/side.
#
# Each run recomputes every weekly decision from the cached daily bars and APPENDS only
# the weeks not yet in research/forward_paper_ledger.jsonl (key: rule + execution date),
# so it is idempotent and the file accumulates as new weekly bars arrive. A week's return
# is the open-to-open return from its execution date to the next execution date.
#
# It is a forward tracker only: no record, no counter, no gate, no promotion.
import csv, datetime as dt, functools, json, os

ROOT = '/home/cua/workspace/goldmine'
LEDGER = os.path.join(ROOT, 'research', 'forward_paper_ledger.jsonl')
FEE = 0.0005


def load(sym, with_vol=False):
    op, cl, vo = {}, {}, {}
    with open(os.path.join(ROOT, 'data_proof', sym + '.csv'), newline='') as fh:
        rd = csv.reader(fh)
        hdr = next(rd)
        io, ic, ia = hdr.index('open'), hdr.index('close'), hdr.index('adjclose')
        iv = hdr.index('volume') if 'volume' in hdr else None
        for row in rd:
            if not row or not row[0]:
                continue
            try:
                o, c, a = float(row[io]), float(row[ic]), float(row[ia])
            except (ValueError, IndexError):
                continue
            if not (o > 0 and c > 0 and a > 0):
                continue
            op[row[0]], cl[row[0]] = o * (a / c), a
            if iv is not None:
                try:
                    v = float(row[iv])
                except ValueError:
                    v = 0.0
                vo[row[0]] = v if v == v and v > 0 else 0.0
    return (op, cl, vo) if with_vol else (op, cl)


def week_key(d):
    y, w, _ = dt.date.fromisoformat(d).isocalendar()
    return (y, w)


def weekly_weights(rule):
    if rule == 'H218':
        syms = ['ADA', 'BTC', 'ETH', 'SOL']
        order = {c: k for k, c in enumerate(syms)}
        raw = {c: load(c + '-USD') for c in syms}
        grid = sorted(set.intersection(*[set(raw[c][1]) for c in syms]))
        op = {c: [raw[c][0][d] for d in grid] for c in syms}
        cl = {c: [raw[c][1][d] for d in grid] for c in syms}
        dec = [i for i in range(28, len(grid) - 1) if week_key(grid[i + 1]) != week_key(grid[i])]
        out = {}
        for i in dec:
            ranked = sorted(syms, key=lambda c: (-(cl[c][i] / cl[c][i - 28] - 1.0), order[c]))
            out[grid[i + 1]] = {ranked[0]: 0.375, ranked[1]: 0.25, ranked[2]: 0.25, ranked[3]: 0.125}
        return grid, op, cl, out
    if rule == 'H334':
        syms = ['BTC', 'ETH', 'SOL', 'ADA', 'DOGE', 'XRP', 'LTC', 'BCH']
        raw = {c: load(c + '-USD', True) for c in syms}
        grid = sorted(set.intersection(*[set(raw[c][1]) for c in syms]))
        op = {c: [raw[c][0][d] for d in grid] for c in syms}
        cl = {c: [raw[c][1][d] for d in grid] for c in syms}
        vo = {c: [raw[c][2].get(d, 0.0) for d in grid] for c in syms}
        N = len(grid)
        rc = {c: [0.0] + [abs(cl[c][t] / cl[c][t - 1] - 1.0) for t in range(1, N)] for c in syms}
        dec = [i for i in range(60, N - 1) if week_key(grid[i + 1]) != week_key(grid[i])]
        out = {}
        for i in dec:
            am = {}
            for c in syms:
                tot = 0.0
                for t in range(i - 59, i + 1):
                    dv = vo[c][t] * cl[c][t] / 1e6
                    if dv > 0:
                        tot += rc[c][t] / dv
                am[c] = tot / 60.0
            sc = {c: cl[c][i] / cl[c][i - 20] - 1.0 for c in syms}
            ra = {c: r for r, c in enumerate(sorted(syms, key=lambda c: (-am[c], c)))}
            rs = {c: r for r, c in enumerate(sorted(syms, key=lambda c: (-sc[c], c)))}
            comb = {c: ra[c] + rs[c] for c in syms}
            by = sorted(syms, key=lambda c: (comb[c], c))
            w = {c: 1.0 / len(syms) for c in syms}
            for c in by[:2]:
                w[c] = 2.0 / len(syms)
            for c in by[-2:]:
                w[c] = 0.0
            out[grid[i + 1]] = w
        return grid, op, cl, out
    raise ValueError(rule)


def existing():
    keys = set()
    if os.path.exists(LEDGER):
        for ln in open(LEDGER, encoding='utf-8'):
            ln = ln.strip()
            if ln:
                j = json.loads(ln)
                keys.add((j['rule'], j['exec_date']))
    return keys


def weeks(rule):
    """Daily open-to-open returns with the held weights, exactly as the trial script does
    (weights constant inside a week = re-weighted daily), then compounded into the week."""
    grid, op, cl, w_exec = weekly_weights(rule)
    syms = sorted({s for w in w_exec.values() for s in w})
    exec_idx = {i for i, d in enumerate(grid) if d in w_exec}
    dates = sorted(w_exec)
    next_exec = {dates[k]: dates[k + 1] for k in range(len(dates) - 1)}
    cur = None
    prev_w = None
    acc = {}  # exec_date -> running product
    order = []
    for j in range(len(grid) - 1):
        if j in exec_idx:
            cur = w_exec[grid[j]]
            if prev_w is None:
                c = FEE * sum(abs(v) for v in cur.values())
            else:
                c = FEE * sum(abs(cur.get(s, 0.0) - prev_w.get(s, 0.0)) for s in syms)
            prev_w = cur
            acc[grid[j]] = dict(exec_date=grid[j], bars=j + 1, gross=1.0, net=1.0, ew=1.0)
            order.append(grid[j])
        elif cur is None:
            continue
        else:
            c = 0.0
        ret = {s: op[s][j + 1] / op[s][j] - 1.0 for s in syms}
        g = sum(cur.get(s, 0.0) * ret[s] for s in syms)
        ew = sum(ret.values()) / len(syms)
        a = acc[order[-1]]
        a['gross'] *= 1.0 + g
        a['net'] *= 1.0 + (g - c)
        a['ew'] *= 1.0 + ew
        a['weight_sum'] = sum(cur.values())
        a['next_exec_date'] = grid[j + 1]
    recs = []
    for ex in order[:-1]:  # the last week is not closed yet
        a = acc[ex]
        recs.append(dict(rule=rule, exec_date=ex, next_exec_date=a['next_exec_date'], bars=a['bars'],
                          weights=w_exec[ex], gross=round(a['gross'] - 1.0, 8), cost=round((1 + (a['gross'] - 1.0)) - (1 + (a['net'] - 1.0)), 8),
                          net=round(a['net'] - 1.0, 8), ew=round(a['ew'] - 1.0, 8)))
    return recs


def main():
    have = existing()
    added = 0
    for rule in ('H218', 'H334'):
        for r in weeks(rule):
            if (rule, r['exec_date']) not in have:
                with open(LEDGER, 'a', encoding='utf-8') as fh:
                    fh.write(json.dumps(r) + '\n')
                added += 1
    rows = [json.loads(l) for l in open(LEDGER, encoding='utf-8') if l.strip()]
    summary = {}
    cum = lambda xs: functools.reduce(lambda a, x: a * (1 + x), xs, 1.0) - 1.0
    for rule in ('H218', 'H334'):
        rs = sorted([r for r in rows if r['rule'] == rule], key=lambda r: r['exec_date'])
        if not rs:
            continue
        sub = [r for r in rs if r['exec_date'] >= '2020-01-01']
        summary[rule] = dict(weeks=len(rs), first=rs[0]['exec_date'], last=rs[-1]['exec_date'],
                              oos_weeks=len(sub), oos_net_cum=round(cum([r['net'] for r in sub]), 4),
                              oos_ew_cum=round(cum([r['ew'] for r in sub]), 4),
                              oos_weeks_book_beats_ew=sum(1 for r in sub if r['net'] > r['ew']))
    print('ledger rows appended this run: %d' % added)
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
