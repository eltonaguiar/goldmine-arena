#!/usr/bin/env python3
"""Audit the trial <-> H id numbering across the whole lab record.

Why: trial number and H number are different sequences (trial 329 = H330 since
H217 was renumbered), and folders are named by H id (research/h<H>). Three tools
booked to the wrong folder today by mixing them. This audit checks:
  - every results JSON sits in the folder its H id names (h field vs folder);
  - no trial number is claimed by two H ids, and no H id by two trials;
  - trials 111..counter each have exactly one current results file;
  - the livelab counter equals the highest trial on record;
  - files that look like historical copies (name has .bak / _before / _old) are
    listed separately and never counted.
Read-only; no trial is run.
"""
import glob, json, os, re, sys

RES = '/home/cua/workspace/goldmine/research'
COPY = re.compile(r'\.bak|_before|_old|_copy')

files = []
for p in sorted(glob.glob(RES + '/h*/*.json')):
    base = os.path.basename(p)
    if base.startswith('verify_') or base == 'h320_seed_summary.json' or '/seed_diag/' in p:
        continue
    try:
        j = json.load(open(p, encoding='utf-8'))
    except Exception:
        continue
    if not isinstance(j.get('trial'), int):
        continue
    hid = j.get('h') or j.get('hypothesis')
    files.append(dict(path=os.path.relpath(p, RES), trial=j['trial'], hid=hid, copy=bool(COPY.search(base))))

copies = [f for f in files if f['copy']]
cur = [f for f in files if not f['copy']]
print('%d current results files, %d historical copies ignored' % (len(cur), len(copies)))
for c in copies:
    print('  copy ignored: %s (trial %d)' % (c['path'], c['trial']))

problems = []
# 1. folder name vs H id
for f in cur:
    folder = f['path'].split('/')[0]
    if f['hid'] and re.fullmatch(r'h\d+', folder) and folder != 'h' + re.sub(r'\D', '', f['hid']):
        problems.append('trial %d: H id %s stored in %s' % (f['trial'], f['hid'], f['path']))
# 2. duplicates
# documented shared counter: trial 191 is CROSS:sector-cash-rotation-xlp (h191) AND
# CRYPTO:xs-lowvol (h191_crypto), recorded in livelab.md's 2026-12-25 counter note.
KNOWN_SHARED = {191: {'h191/h191_results.json', 'h191_crypto/h191_results.json'}}
def dup(keyfn, label):
    seen = {}
    for f in cur:
        k = keyfn(f)
        if k is None:
            continue
        seen.setdefault(k, []).append(f)
    for k, fs in sorted(seen.items()):
        if len(fs) > 1:
            paths = {x['path'] for x in fs}
            if label == 'trial' and KNOWN_SHARED.get(k) == paths:
                print('  known shared counter: trial %d = %s (documented in livelab.md)' % (k, ' + '.join(sorted(paths))))
                continue
            problems.append('%s %s claimed %d times: %s' % (label, k, len(fs), ', '.join(x['path'] for x in fs)))
dup(lambda f: f['trial'], 'trial')
dup(lambda f: f['hid'], 'H id')
# 3. contiguity 111..counter
lab = open(RES + '/livelab.md', encoding='utf-8', errors='replace').read()
counter = int(re.search(r'Trial counter: \*\*(\d+)\*\*', lab).group(1))
have = {f['trial'] for f in cur}
missing = [n for n in range(111, counter + 1) if n not in have]
if missing:
    problems.append('trials 111..%d with no current results file: %s' % (counter, missing[:30]))
# 4. counter vs max trial
maxt = max(have) if have else 0
if counter != maxt:
    problems.append('livelab counter %d != highest trial on record %d' % (counter, maxt))

print()
if problems:
    print('PROBLEMS (%d):' % len(problems))
    for p in problems:
        print('  - ' + p)
    sys.exit(1)
print('PASS: %d trials, counter %d, every H id in its own folder, no duplicate trial or H id' % (len(have), counter))
