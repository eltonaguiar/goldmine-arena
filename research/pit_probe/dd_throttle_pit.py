#!/usr/bin/env python3
"""Non-trial re-read: H296's 90%/252d drawdown throttle on the PIT universe vs the survivor roster.
Spec sealed first: research/pit_probe/PRE_SPEC_dd_throttle_pit.md sha256 9e61cbf6d18633a656dac1efd32b66578878beb4240682ddbbaf2e0136356e84.
Paper research only."""
import csv, json, math, os

START, END, COST = '2018-01-02', '2026-12-18', 0.0005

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
pit_px = {t: load_series('data_pit/yahoo/%s.csv' % t) for t in mem if os.path.exists('data_pit/yahoo/%s.csv' % t)}
surv_px = {f[:-4]: load_series('data_eq_wide/' + f) for f in sorted(os.listdir('data_eq_wide')) if f.endswith('.csv')}
cal = sorted({d for s in pit_px.values() for d in s if START <= d <= END})

def ew_series(prices, members_fn):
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

pit_r = ew_series(pit_px, lambda d: [t for t, (s, e) in mem.items() if s <= d <= e])
sur_r = ew_series(surv_px, lambda d: list(surv_px))
dates = cal[1:][:len(pit_r)] if len(pit_r) < len(cal) else cal[1:len(pit_r) + 1]

def throttle(rets):
    level, book, states, month_ends = 1.0, [], [], {}
    for i, r in enumerate(rets):
        level *= 1 + r
        month_ends[dates[i][:7]] = i   # last bar index of each month
    me = set(month_ends.values())
    state, prev_state = 1, 1
    level_hist = []
    lv = 1.0
    highs = {}
    for i, r in enumerate(rets):
        lv *= 1 + r
        level_hist.append(lv)
    decisions = {}
    for i in me:
        window = level_hist[max(0, i - 251):i + 1]
        decisions[i] = 1 if level_hist[i] > 0.90 * max(window) else 0
    state = 1
    book = []
    for i, r in enumerate(rets):
        book.append(r * state)
        if i in decisions and decisions[i] != state:
            # decision made at the close of bar i -> new state from bar i+1, cost at the switch
            state = decisions[i]
            book[-1] -= COST
    months = sorted(decisions.items())
    inv = [1 for _, s in months if s == 1]
    return book, decisions

def stats(rets, entry_cost=False):
    rs = list(rets)
    if entry_cost: rs = [rs[0] - COST] + rs[1:]
    n = len(rs); m = sum(rs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in rs) / (n - 1))
    lv, pk, mdd = 1.0, 1.0, 0.0
    for r in rs:
        lv *= 1 + r; pk = max(pk, lv); mdd = min(mdd, lv / pk - 1)
    return dict(bars=n, sharpe=round(m / sd * math.sqrt(252), 4), cum_pct=round((lv - 1) * 100, 2),
                mdd_pct=round(mdd * 100, 2), vol_ann_pct=round(sd * math.sqrt(252) * 100, 2))

out = {}
for name, rets in (('pit', pit_r), ('surv', sur_r)):
    book, dec = throttle(rets)
    bh = stats(rets, entry_cost=True)
    th = stats(book)
    monthly = {}
    mrets = {}
    idx = {i: d[:7] for i, d in enumerate(dates)}
    for i, r in enumerate(rets): mrets.setdefault(idx[i], []).append(r)
    for i, s in dec.items():
        monthly[idx[i]] = s
    inv_m = [sum(mrets[m]) for m, s in monthly.items() if s == 1 and m in mrets]
    cash_m = [sum(mrets[m]) for m, s in monthly.items() if s == 0 and m in mrets]
    out[name] = dict(buy_hold=bh, throttled=th, sharpe_diff=round(th['sharpe'] - bh['sharpe'], 4),
                     months=len(monthly), invested_months=len(inv_m), cash_months=len(cash_m),
                     mean_month_invested_pct=round(100 * sum(inv_m) / len(inv_m), 3) if inv_m else None,
                     mean_month_cash_pct=round(100 * sum(cash_m) / len(cash_m), 3) if cash_m else None)
out['spec_sha256'] = '9e61cbf6d18633a656dac1efd32b66578878beb4240682ddbbaf2e0136356e84'
out['robust'] = (out['pit']['sharpe_diff'] > 0) == (out['surv']['sharpe_diff'] > 0)
out['verdict'] = 'PIT-ROBUST' if out['robust'] else 'PIT-DEPENDENT'
json.dump(out, open('research/pit_probe/dd_throttle_pit.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
