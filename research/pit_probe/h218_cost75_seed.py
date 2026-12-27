#!/usr/bin/env python3
"""Bootstrap-seed robustness of H218 - implements research/h218/PRE_SPEC_seed_robustness.md
(sealed sha256 bdda25ffb8edf2a408cfe05baff14cc4156308e95216c3fde556149babb64c59).

Runs the EXACT H218 rule by executing a copy of h218.py with SEED, B, BPL substituted and its
output redirected, so research/h218/h218_results.json and the sealed prereg are never touched.
Diagnostic only: no trial number, no verdict change.
"""
import json, os, re, subprocess, sys

src = open('research/h218/h218.py').read().replace('FEE = 0.0005', 'FEE = 0.00075', 1)
os.makedirs('research/pit_probe/h218_cost75_seed_out', exist_ok=True)

runs = [(s, 4000, 500) for s in [20261226] + list(range(1, 11))] + [(20261226, 20000, 2000)]
res = []
for seed, B, BPL in runs:
    t = src
    t, n1 = re.subn(r'^B = \d+$', 'B = %d' % B, t, count=1, flags=re.M)
    t, n2 = re.subn(r'^BPL = \d+$', 'BPL = %d' % BPL, t, count=1, flags=re.M)
    t, n3 = re.subn(r'^SEED = \d+$', 'SEED = %d' % seed, t, count=1, flags=re.M)
    t, n4 = re.subn(r"with open\('research/h218/h218_results.json', 'w'\) as f:",
                    "with open('research/pit_probe/h218_cost75_seed_out/seed_%d_B%d_BPL%d.json', 'w') as f:" % (seed, B, BPL), t, count=1)
    assert (n1, n2, n3, n4) == (1, 1, 1, 1), (n1, n2, n3, n4)
    assert "open('research/h218/h218_results.json'" not in t  # the only remaining mention is the final print line
    tp = 'research/pit_probe/h218_cost75_seed_out/_run_%d_%d_%d.py' % (seed, B, BPL)
    open(tp, 'w').write(t)
    r = subprocess.run([sys.executable, tp], capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        print('RUN FAILED', seed, B, BPL, r.stderr[-500:])
        continue
    j = json.load(open('research/pit_probe/h218_cost75_seed_out/seed_%d_B%d_BPL%d.json' % (seed, B, BPL)))
    row = dict(seed=seed, B=B, BPL=BPL, verdict=j['verdict'], gates_passed=j['gates_passed'],
               a_lo=j['gate_a']['ci90'][0], a_p=j['gate_a']['p_sr_le_0'],
               b_lo=j['gate_b']['ci90'][0], b_hi=j['gate_b']['ci90'][1], b_p=j['gate_b']['p_le_0'],
               c_lo=j['gate_c']['ci90'][0], c_p=j['gate_c']['p_le_0'],
               d_pct=j['gate_d']['observed_pct'], d_p=j['gate_d']['p_one_sided'], d_p95=j['gate_d']['placebo_p95'],
               book_sr=j['book_net']['sr'])
    res.append(row)
    print('seed %-9d B %-5d BPL %-4d %s gates %d | a_lo %+.4f a_p %.5f | b_lo %+.4f b_p %.5f | c_lo %+.4f c_p %.5f | d_pct %.1f d_p %.5f'
          % (seed, B, BPL, row['verdict'], row['gates_passed'], row['a_lo'], row['a_p'], row['b_lo'], row['b_p'], row['c_lo'], row['c_p'], row['d_pct'], row['d_p']))
    os.remove(tp)

seeds = [r for r in res if r['B'] == 4000]
allpass = [r for r in seeds if r['gates_passed'] == 4]
print()
print('11-seed set: %d of %d pass all four gates' % (len(allpass), len(seeds)))
print('gate (b) CI lower across 11 seeds: min %+.4f max %+.4f | gate (d) pct: min %.1f max %.1f'
      % (min(r['b_lo'] for r in seeds), max(r['b_lo'] for r in seeds), min(r['d_pct'] for r in seeds), max(r['d_pct'] for r in seeds)))
summary = dict(spec='research/pit_probe/PRE_SPEC_h218_cost_seed.md', spec_sha256='f6712c48872e220032948844fe56a0fef45212ee42550314a83b5688f3508565',
               runs=res, seeds_total=len(seeds), seeds_all_pass=len(allpass),
               verdict_class=('ROBUST' if len(allpass) >= 9 else ('MARGINAL' if len(allpass) >= 5 else 'FRAGILE')))
json.dump(summary, open('research/pit_probe/h218_cost75_seed_summary.json', 'w'), indent=1)
print('classification:', summary['verdict_class'])
print('wrote research/pit_probe/h218_cost75_seed_summary.json')
