#!/usr/bin/env python3
"""Resumable Yahoo daily fetch for every S&P 500 membership ticker whose membership overlaps 2018+.

Writes data_pit/yahoo/<TICKER>.csv (date,open,high,low,close,adjclose,volume) and
research/pit_probe/yahoo_fetch_status.json. Skips tickers already fetched (resume).
Uses explicit period1/period2: range=max silently downsamples to ~165 bars.
Read-only web; paper research only.
"""
import csv, json, os, sys, time, urllib.request, urllib.parse

START = int(time.mktime(time.strptime('1990-01-01', '%Y-%m-%d')))
END = int(time.time())
OUT = 'data_pit/yahoo'
STATUS = 'research/pit_probe/yahoo_fetch_status.json'

mem = {}
for row in csv.DictReader(open('data_pit/sp500_ticker_start_end.csv')):
    t = row['ticker'].strip()
    if t:
        mem[t] = (row['start_date'].strip(), row['end_date'].strip() or '9999-12-31')
todo = sorted(t for t, (s, e) in mem.items() if e >= '2018-01-01')

status = json.load(open(STATUS)) if os.path.exists(STATUS) else {}
done = 0
for t in todo:
    path = os.path.join(OUT, t + '.csv')
    if t in status and status[t].get('ok') and os.path.exists(path):
        continue
    url = ('https://query1.finance.yahoo.com/v8/finance/chart/%s?period1=%d&period2=%d&interval=1d'
           % (urllib.parse.quote(t), START, END))
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        d = json.loads(urllib.request.urlopen(req, timeout=25).read())
        r = d['chart']['result']
        if not r or not r[0].get('timestamp'):
            raise ValueError('no bars')
        r = r[0]
        ts = r['timestamp']
        q = r['indicators']['quote'][0]
        adj = r['indicators'].get('adjclose', [{}])[0].get('adjclose', q.get('close'))
        with open(path + '.tmp', 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['date', 'open', 'high', 'low', 'close', 'adjclose', 'volume'])
            for i, x in enumerate(ts):
                w.writerow([time.strftime('%Y-%m-%d', time.gmtime(x)), q['open'][i], q['high'][i],
                            q['low'][i], q['close'][i], adj[i], q['volume'][i]])
        os.replace(path + '.tmp', path)
        status[t] = dict(ok=True, bars=len(ts))
        done += 1
    except Exception as ex:
        status[t] = dict(ok=False, err=str(ex)[:120])
    if done % 20 == 0:
        json.dump(status, open(STATUS, 'w'), indent=1)
        print('%s ok=%d err=%d last=%s' % (time.strftime('%H:%M:%S'),
              sum(1 for v in status.values() if v.get('ok')),
              sum(1 for v in status.values() if not v.get('ok')), t), flush=True)
    time.sleep(0.4)
json.dump(status, open(STATUS, 'w'), indent=1)
print('DONE ok=%d err=%d of %d' % (sum(1 for v in status.values() if v.get('ok')),
      sum(1 for v in status.values() if not v.get('ok')), len(todo)), flush=True)
