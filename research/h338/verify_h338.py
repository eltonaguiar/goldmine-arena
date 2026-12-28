"""Independent verifier for H334 - written from the sealed prereg, NOT importing the trial script.
Own CSV reader, own combo ranking, own book arithmetic."""
import csv, hashlib, json, math, datetime as dt

A = ['BTC', 'ETH', 'SOL', 'ADA', 'DOGE', 'XRP', 'LTC', 'BCH', 'BNB', 'LINK', 'ETC', 'XLM', 'TRX', 'EOS', 'DASH', 'ZEC']
NA = len(A)
FEE = 0.0005
ANN = 365.0
WIN = 60
LOOK = 20
LEG = 2
checks = []
def ck(n, ok, got='', want=''):
    checks.append((n, bool(ok), got, want))

op, cl, vo = {}, {}, {}
for s in A:
    o, c, v = {}, {}, {}
    with open('data_proof_x16/%s-USD.csv' % s) as f:
        rd = csv.reader(f)
        hdr = next(rd)
        io, ic, ia, iv = hdr.index('open'), hdr.index('close'), hdr.index('adjclose'), hdr.index('volume')
        for row in rd:
            if not row or not row[0]:
                continue
            try:
                oo, cc, aa, vv = float(row[io]), float(row[ic]), float(row[ia]), float(row[iv])
            except (ValueError, IndexError):
                continue
            if oo > 0 and cc > 0 and aa > 0:
                o[row[0]] = oo * aa / cc
                c[row[0]] = aa
                v[row[0]] = vv if vv == vv and vv > 0 else 0.0
    op[s], cl[s], vo[s] = o, c, v
grid = sorted(set.intersection(*[set(cl[s]) for s in A]))
grid = [d for d in grid if all(d in op[s] for s in A)]
N = len(grid)
J = json.load(open('research/h338/lab_crypto_xs_amihud_mom_combo_16.json'))
ck('grid matches json', ('common grid %d bars' % N) in J['data'], N, 'common grid %d bars' % N)
ck('grid start 2020-04-10', grid[0] == '2020-04-10', grid[0], '2020-04-10')
ck('grid end 2026-12-27', grid[-1] == '2026-12-27', grid[-1], '2026-12-27')
CL = {s: [cl[s][d] for d in grid] for s in A}
OP = {s: [op[s][d] for d in grid] for s in A}
VO = {s: [vo[s][d] for d in grid] for s in A}
RC = {s: [0.0] + [abs(CL[s][t] / CL[s][t - 1] - 1.0) for t in range(1, N)] for s in A}


def amihud(i, s):
    tot = 0.0
    for t in range(i - WIN + 1, i + 1):
        dv = VO[s][t] * CL[s][t] / 1e6
        if dv > 0:
            tot += RC[s][t] / dv
    return tot / WIN


wk = lambda d: dt.date.fromisoformat(d).isocalendar()[:2]
dec = [i for i in range(WIN, N - 1) if wk(grid[i + 1]) != wk(grid[i])]
w_exec, up_exec, down_exec, comb_exec = {}, {}, {}, {}
for i in dec:
    am = {s: amihud(i, s) for s in A}
    sc = {s: CL[s][i] / CL[s][i - LOOK] - 1.0 for s in A}
    ra = {s: r for r, s in enumerate(sorted(A, key=lambda s: (-am[s], s)))}
    rs = {s: r for r, s in enumerate(sorted(A, key=lambda s: (-sc[s], s)))}
    comb = {s: ra[s] + rs[s] for s in A}
    asc = sorted(A, key=lambda s: (comb[s], s))
    low, high = asc[:LEG], asc[-LEG:]
    w = {s: 1.0 / NA for s in A}
    for s in low:
        w[s] = 2.0 / NA
    for s in high:
        w[s] = 0.0
    w_exec[i + 1] = w
    up_exec[i + 1] = low
    down_exec[i + 1] = high
    comb_exec[i + 1] = comb
