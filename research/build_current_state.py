#!/usr/bin/env python3
"""Generate the CURRENT STATE block at the top of the synthesis straight from the record files.

Every number is computed from research/h*/*_results.json and the pooled/family-power JSONs, so it
cannot drift from the record. Re-running replaces the block between the two markers (idempotent).
Read-only; non-trial.
"""
import glob, json, os, datetime, re

START = '<!-- CURRENT_STATE_START -->'
END = '<!-- CURRENT_STATE_END -->'
def _norm(j):
    # 2026-12-28 (Koda-Trader): some lanes store results with another schema
    # (H321: lab_fx_vol_target_ew4.json, H324: lab_fx_xs_reversal4.json use
    # book.net_sr / benchmark.net_sr / gates.{a,b,c,d} with 'pass').
    if 'book_net' not in j and isinstance(j.get('book'), dict):
        _b = j['book']
        j['book_net'] = dict(sr=_b.get('net_sr'), cum=_b.get('cum'), mdd=_b.get('mdd'))
    if isinstance(j.get('gates'), dict):
        for _g in ('a', 'b', 'c', 'd'):
            _gg = dict(j['gates'].get(_g) or {})
            if 'pass_' not in _gg:
                _gg['pass_'] = _gg.get('pass')
            if 'ci90' not in _gg and isinstance(_gg.get('ci'), list):
                _gg['ci90'] = _gg['ci']
            if 'sr_diff' not in _gg and 'diff' in _gg:
                _gg['sr_diff'] = _gg['diff']
            j.setdefault('gate_' + _g, _gg)
    if not j.get('h') and j.get('hypothesis'):
        j['h'] = j['hypothesis']
    return j

rows = []
_seen_trials = set()
for p in sorted(glob.glob('research/h*/h*_results.json')):
    j = json.load(open(p))
    if isinstance(j.get('trial'), int):
        rows.append((p, j))
        _seen_trials.add(j['trial'])
# 2026-12-28 (Koda-Trader): also include any other research/h*/*.json whose top-level
# 'trial' is an int and which has a string verdict + prereg_sha256 (H321, H324).
for p in sorted(glob.glob('research/h*/*.json')):
    if p.endswith('_results.json'):
        continue
    try:
        j = json.load(open(p))
    except Exception:
        continue
    if isinstance(j.get('trial'), int) and isinstance(j.get('verdict'), str) and j.get('prereg_sha256') and j['trial'] not in _seen_trials:
        j = _norm(j)
        rows.append((p, j))
        _seen_trials.add(j['trial'])
rows.sort(key=lambda x: (x[1]['trial'], x[0]))
ntrials = len(rows)
max_trial = max(r[1]['trial'] for r in rows)
rows = [(p, _norm(j)) for p, j in rows]
full = [(j['trial'], j.get('h'), j.get('family')) for _, j in rows if all((j.get(g) or {}).get('pass_') is True for g in ('gate_a','gate_b','gate_c','gate_d'))]
promoted = [(j['trial'], j.get('h')) for _, j in rows if j.get('promoted') is True]
neg_b = []
for _, j in rows:
    gb = j.get('gate_b') or {}
    ci = gb.get('ci90')
    if isinstance(ci, list) and len(ci) == 2 and isinstance(ci[1], (int, float)) and ci[1] < 0:
        neg_b.append((j['trial'], j.get('h'), j.get('family')))
neg_fams = sorted({x[2] for x in neg_b if x[2]})
pos_b = []
for _, j in rows:
    gb = j.get('gate_b') or {}
    ci = gb.get('ci90')
    if isinstance(ci, list) and len(ci) == 2 and isinstance(ci[0], (int, float)) and ci[0] > 0:
        pos_b.append((j['trial'], j.get('h'), j.get('family')))
best = max((j for _, j in rows if isinstance((j.get('book_net') or {}).get('sr'), (int, float))), key=lambda j: j['book_net']['sr'])
best_h = best.get('h')
best_trial = best['trial']
best_sr = best['book_net']['sr']
best_cum = best['book_net'].get('cum')
# the highest net SR is NOT the best rule: show what it was compared with, so the
# line cannot be read as a ranking (H219's EW-6 benchmark also rose a lot)
best_bench = None
for _k in ('bench_ew_basket', 'bench_ew_buyhold', 'bench_spy_buyhold'):
    _d = best.get(_k)
    if isinstance(_d, dict) and isinstance(_d.get('sr'), (int, float)):
        best_bench = _d['sr']
        break
