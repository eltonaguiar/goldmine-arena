#!/usr/bin/env python3
"""Sidecar family map for results JSONs whose `family` field is null.

The record is never edited (a sealed JSON stays as recorded). Instead this writes
research/family_map.json: {h_id: {family, source}} where family comes from the JSON when present,
else from the matching livelab section heading (source marked). Downstream tools (pooled evidence,
registry, audit) can join it instead of silently dropping a trial.
"""
import glob, json, re

lab = open('research/livelab.md', encoding='utf-8', errors='replace').read()
head, head_trial = {}, {}
for m in re.finditer(r'(?:^#{2,3} Trial (\d+) \((H\d+)\)|\*\*Trial (\d+) / (H\d+))', lab, re.M):
    seg = lab[m.start():]
    nxt = seg.find('\n## ', 1)
    seg = seg if nxt < 0 else seg[:nxt]
    mf = re.search(r'family\s+`?([A-Z]+:[a-z0-9-]+)', seg) or re.search(r'([A-Z]+:[a-z0-9-]+)', seg)
    # several sections can share one H id: keep the first family named in document order
    head.setdefault(m.group(2) or m.group(4), mf.group(1) if mf else None)
    head_trial.setdefault(int(m.group(1) or m.group(3)), mf.group(1) if mf else None)

out, missing, files = {}, [], {}
trial_map = {}
for p in sorted(glob.glob('research/h*/*.json')):
    if any(x in p for x in ('.bak', '_before', '_old', '_copy')) or 'verify' in p or 'bookkeeping' in p:
        continue
    j = json.load(open(p))
    hid = j.get('h')
    tr0 = j.get('trial')
    if isinstance(tr0, int) and tr0 not in trial_map:
        fam0 = j.get('family') or head_trial.get(tr0)
        trial_map[tr0] = dict(family=fam0, source='results JSON' if j.get('family') else 'livelab heading', h=hid)
    if not isinstance(hid, str):
        # a second family can share a trial with no H id of its own (h191_crypto at trial 191):
        # keep it per FILE so it is never lost from the map
        if j.get('family'):
            files[p] = dict(family=j['family'], source='results JSON', trial=j.get('trial'), h=None)
        continue
    files[p] = dict(family=j.get('family') or head.get(hid), source='results JSON' if j.get('family') else 'livelab heading', trial=j.get('trial'), h=hid)
    if j.get('family'):
        out[hid] = dict(family=j['family'], source='results JSON', trial=j.get('trial'))
    elif head.get(hid):
        out[hid] = dict(family=head[hid], source='livelab heading', trial=j.get('trial'))
    else:
        missing.append((hid, j.get('trial'), p))
json.dump(dict(generated_utc=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
               families=out, trials={str(k): v for k, v in sorted(trial_map.items())}, files=files, unmapped=missing), open('research/family_map.json', 'w'), indent=1)
from collections import Counter
print('mapped %d H ids (%s) | unmapped %d %s' % (len(out), dict(Counter(v['source'] for v in out.values())), len(missing), missing))
