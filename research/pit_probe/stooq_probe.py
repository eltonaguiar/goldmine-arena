import json, urllib.request, sys, time
cands = json.load(open('research/pit_delisted_check.json'))['candidates']
sample = [c['ticker'] for c in cands[:12]]
rows = []
for t in sample:
    url = f'https://stooq.com/q/d/l/?s={t.lower()}.us&i=d'
    try:
        req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
        body = urllib.request.urlopen(req, timeout=20).read().decode('utf-8', 'replace')
        lines = [l for l in body.splitlines() if l.strip()]
        ok = len(lines) > 1 and lines[0].lower().startswith('date')
        rows.append({'ticker': t, 'n_lines': len(lines), 'ok': ok,
                     'first': lines[1][:60] if ok else body[:60].replace('\n',' '),
                     'last': lines[-1][:60] if ok else ''})
    except Exception as e:
        rows.append({'ticker': t, 'ok': False, 'err': str(e)[:80]})
    time.sleep(1.0)
print(json.dumps(rows, indent=1))
json.dump(rows, open('research/pit_probe/stooq_probe.json','w'), indent=1)