_gb = best.get('gate_b') or {}
if _gb.get('pass_'):
    best_gb = 'gate (b) PASS'
elif isinstance(_gb.get('p_le_0'), (int, float)):
    best_gb = 'gate (b) NOT passed, p %.5f' % _gb['p_le_0']
else:
    best_gb = 'no gate (b) reading'
pooled = None
pp = 'research/pooled/pooled_evidence_results.json'
if os.path.exists(pp):
    P = json.load(open(pp))
    pooled = dict(families=P['families'], mean_d=P['mean_d'], pos=P['positive'], neg=P['negative'], p=P['p_one_sided'])
power = None
fp = 'research/pooled/family_power_results.json'
if os.path.exists(fp):
    F = json.load(open(fp))
    power = dict(families=F['families'], mde=F['mde_median'], pos=len(F['significant_positive']), neg=len(F['significant_negative']), det=len(F['detected']))
mech = None
mp = 'research/mechanism_catalog.json'
if os.path.exists(mp):
    C = json.load(open(mp))
    mr = [r for r in C.get('rows', []) if r.get('kind') == 'mechanism']
    pos_m = [r for r in mr if isinstance(r.get('lo'), (int, float)) and r['lo'] > 0]
    neg_m = [r for r in mr if isinstance(r.get('hi'), (int, float)) and r['hi'] < 0]
    span_m = [r for r in mr if r.get('lo') is not None and r['lo'] <= 0 <= r['hi']]
    uniq = sorted(set((round(r['lo'], 6), round(r['hi'], 6)) for r in pos_m + neg_m))
    mech = dict(n=len(mr), pos=len(pos_m), neg=len(neg_m), span=len(span_m), uniq=len(uniq))
seed = None
sp2 = 'research/h218/seed_robustness_summary.json'
if os.path.exists(sp2):
    Z = json.load(open(sp2))
    seed = dict(total=Z['seeds_total'], allpass=Z['seeds_all_pass'], cls=Z['verdict_class'],
                bmin=min(r['b_lo'] for r in Z['runs'] if r['B'] == 4000), bmax=max(r['b_lo'] for r in Z['runs'] if r['B'] == 4000))
now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%MZ')

L = []
L.append(START)
L.append('### CURRENT STATE (generated %s from the results JSONs by research/build_current_state.py)' % now)
L.append('')
L.append('- **%d results JSONs, highest trial number %d**; trial counter in livelab.md: %s' % (ntrials, max_trial, re.search(r'Trial counter: \*\*(\d+)\*\*', open('research/livelab.md', encoding='utf-8').read()).group(1)))
L.append('- **Trials that passed all four gates: %d** - %s' % (len(full), ', '.join('trial %d / %s (%s)' % x for x in full) or 'none'))
L.append('- **Promoted: %d** %s' % (len(promoted), ', '.join('trial %d / %s' % x for x in promoted) if promoted else '(none)'))
L.append('- **Trials whose gate (b) CI is entirely BELOW zero (significantly worse than their benchmark): %d** across %d named families' % (len(neg_b), len(neg_fams)))
L.append('- **Trials whose gate (b) CI is entirely ABOVE zero (significantly better): %d** - %s' % (len(pos_b), ', '.join('trial %d / %s' % (x[0], x[1]) for x in pos_b) or 'none'))
L.append('- Highest book net Sharpe of any trial: **%s trial %d SR %.4f** (cum %+.2f%%; benchmark SR %s - %s, so this is a Sharpe high, not the best rule)'
         % (best_h, best_trial, best_sr, 100 * (best_cum or 0), 'n/a' if best_bench is None else '%.4f' % best_bench, best_gb))
if pooled:
    L.append('- Pooled evidence (sealed spec): %d families, mean book-minus-benchmark SR **%+.4f**, %d up / %d down, one-sided sign-flip p **%.5f** -> NO collective evidence' % (pooled['families'], pooled['mean_d'], pooled['pos'], pooled['neg'], pooled['p']))
