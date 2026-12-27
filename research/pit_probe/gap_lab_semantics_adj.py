#!/usr/bin/env python3
"""CORRECTED same-methodology gap: gap_lab_semantics.py used PIT open/close as served by Yahoo, which are
split-adjusted only, while data_eq_wide (the survivor roster) stores dividend-adjusted (total return) prices.
This version scales PIT opens to total-return the same way: open_adj = open * adjclose / close (splits are
already in Yahoo OHLC). Survivor path untouched. Step 1 must reproduce h210/h224's stored +0.7939 on the
survivor roster; then the PIT number is read. Non-trial analysis; paper research only."""
import csv, json, math, os

DIR = 'data_eq_wide'
START, END, FEE, LB = '2018-01-02', '2026-12-18', 0.0005, 21


def load_dir(d, use_adj=False):
    raw = {}
    for f in sorted(os.listdir(d)):
        if not f.endswith('.csv'):
            continue
        op, cl = {}, {}
        with open(os.path.join(d, f), newline='') as fh:
            rd = csv.DictReader(fh)
            for row in rd:
                dd = row.get('date') or row.get('')
                try:
                    o = float(row.get('open')); c = float(row.get('close'))
                except (TypeError, ValueError):
                    continue
                if not (dd and o > 0 and c > 0):
                    continue
                if use_adj and row.get('adjclose'):
                    try:
                        a = float(row['adjclose'])
                    except ValueError:
                        a = 0.0
                    if a > 0:
                        o = o * a / c
                        c = a
                op[dd] = o; cl[dd] = c
        if op:
            raw[f[:-4]] = (op, cl)
    return raw


surv = load_dir(DIR)
mem = {}
for row in csv.DictReader(open('data_pit/sp500_ticker_start_end.csv')):
    t = row['ticker'].strip()
    if t:
        mem[t] = (row['start_date'].strip(), row['end_date'].strip() or '9999-12-31')
pit_raw = load_dir('data_pit/yahoo', use_adj=True)
pit_raw = {t: v for t, v in pit_raw.items() if t in mem}

cal = sorted(set().union(*[set(cl) for _, cl in surv.values()]))
POS = {d: k for k, d in enumerate(cal)}
N = len(cal)


def ffill(raw):
    opens, valid = {}, {}
    for s, (op, cl) in raw.items():
        o = [0.0] * N; v = [False] * N; last = None
        for d, k in POS.items():
            if d in cl:
                last = op.get(d, last); v[k] = True
            o[k] = last if last is not None else 0.0
        opens[s], valid[s] = o, v
    return opens, valid


def vcum_of(valid):
    out = {}
    for s in valid:
        run = 0; o = [0] * N
        for k in range(N):
            if valid[s][k]:
                run += 1
            o[k] = run
        out[s] = o
    return out


def bench(opens, valid, members_fn):
    r_all = {s: [opens[s][j + 1] / opens[s][j] - 1.0 if opens[s][j] > 0 else 0.0 for j in range(N - 1)] for s in opens}
    vc = vcum_of(valid)
    out = []
    for j in range(N - 1):
        d = cal[j]
        if not (START <= d <= END):
            continue
        E = [s for s in members_fn(d) if s in opens and vc[s][j] >= LB + 1 and opens[s][j] > 0 and valid[s][j]]
        out.append(sum(r_all[s][j] for s in E) / len(E) if E else 0.0)
    out[0] -= FEE
    return out


def stats(rs):
    n = len(rs); m = sum(rs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in rs) / (n - 1))
    lv = 1.0
    for r in rs:
        lv *= 1 + r
    return dict(bars=n, sharpe=round(m / sd * math.sqrt(252), 4), cum_pct=round((lv - 1) * 100, 2))


so, sv = ffill(surv)
s = stats(bench(so, sv, lambda d: list(surv)))
po, pv = ffill(pit_raw)
p = stats(bench(po, pv, lambda d: [t for t, (a, b) in mem.items() if a <= d <= b]))
out = dict(window=[START, END], master_bars=N,
           note='PIT opens scaled to total-return by adjclose/close; survivor data_eq_wide is already total-return',
           survivor=s, pit=p, sharpe_gap=round(s['sharpe'] - p['sharpe'], 4),
           lab_stored_survivor=dict(sharpe=0.7939, cum_pct=205.51),
           reproduces_lab=abs(s['sharpe'] - 0.7939) < 0.002)
json.dump(out, open('research/pit_probe/gap_lab_semantics_adj.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
