#!/usr/bin/env python3
"""Robustness of the +0.0901 PIT gap to the 14 tickers with >80% single-bar jumps.

Drops those tickers from the PIT universe (ticker-reuse / corporate-event hazard seen in
research/pit_probe/yahoo_dq.json) and recomputes the same strict close-to-close comparison.
Output: research/pit_probe/gap_drop_jump_names.json. Paper research only.
"""
import csv, json, math, os

START, END = '2018-01-02', '2026-12-18'
JUMPY = ['HIG', 'HUBB', 'LUMN', 'LVS', 'MNST', 'MRNA', 'MS', 'NKTR', 'NVR', 'PARA']
# dq truncates the list at 10; read the full set from the DQ file if it has all 14, else recompute
dq = json.load(open('research/pit_probe/yahoo_dq.json'))
full = [j[0] for j in dq['jumps_gt80pct']]

def load_series(path):
    out = {}
    for row in csv.DictReader(open(path)):
        c = row.get('adjclose') or row.get('close')
        d = row.get('') or row.get('date') or row.get('Date')
        try: v = float(c)
        except (TypeError, ValueError): continue
        if d and v > 0: out[d.strip()] = v
    return out

mem = {}
for row in csv.DictReader(open('data_pit/sp500_ticker_start_end.csv')):
    t = row['ticker'].strip()
    if t: mem[t] = (row['start_date'].strip(), row['end_date'].strip() or '9999-12-31')

surv = {f[:-4]: load_series('data_eq_wide/' + f) for f in sorted(os.listdir('data_eq_wide')) if f.endswith('.csv')}

def run(drop):
    pit = {t: load_series('data_pit/yahoo/%s.csv' % t) for t in mem
           if os.path.exists('data_pit/yahoo/%s.csv' % t) and t not in drop}
    cal = sorted({d for s in pit.values() for d in s if START <= d <= END})
    cal = [d for d in cal if any(d in surv[t] for t in list(surv)[:5])] or cal
    def series(prices, members_fn):
        rets, prev = [], {}
        for d in cal:
            held = [t for t in members_fn(d) if d in prices.get(t, {})]
            if not held: continue
            r, n = 0.0, 0
            for t in held:
                p = prices[t][d]
                if t in prev: r += p / prev[t] - 1.0; n += 1
                prev[t] = p
            if n: rets.append(r / n)
        return rets
    def sr(rs):
        n = len(rs); m = sum(rs) / n
        sd = math.sqrt(sum((x - m) ** 2 for x in rs) / (n - 1))
        return round(m / sd * math.sqrt(252), 4)
    p = sr(series(pit, lambda d: [t for t, (s, e) in mem.items() if s <= d <= e]))
    s = sr(series(surv, lambda d: list(surv)))
    return p, s

p0, s0 = run(set())
p1, s1 = run(set(full))
out = dict(kept=dict(pit=p0, surv=s0, gap=round(s0 - p0, 4)),
dropped=dict(names=full, pit=p1, surv=s1, gap=round(s1 - p1, 4)))
json.dump(out, open('research/pit_probe/gap_drop_jump_names.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