ck('every week gross 1.0', all(abs(sum(w.values()) - 1.0) < 1e-12 for w in w_exec.values()))
ck('weights only 0, 1/16, 2/16', all(all(abs(v) < 1e-12 or abs(v - 0.0625) < 1e-12 or abs(v - 0.125) < 1e-12 for v in w.values()) for w in w_exec.values()))
ck('2 at 2/16 and 2 at 0 every week', all(sum(1 for v in w.values() if abs(v - 0.125) < 1e-12) == LEG and sum(1 for v in w.values() if v == 0.0) == LEG for w in w_exec.values()))
ck('comb sums to 240 and lies in 0..30 every week', all(abs(sum(c.values()) - 240) < 1e-12 and min(c.values()) >= 0 and max(c.values()) <= 30 for c in comb_exec.values()))
ck('chosen legs are the 2 lowest comb', all(set(up_exec[e]) == set(sorted(comb_exec[e], key=lambda s: (comb_exec[e][s], s))[:LEG]) for e in comb_exec))

rows = []
cur = None
for i in range(N - 1):
    if i in w_exec:
        cur = w_exec[i]
    if cur is None:
        continue
    rows.append((grid[i], i, cur, {s: OP[s][i + 1] / OP[s][i] - 1.0 for s in A}))
net = []
pw = None
for (d, i, w, r) in rows:
    cost = FEE * (sum(w.values()) if pw is None else sum(abs(w[s] - pw[s]) for s in A))
    net.append(sum(w[s] * r[s] for s in A) - cost)
    pw = w
dates = [x[0] for x in rows]
oos = [k for k in range(len(rows)) if dates[k] >= '2018-01-01']


