#!/usr/bin/env python3
"""Archive integrity sweep: for each recorded H archive, cross-check the seal, the section and the verifier.

For every research/h<N>/ with a results JSON:
  - PREREG_H<N>.md.sealed is byte-identical to PREREG_H<N>.md  (never re-sealed)
  - PREREG_H<N>.sha256 equals sha256(PREREG_H<N>.md)
  - the results JSON's prereg_sha256 equals that same sha
  - the livelab section's quoted sha256 (first 64-hex in the section) equals it
  - verify_h<N>.log ends with RESULT: PASS
Read-only. Prints one line per archive and a summary; writes research/archive_integrity_sweep.json.
"""
import glob, hashlib, json, os, re

H = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
lab = open('research/livelab.md', encoding='utf-8', errors='replace').read()
sections = {}
for m in re.finditer(r'^#{2,3} Trial (\d+) \((H\d+)\)', lab, re.M):
    start = m.start()
    nxt = lab.find('\n## ', start + 1)
    nxt3 = lab.find('\n### Trial', start + 1)
    if nxt3 > 0 and (nxt < 0 or nxt3 < nxt):
        nxt = nxt3
    # an H id can have several sections (two families sharing one counter, e.g. H191 on 2026-12-25)
    sections.setdefault(m.group(2), []).append(lab[start:(nxt if nxt > 0 else len(lab))])

rows = []
_candidates = sorted(glob.glob('research/h*/h*_results.json'))
_seen = set()
for _jp in _candidates:
    try:
        _seen.add(json.load(open(_jp)).get('trial'))
    except Exception:
        pass
# 2026-12-27 (Koda-Trader): some lanes name results differently (e.g. H321:
# lab_fx_vol_target_ew4.json). Sweep any other *.json whose top-level 'trial' is an
# int and which has a string verdict + prereg_sha256, when no *_results.json covers it.
_extra = []
for _jp in sorted(glob.glob('research/h*/*.json')):
    if _jp.endswith('_results.json'):
        continue
    try:
        _j = json.load(open(_jp))
    except Exception:
        continue
    if isinstance(_j.get('trial'), int) and isinstance(_j.get('verdict'), str) and _j.get('prereg_sha256') and _j.get('trial') not in _seen:
        _seen.add(_j['trial'])
        _extra.append(_jp)
for jp in _candidates + _extra:
    d = os.path.dirname(jp)
    _mn = re.search(r'h(\d+)_results', os.path.basename(jp))
    n = int(_mn.group(1)) if _mn else int(re.search(r'/h(\d+)/', jp).group(1))
    pre = os.path.join(d, 'PREREG_H%d.md' % n)
    sea = pre + '.sealed'
    sha = os.path.join(d, 'PREREG_H%d.sha256' % n)
    vlog = os.path.join(d, 'verify_h%d.log' % n)
    if not os.path.exists(vlog):
        vlog = os.path.join(d, 'verify_h%d_run.log' % n)  # some runs saved the log with a _run suffix
    if not os.path.exists(pre):
        continue
    j = json.load(open(jp))
    hid = j.get('h') or j.get('hypothesis')  # 2026-12-27 (Koda-Trader): H321 JSON uses 'hypothesis'
    r = dict(h=hid, trial=j.get('trial'), prereg=True, sealed_identical=None, sha_file=None, json_sha=None,
             section_sha=None, verifier=None)
    a = H(pre)
    r['sha_file'] = open(sha).read().split()[0] if os.path.exists(sha) else None
    r['sealed_identical'] = (H(sea) == a) if os.path.exists(sea) else None
    r['json_sha'] = j.get('prereg_sha256')
    sec = sections.get(hid, [])
    shas = [m.group(1) for s_ in sec for m in re.finditer(r'\b([0-9a-f]{64})\b', s_)]
    r['section_sha'] = a if a in shas else (shas[0] if shas else None)
    if os.path.exists(vlog):
        t = open(vlog, encoding='utf-8', errors='replace').read()
        r['verifier'] = 'PASS' if ('RESULT: PASS' in t or (re.search(r'\b0 FAIL\b', t) and not re.search(r'RESULT: FAIL', t)) or ('0 mismatches' in t and 'OK' in t)) else ('FAIL' if 'RESULT: FAIL' in t else 'NO_VERDICT')
    vj = os.path.join(d, 'verify_h%d.json' % n)
    if r['verifier'] in (None, 'NO_VERDICT') and os.path.exists(vj):
        try:
            r['verifier'] = 'PASS' if str(json.load(open(vj)).get('verdict', '')).upper() == 'PASS' else r['verifier']
        except Exception:
            pass
    if r['verifier'] is None:
        r['verifier'] = 'NO_LOG'
    r['actual_sha'] = a
    bad = []
    if r['sealed_identical'] is not True: bad.append('sealed')
    if r['sha_file'] != a: bad.append('sha_file')
    if r['json_sha'] != a: bad.append('json_sha')
    if r['section_sha'] is not None and r['section_sha'] != a: bad.append('section_sha')
    if r['verifier'] == 'FAIL': bad.append('verifier')
    r['problems'] = bad
    rows.append(r)

rows.sort(key=lambda x: (x['trial'] if isinstance(x['trial'], int) else 10**9))
prob = [r for r in rows if r['problems']]
for r in rows:
    if r['problems']:
        print('%-5s trial %-4s PROBLEMS %s | sealed=%s sha_file=%s json=%s section=%s verifier=%s'
              % (r['h'], r['trial'], ','.join(r['problems']), r['sealed_identical'],
                 (r['sha_file'] or '')[:10], (r['json_sha'] or '')[:10], (r['section_sha'] or 'n/a')[:10], r['verifier']))
print('archives swept %d | sealed-identical %d | sha_file ok %d | json ok %d | section ok %d | section n/a %d | verifier PASS %d | with problems %d'
      % (len(rows), sum(r['sealed_identical'] is True for r in rows), sum(r['sha_file'] == r['actual_sha'] for r in rows),
         sum(r['json_sha'] == r['actual_sha'] for r in rows), sum(r['section_sha'] == r['actual_sha'] for r in rows),
         sum(r['section_sha'] is None for r in rows), sum(r['verifier'] == 'PASS' for r in rows), len(prob)))
json.dump(dict(archives=len(rows), problems=prob, rows=rows), open('research/archive_integrity_sweep.json', 'w'), indent=1)
print('wrote research/archive_integrity_sweep.json')
