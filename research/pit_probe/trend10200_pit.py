#!/usr/bin/env python3
"""Non-trial re-read: arena Trend 10/200 on the PIT universe vs the survivor roster.
Spec sealed first: research/pit_probe/PRE_SPEC_trend10200_pit.md sha256 0c3592644517a3a1f2ddb7ca188d700d405cbd565e033c7f3ac6976ee2bc782e.
Paper research only."""
import csv, json, math, os

START, END, COST, FAST, SLOW = '2018-01-02', '2026-12-18', 0.0005, 10, 200

def load_series(path):
    out = {}
    for row in csv.DictReader(open(path)):
        c = row.get('adjclose') or row.get('close')
        d = row.get('') or row.get('date') or row.get('Date')
        try: v = float(c)
        except (TypeError, ValueError): continue
        if d and v > 0: out[d.strip()] = v
    return out

def positions(series):
    """Arena sig_trend: MA10 > MA200 on close, applied to the NEXT bar."""
    ds = sorted(series)
    pos = {}
    for i in range(SLOW - 1, len(ds)):
        f = sum(series[ds[j]] for j in range(i - FAST + 1, i + 1)) / FAST
        s = sum(series[ds[j]] for j in range(i - SLOW + 1, i + 1)) / SLOW
        if i + 1 < len(ds):
            pos[ds[i + 1]] = 1 if f > s else 0
    return pos

mem = {}
for row in csv.DictReader(open('data_pit/sp500_ticker_start_end.csv')):
    t = row['ticker'].strip()
    if t: mem[t] = (row['start_date'].strip(), row['end_date'].strip() or '9999-12-31')
pit_px = {t: load_series('data_pit/yahoo/%s.csv' % t) for t in mem if os.path.exists('data_pit/yahoo/%s.csv' % t)}
surv_px = {f[:-4]: load_series('data_eq_wide/' + f) for f in sorted(os.listdir('data_eq_wide')) if f.endswith('.csv')}
cal = sorted({d for s in pit_px.values() for d in s if START <= d <= END})

pit_pos = {t: positions(s) for t, s in pit_px.items()}
surv_pos = {t: positions(s) for t, s in surv_px.items()}

def prev_maps(prices):
    out = {}
    for t, ser in prices.items():
        ds = sorted(ser); pm = {}
        for a, b in zip(ds, ds[1:]):
            pm[b] = a
        out[t] = pm
    return out

def book(prices, poss, members_fn):
    pms = prev_maps(prices)
    rets, w_prev, costs, fracs = [], {}, 0.0, []
    for i, d in enumerate(cal):
        members = members_fn(d)
        held = [t for t in members if poss.get(t, {}).get(d) == 1 and d in prices[t] and d in pms[t]]
        w = {t: 1.0 / len(held) for t in held} if held else {}
        turn = sum(abs(w.get(t, 0) - w_prev.get(t, 0)) for t in set(w) | set(w_prev))
        costs += COST * turn
        if i:
            r = sum(w[t] * (prices[t][d] / prices[t][pms[t][d]] - 1) for t in held)
            rets.append(r - COST * turn)
        fracs.append(len(held) / len(members) if members else 0)
        w_prev = w
    return rets, costs, fracs

def bh(prices, members_fn):
    rets, prev = [], {}
    for d in cal:
        held = [t for t in members_fn(d) if d in prices.get(t, {})]
        r, n = 0.0, 0
        for t in held:
            p = prices[t][d]
            if t in prev: r += p / prev[t] - 1; n += 1
            prev[t] = p
        if n: rets.append(r / n)
    return rets

def stats(rs, entry_cost=False):
    rs = list(rs)
    if entry_cost and rs: rs[0] -= COST
    n = len(rs); m = sum(rs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in rs) / (n - 1))
    lv, pk, mdd = 1.0, 1.0, 0.0
    for r in rs:
        lv *= 1 + r; pk = max(pk, lv); mdd = min(mdd, lv / pk - 1)
    return dict(bars=n, sharpe=round(m / sd * math.sqrt(252), 4), cum_pct=round((lv - 1) * 100, 2),
                mdd_pct=round(mdd * 100, 2), vol_ann_pct=round(sd * math.sqrt(252) * 100, 2))

out = {}
for name, prices, poss, members_fn in (
    ('pit', pit_px, pit_pos, lambda d: [t for t, (s, e) in mem.items() if s <= d <= e]),
    ('surv', surv_px, surv_pos, lambda d: list(surv_px))):
    rs, costs, fracs = book(prices, poss, members_fn)
    out[name] = dict(trend=stats(rs), buy_hold=stats(bh(prices, members_fn), entry_cost=True),
                     total_cost_pct=round(costs * 100, 2), mean_frac_held=round(sum(fracs) / len(fracs), 3))
    out[name]['sharpe_diff'] = round(out[name]['trend']['sharpe'] - out[name]['buy_hold']['sharpe'], 4)
out['spec_sha256'] = '0c3592644517a3a1f2ddb7ca188d700d405cbd565e033c7f3ac6976ee2bc782e'
out['robust'] = (out['pit']['sharpe_diff'] > 0) == (out['surv']['sharpe_diff'] > 0)
out['verdict'] = 'PIT-ROBUST' if out['robust'] else 'PIT-DEPENDENT'
json.dump(out, open('research/pit_probe/trend10200_pit.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