def sr(x):
    m = sum(x) / len(x)
    sd = (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** 0.5
    return m / sd * math.sqrt(ANN)
def cum(x):
    p = 1.0
    for v in x:
        p *= 1 + v
    return p - 1
def mdd(x):
    p = pk = 1.0
    worst = 0.0
    for v in x:
        p *= 1 + v
        pk = max(pk, p)
        worst = min(worst, p / pk - 1)
    return worst

rent = [net[k] for k in oos]
bench = [sum(rows[k][3][s] for s in A) / NA for k in oos]
bench[0] -= FEE
ck('OOS bars match json', len(oos) == J['oos_bars'], len(oos), J['oos_bars'])
ck('OOS start matches json', dates[oos[0]] == J['oos_start'], dates[oos[0]], J['oos_start'])
ck('OOS end matches json', dates[oos[-1]] == J['oos_end'], dates[oos[-1]], J['oos_end'])
ck('book SR matches json', abs(sr(rent) - J['book_net']['sr']) < 1e-9, sr(rent), J['book_net']['sr'])
ck('book cum matches json', abs(cum(rent) - J['book_net']['cum']) < 1e-9, cum(rent), J['book_net']['cum'])
ck('book MDD matches json', abs(mdd(rent) - J['book_net']['mdd']) < 1e-9, mdd(rent), J['book_net']['mdd'])
ck('book vol matches json', abs((sum((v - sum(rent) / len(rent)) ** 2 for v in rent) / (len(rent) - 1)) ** 0.5 * math.sqrt(ANN) * 100 - J['book_net']['vol_ann']) < 1e-9)
ck('bench SR matches json', abs(sr(bench) - J['bench_ew_basket']['sr']) < 1e-9, sr(bench), J['bench_ew_basket']['sr'])
ck('bench cum matches json', abs(cum(bench) - J['bench_ew_basket']['cum']) < 1e-9, cum(bench), J['bench_ew_basket']['cum'])
ng = sum(1 for g in ('gate_a', 'gate_b', 'gate_c', 'gate_d') if J[g].get('pass_'))
ck('gate dicts: 3 of 4 pass (a, c, d)', ng == 3 and not J['gate_b'].get('pass_'), ng, 3)
ck('json h/trial identity', J.get('h') == 'H338' and J.get('trial') == 337, '%s/%s' % (J.get('h'), J.get('trial')), 'H338/337')
ck('gate a PASS (CI lower > 0)', J['gate_a']['ci90'][0] > 0, J['gate_a']['ci90'], '> 0')
ck('gate b FAIL (CI lower <= 0)', J['gate_b']['ci90'][0] <= 0, J['gate_b']['ci90'], '<= 0')
ck('gate c PASS (CI lower > 0)', J['gate_c']['ci90'][0] > 0, J['gate_c']['ci90'], '> 0')
ck('gate d PASS (observed > p95)', J['gate_d']['observed_sr'] > J['gate_d']['placebo_p95'], J['gate_d']['observed_sr'], J['gate_d']['placebo_p95'])
ck('verdict FAIL', J['verdict'] == 'FAIL', J['verdict'], 'FAIL')
ck('no look-ahead 0 mismatches', J['no_lookahead']['mismatches'] == 0, J['no_lookahead']['mismatches'], 0)
ck('prereg sha matches file', J['prereg_sha256'] == hashlib.sha256(open('research/h338/PREREG_H338.md', 'rb').read()).hexdigest())

reb = [k for k in oos if rows[k][1] in w_exec]
ck('OOS rebalances match json', len(reb) == J['oos_rebalances'], len(reb), J['oos_rebalances'])
diffs = []
for a_, b_ in zip(reb[:-1], reb[1:]):
    ia, ib = rows[a_][1], rows[b_][1]
    rh = sum(OP[s][ib] / OP[s][ia] - 1.0 for s in up_exec[ia]) / LEG
    rl = sum(OP[s][ib] / OP[s][ia] - 1.0 for s in down_exec[ia]) / LEG
    diffs.append(rh - rl)
md = sum(diffs) / len(diffs)
ck('holding periods match json', len(diffs) == J['holding_periods'], len(diffs), J['holding_periods'])
ck('gate c point matches json', abs(md - J['gate_c']['mean_hi_minus_lo']) < 1e-12, md, J['gate_c'].get('mean_hi_minus_lo'))

bad = 0
for i in dec[::17]:
    ok = True
    am2, sc2 = {}, {}
    for s in A:
        ds = sorted(dd for dd in vo[s] if dd <= grid[i])
        if len(ds) < WIN or ds[-1] != grid[i]:
            ok = False
            break
        tot = 0.0
        for k in range(1, WIN + 1):
            d0 = ds[-k]
            dv = vo[s][d0] * cl[s][d0] / 1e6
            if dv > 0:
                dprev = sorted(dd for dd in cl[s] if dd < d0)[-1]
                tot += abs(cl[s][d0] / cl[s][dprev] - 1.0) / dv
        am2[s] = tot / WIN
        sc2[s] = cl[s][ds[-1]] / cl[s][ds[-1 - LOOK]] - 1.0
    if not ok:
        bad += 1
        continue
    ra = {s: r for r, s in enumerate(sorted(A, key=lambda s: (-am2[s], s)))}
    rs = {s: r for r, s in enumerate(sorted(A, key=lambda s: (-sc2[s], s)))}
    asc = sorted(A, key=lambda s: (ra[s] + rs[s], s))
    if asc[:LEG] != up_exec[i + 1] or asc[-LEG:] != down_exec[i + 1]:
        bad += 1
ck('own look-ahead spot checks', bad == 0, bad, 0)

npass = sum(1 for _, ok, _, _ in checks if ok)
for n, ok, g, w in checks:
    print('%-40s %s  got=%s want=%s' % (n, 'OK' if ok else 'FAILED', g, w))
print('\n%d/%d checks OK' % (npass, len(checks)))
print('RESULT: ' + ('PASS' if npass == len(checks) else 'FAIL'))
