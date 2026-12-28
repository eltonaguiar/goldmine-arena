#!/usr/bin/env python3
"""Point-in-time S&P 500 equal-weight benchmark vs the survivor-only wide roster.

Uses data_pit/sp500_ticker_start_end.csv (membership), data_pit/yahoo/<T>.csv (prices fetched
by pit_fetch_yahoo.py) and data_eq_wide/ (the survivor roster the lab benchmarks against).
For each trading date in the OOS window the PIT book holds every index member as of that date
with a price available, equal-weighted; the survivor book holds the wide roster equally.
Days where a member has no bar are dropped from that day's average (coverage reported).

Output: research/pit_probe/pit_benchmark.json, printed table. Paper research only.
"""
import csv, json, math, os

START, END = '2018-01-02', '2026-12-18'

def load_membership():
    # 2026-12-28 all-spans copy (Koda-Trader): keep EVERY membership span per ticker
    # (52 tickers join, leave and re-join), matching the H226 PIT re-read.
    mem = {}
    for row in csv.DictReader(open('data_pit/sp500_ticker_start_end.csv')):
        t = row['ticker'].strip()
        if t:
            mem.setdefault(t, []).append((row['start_date'].strip(), row['end_date'].strip() or '9999-12-31'))
    for t in mem:
        mem[t].sort()
    return mem

def load_series(path):
    out = {}
    for row in csv.DictReader(open(path)):
        c = row.get('adjclose') or row.get('close')
        try:
            v = float(c)
        except (TypeError, ValueError):
            continue
        if v > 0:
            out[row['date']] = v
    return out

def main():
    mem = load_membership()
    pit = {t: load_series('data_pit/yahoo/%s.csv' % t) for t in mem
           if os.path.exists('data_pit/yahoo/%s.csv' % t)}
    surv = {f[:-4]: load_series('data_eq_wide/' + f) for f in sorted(os.listdir('data_eq_wide'))
            if f.endswith('.csv')}

    def book_returns(prices, as_of):
        # prices: {ticker: {date: px}}; as_of(d) -> list of tickers to hold on d
        dates = sorted({d for t in as_of(calendar[0]) for d in prices.get(t, {})})
        rets, cover = [], []
        prev = {}
        for d in calendar:
            held = [t for t in as_of(d) if d in prices.get(t, {})]
            if not held:
                continue
            r, n = 0.0, 0
            for t in held:
                p = prices[t][d]
                if t in prev:
                    r += (p / prev[t] - 1.0)
                    n += 1
                prev[t] = p
            if n:
                rets.append(r / n)
                cover.append(len(held))
        return rets, cover

    calendar = sorted({d for s in pit.values() for d in s if START <= d <= END})
    calendar = [d for d in calendar if any(d in surv[t] for t in list(surv)[:5])] or calendar

    def pit_members(d):
        return [t for t, sp in mem.items() if any(s <= d <= e for s, e in sp) and t in pit]

    def surv_members(d):
        return [t for t in surv if d in surv[t]]

    def stats(rets, cover, name):
        n = len(rets)
        mean = sum(rets) / n
        sd = math.sqrt(sum((r - mean) ** 2 for r in rets) / (n - 1))
        level, peak, mdd = 1.0, 1.0, 0.0
        for r in rets:
            level *= 1 + r
            peak = max(peak, level)
            mdd = min(mdd, level / peak - 1)
        years = n / 252
        return dict(name=name, bars=n, sharpe=round(mean / sd * math.sqrt(252), 4),
                    cum_pct=round((level - 1) * 100, 2),
                    cagr_pct=round((level ** (1 / years) - 1) * 100, 2),
                    mdd_pct=round(mdd * 100, 2), vol_ann_pct=round(sd * math.sqrt(252) * 100, 2),
                    mean_held=round(sum(cover) / len(cover), 1))

    pr, pc = book_returns(pit, pit_members)
    sr, sc = book_returns(surv, surv_members)
    out = dict(window=[START, END], calendar_bars=len(calendar),
               pit=stats(pr, pc, 'pit-ew-sp500'), survivor=stats(sr, sc, 'survivor-ew-roster'))
    def by_year(rets):
        # calendar is one bar shorter than rets (first bar has no return)
        dates = calendar[1:]
        out = {}
        for d, r in zip(dates, rets):
            out.setdefault(d[:4], []).append(r)
        return {y: round(math.sqrt(252) * (sum(v) / len(v)) / math.sqrt(sum((x - sum(v) / len(v)) ** 2 for x in v) / (len(v) - 1)), 3) if len(v) > 2 else None for y, v in out.items()}
    out['by_year_sharpe'] = {'pit': by_year(pr), 'survivor': by_year(sr)}
    out['sharpe_gap_survivor_minus_pit'] = round(out['survivor']['sharpe'] - out['pit']['sharpe'], 4)
    out['cum_gap_pct'] = round(out['survivor']['cum_pct'] - out['pit']['cum_pct'], 2)
    json.dump(out, open('research/pit_probe/pit_benchmark_allspans.json', 'w'), indent=1)
    print(json.dumps(out, indent=1))

if __name__ == '__main__':
    main()
