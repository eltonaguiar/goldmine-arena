#!/usr/bin/env python3
"""Per-year MDD and Sharpe for the PIT S&P 500 series vs the survivor roster (same as pit_benchmark.py).

Shows how much better the survivor roster LOOKED on risk in each year, especially 2022.
Output: research/pit_probe/mdd_gap_by_year.json. Paper research only.
"""
import csv, json, math, os

START, END = '2018-01-02', '2026-12-18'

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
pit = {t: load_series('data_pit/yahoo/%s.csv' % t) for t in mem if os.path.exists('data_pit/yahoo/%s.csv' % t)}
surv = {f[:-4]: load_series('data_eq_wide/' + f) for f in sorted(os.listdir('data_eq_wide')) if f.endswith('.csv')}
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
        if n: rets.append((d, r / n))
    return rets

pit_r = series(pit, lambda d: [t for t, (s, e) in mem.items() if s <= d <= e])
sur_r = series(surv, lambda d: list(surv))

def by_year(rs):
    out = {}
    for d, r in rs:
        out.setdefault(d[:4], []).append(r)
    res = {}
    for y, v in out.items():
        n = len(v); m = sum(v) / n
        sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1)) if n > 2 else float('nan')
        lv, pk, mdd = 1.0, 1.0, 0.0
        for r in v:
            lv *= 1 + r; pk = max(pk, lv); mdd = min(mdd, lv / pk - 1)
        res[y] = dict(bars=n, sharpe=round(m / sd * math.sqrt(252), 3) if sd == sd and sd else None,
                      mdd_pct=round(mdd * 100, 2), ret_pct=round((lv - 1) * 100, 2))
    return res

p, s = by_year(pit_r), by_year(sur_r)
out = {}
print('%-5s | %-22s | %-22s | %s' % ('year', 'PIT SR / MDD / ret', 'SURV SR / MDD / ret', 'MDD gap (surv-pit)'))
for y in sorted(set(p) | set(s)):
    a, b = p.get(y, {}), s.get(y, {})
    gap = round(b.get('mdd_pct', 0) - a.get('mdd_pct', 0), 2) if a and b else None
    out[y] = dict(pit=a, surv=b, mdd_gap_pp=gap)
    print('%-5s | %7s / %7s / %7s | %7s / %7s / %7s | %+0.2f pp' % (y, a.get('sharpe'), a.get('mdd_pct'), a.get('ret_pct'), b.get('sharpe'), b.get('mdd_pct'), b.get('ret_pct'), gap or 0))
json.dump(out, open('research/pit_probe/mdd_gap_by_year.json', 'w'), indent=1)
print('wrote research/pit_probe/mdd_gap_by_year.json')
