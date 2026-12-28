# Point-in-time data coverage audit (non-trial; changes no record).
#
# The PIT S&P 500 series is built from data_pit/yahoo/<TICKER>.csv plus the membership
# table data_pit/sp500_ticker_start_end.csv. If a member has no saved file, or the file
# does not reach the date, that member is silently dropped from the index that day - and
# dropped names are disproportionately delisted ones, exactly what survivorship bias is
# about. This measures, on a monthly sample of the OOS window, the share of member-days
# covered by a saved file, split into current vs delisted members.
import collections, csv, datetime as dt, glob, json, os

ROOT = '/home/cua/workspace/goldmine'
DIR = os.path.join(ROOT, 'data_pit')
D = dt.date.fromisoformat
START, END = '2018-01-01', '2026-12-18'


rng = {}
for f in glob.glob(os.path.join(DIR, 'yahoo', '*.csv')):
    ds = [r['date'][:10] for r in csv.DictReader(open(f)) if r.get('date')]
    if ds:
        rng[os.path.basename(f)[:-4]] = (min(ds), max(ds))

mem = collections.defaultdict(list)
for r in csv.DictReader(open(os.path.join(DIR, 'sp500_ticker_start_end.csv'))):
    mem[r['ticker']].append((r['start_date'], r['end_date'] or '9999-12-31'))

probe = {r['t']: r for r in csv.DictReader(open(os.path.join(DIR, 'yahoo_probe_raw.csv')))}

dates, d = [], D(START)
while d <= D(END):
    dates.append(d.isoformat())
    d = D((d + dt.timedelta(days=32)).replace(day=1).isoformat())

tot = cov = del_tot = del_cov = 0
for day in dates:
    for t, spans in mem.items():
        if not any(s <= day <= e for s, e in spans):
            continue
        tot += 1
        cur = any(e == '9999-12-31' for s, e in spans if s <= day <= e)
        del_tot += not cur
        r = rng.get(t)
        if r and r[0] <= day <= r[1]:
            cov += 1
            del_cov += not cur

out = dict(note='non-trial coverage audit of the point-in-time inputs',
           window=[START, END], sample_dates=len(dates),
           saved_yahoo_files=len(rng),
           probe_served=sum(1 for r in probe.values() if r['err'] == '' and int(r['n'] or 0) > 0),
           probe_total=len(probe),
           member_days=tot, covered=cov, covered_frac=round(cov / tot, 4),
           delisted_member_days=del_tot, delisted_covered=del_cov, delisted_covered_frac=round(del_cov / del_tot, 4),
           current_member_days=tot - del_tot, current_covered=cov - del_cov,
           current_covered_frac=round((cov - del_cov) / (tot - del_tot), 4))
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(DIR, 'pit_coverage_audit.json'), 'w'), indent=1)