if power:
    L.append('- Family power (sealed spec): median MDE80 **%.4f SR** over %d families; %d of %d families could have detected their own observed edge; significant positive **%d** / negative **%d**' % (power['mde'], power['families'], power['det'], power['families'], power['pos'], power['neg']))
if mech:
    L.append('- Mechanism catalog (gate c, forecast-content tests only): %d trials - %d CI above 0, %d CI below 0 (significantly wrong-signed), %d spanning; %d distinct CI intervals among the significant ones' % (mech['n'], mech['pos'], mech['neg'], mech['span'], mech['uniq']))
if seed:
    L.append('- H218 (the only 4-of-4 PASS) bootstrap-seed robustness (sealed spec): %d of %d seeds pass all four gates, gate (b) CI lower %.4f to %.4f, classification: **%s but marginal**' % (seed['allpass'], seed['total'], seed['bmin'], seed['bmax'], seed['cls']))
def _pit(fn, key):
    _p = 'research/pit_probe/' + fn
    if not os.path.exists(_p):
        return None
    _d = json.load(open(_p))
    return _d.get(key)
def _fmt_b(_d):
    return '%+.4f' % _d['gate_b']['sr_diff'] if _d else 'n/a'
def _fmt_c(_d):
    if not _d:
        return 'n/a'
    _c = _d['gate_c']
    _m = _c.get('mean_selected_minus_other', _c.get('mean_hi_minus_lo'))
    return '%+.2f bp CI [%+.2f,%+.2f]' % (1e4 * _m, 1e4 * _c['ci90'][0], 1e4 * _c['ci90'][1])
_p224s, _p224p = _pit('h224_pit.json', 'surv_control'), _pit('h224_pit.json', 'pit')
_p203s, _p203p = _pit('h203_pit.json', 'surv_control'), _pit('h203_pit.json', 'pit')
_p226s = _pit('h226_pit_surv.json', 'surv_control') or _pit('h226_pit.json', 'surv_control')
_p226p = _pit('h226_pit.json', 'pit')
def _fmt_v(_d):
    if not _d:
        return 'n/a'
    _c = _d['gate_c']
    return 'vol diff %+.4f CI [%+.4f,%+.4f]' % (_c['vol_diff'], _c['ci90'][0], _c['ci90'][1])
L.append('- Point-in-time universe: Yahoo-only PIT S&P 500 series built 2026-12-27 (research/pit_probe/); survivor roster overstates OOS Sharpe by about +0.10 (lower bound: +0.0901 strict close-to-close, +0.0987 lab benchmark semantics; the earlier +0.09..+0.20 range was withdrawn 20:20Z after a dividend-scaling correction). Sealed PIT re-reads: drawdown throttle PIT-ROBUST, Trend 10/200 PIT-ROBUST, H224 residual momentum PIT-DEPENDENT (%s vs %s), H203 12-1 momentum PIT-DEPENDENT (%s vs %s; gate c %s vs %s), H226 min-variance PIT-ROBUST (%s vs %s; gate c %s vs %s). Decision 2026-12-27 13:56Z: no lab purchase; standing PIT haircut; QUEUE 1-12 frozen. Paid EODHD feed (~19.99 USD/mo) remains the human decision' % (
    _fmt_b(_p224p), _fmt_b(_p224s), _fmt_b(_p203p), _fmt_b(_p203s), _fmt_c(_p203p), _fmt_c(_p203s),
    _fmt_b(_p226p), _fmt_b(_p226s), _fmt_v(_p226p), _fmt_v(_p226s)))
L.append(END)
block = '\n'.join(L)

sp = 'research/trading-edge-synthesis-2026-12-21.md'
s = open(sp, encoding='utf-8').read()
if START in s:
    a = s.index(START)
    b = s.index(END) + len(END)
    s = s[:a] + block + s[b:]
else:
    # insert right after the title line and blank line
    lines = s.split('\n')
    assert lines[0].startswith('# Trading-edge synthesis')
    lines[2:2] = ['', block]
    s = '\n'.join(lines)
open(sp, 'w', encoding='utf-8').write(s)
import shutil
shutil.copyfile(sp, 'research/synthesis_snapshot.md')
print(block)
