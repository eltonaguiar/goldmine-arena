"""H254 - CROSS-ASSET MINIMUM-VARIANCE PORTFOLIO (GLD/TLT/SPY), LONG-ONLY, FULLY INVESTED (shrunk 60-day sample covariance, long-only min-variance weights, monthly, gross 1.0, zero parameters).

Pre-registration: research/h254/PREREG_H254.md (sealed 2026-12-26T15:10Z,
sha256 9e901d782d9e11c84b886295706e8fa2d044f4ebfd11ad5c8c7acc3dbfd60b5c) BEFORE any
return, Sharpe, drawdown, CI or gate statistic was computed for this arm.

Rule (fixed, zero parameters, no grid):
  data_proof/{GLD,TLT,SPY}.csv, proof_lib.load_symbol semantics.
  Common grid D = intersection of the 3 date sets.
  At month-end D[i] (i >= 60):
    S = 60-day sample covariance (ddof=1) of close-to-close returns ending at D[i]
    Sigma = 0.5*S + 0.5*diag(S)
    w = argmin w' Sigma w  s.t. sum w = 1, w >= 0   (exact active-set enumeration)
  Execute at the open of D[i+1]; hold to the next month's first execution date.
  r_s(j) = open_s(D[j+1]) / open_s(D[j]) - 1 ; gross(j) = sum_s w_s(j) r_s(j)
  cost(j) = 0.0005 * sum_s |w_s(j) - w_s(j-1)| ; net = gross - cost ; 252 ann.
  Benchmark B: EW 1/3 daily rebalanced, one 5 bps entry.
  OOS on or after 2018-01-01. UNDERPOWERED if < 2,000 OOS bars.
"""
import bisect, csv, json, math, random, datetime as dt

FEE = 0.0005
ANN = 252.0
LB = 60
OOS_START = '2018-01-01'
B = 4000
BLK_SR = 20
BPL = 500
import sys as _sys
SEED = int(_sys.argv[1])
MIN_BARS_FOR_VERDICT = 2000
TRIAL = 253
ASSETS = ['GLD', 'TLT', 'SPY']
NA = len(ASSETS)
PREREG_SHA = '9e901d782d9e11c84b886295706e8fa2d044f4ebfd11ad5c8c7acc3dbfd60b5c'
rng = random.Random(SEED)


def load_symbol(sym):
    op, cl = {}, {}
    with open('data_proof/%s.csv' % sym, newline='') as fh:
        rd = csv.reader(fh)
        hdr = next(rd)
        i_o, i_c, i_a = hdr.index('open'), hdr.index('close'), hdr.index('adjclose')
        for row in rd:
            if not row or not row[0]:
                continue
            try:
                o = float(row[i_o]); c = float(row[i_c]); a = float(row[i_a])
            except (ValueError, IndexError):
                continue
            if not (o > 0 and c > 0 and a > 0):
                continue
            f = a / c if c > 0 else 1.0
            op[row[0]] = o * f
            cl[row[0]] = a
    return op, cl


raw = {s: load_symbol(s) for s in ASSETS}
cal = sorted(set.intersection(*[set(raw[s][1]) for s in ASSETS]))
cal = [d for d in cal if all(d in raw[s][0] for s in ASSETS)]
N = len(cal)
print('assets loaded: %d | common grid %d bars %s..%s' % (len(ASSETS), N, cal[0], cal[-1]))
opens = {s: [raw[s][0][d] for d in cal] for s in ASSETS}
closes = {s: [raw[s][1][d] for d in cal] for s in ASSETS}
rc = {s: [0.0] + [closes[s][k] / closes[s][k - 1] - 1.0 for k in range(1, N)] for s in ASSETS}


def inv_small(M):
    """Exact inverse of a 1x1, 2x2 or 3x3 matrix; None if singular."""
    n = len(M)
    if n == 1:
        return [[1.0 / M[0][0]]] if abs(M[0][0]) > 1e-300 else None
    if n == 2:
        det = M[0][0] * M[1][1] - M[0][1] * M[1][0]
        if abs(det) < 1e-300:
            return None
        return [[M[1][1] / det, -M[0][1] / det], [-M[1][0] / det, M[0][0] / det]]
    a, b, c = M[0]
    d, e, f = M[1]
    g, h, i_ = M[2]
    A = e * i_ - f * h
    B_ = -(d * i_ - f * g)
    C_ = d * h - e * g
    det = a * A + b * B_ + c * C_
    if abs(det) < 1e-300:
        return None
    return [[A / det, -(b * i_ - c * h) / det, (b * f - c * e) / det],
            [B_ / det, (a * i_ - c * g) / det, -(a * f - c * d) / det],
            [C_ / det, -(a * h - b * g) / det, (a * e - b * d) / det]]


def mv_weights(i):
    """Exact long-only minimum-variance weights from the shrunk 60-day covariance ending at D[i]."""
    xs = [[rc[s][k] for k in range(i - LB + 1, i + 1)] for s in ASSETS]
    mu = [sum(x) / LB for x in xs]
    S = [[sum((xs[a][k] - mu[a]) * (xs[b][k] - mu[b]) for k in range(LB)) / (LB - 1) for b in range(NA)] for a in range(NA)]
    Sig = [[0.5 * S[a][b] + (0.5 * S[a][a] if a == b else 0.0) for b in range(NA)] for a in range(NA)]
    best = None
    best_var = None
    for mask in range(1, 1 << NA):
        act = [a for a in range(NA) if mask & (1 << a)]
        sub = [[Sig[a][b] for b in act] for a in act]
        inv = inv_small(sub)
        if inv is None:
            continue
        one = [sum(inv[r][c_] for c_ in range(len(act))) for r in range(len(act))]
        tot = sum(one)
        if abs(tot) < 1e-300:
            continue
        ww = [v / tot for v in one]
        if any(v <= 0.0 for v in ww):
            continue
        wfull = [0.0] * NA
        for k_, a in enumerate(act):
            wfull[a] = ww[k_]
        var = sum(wfull[a] * Sig[a][b] * wfull[b] for a in range(NA) for b in range(NA))
        if best_var is None or var < best_var:
            best_var = var
            best = wfull
    if best is None:
        best = [1.0 / NA] * NA
    return {ASSETS[k]: best[k] for k in range(NA)}


decisions = [i for i in range(LB, N - 1) if cal[i + 1][:7] != cal[i][:7]]
print('decision dates: %d first %s last %s' % (len(decisions), cal[decisions[0]], cal[decisions[-1]]))

w_exec = {}
for i in decisions:
    w_exec[i + 1] = mv_weights(i)

exec_set = set(w_exec)
r_all = {s: [opens[s][j + 1] / opens[s][j] - 1.0 for j in range(N - 1)] for s in ASSETS}

rows = []
w_cur, w_prev = None, None
for j in range(N - 1):
    if j in w_exec:
        w_cur = w_exec[j]
    if w_cur is None:
        continue
    if w_prev is None:
        c = FEE * sum(abs(v) for v in w_cur.values())
    else:
        c = FEE * sum(abs(w_cur.get(s, 0.0) - w_prev.get(s, 0.0)) for s in set(w_cur) | set(w_prev))
    g = sum(w * r_all[s][j] for s, w in w_cur.items())
    rows.append((cal[j], j, dict(w_cur), g - c, g, c))
    w_prev = w_cur
print('panel rows: %d %s..%s' % (len(rows), rows[0][0], rows[-1][0]))

dates = [r[0] for r in rows]
net = [r[3] for r in rows]
gross = [r[4] for r in rows]
oos = [k for k in range(len(rows)) if dates[k] >= OOS_START]
is_idx = [k for k in range(len(rows)) if dates[k] < OOS_START]
print('OOS bars %d %s..%s | IS bars %d' % (len(oos), dates[oos[0]], dates[oos[-1]], len(is_idx)))
powered = len(oos) >= MIN_BARS_FOR_VERDICT
print('powered (>=%d OOS bars): %s' % (MIN_BARS_FOR_VERDICT, powered))

bench = []
for k in oos:
    j = rows[k][1]
    bench.append(sum(r_all[s][j] for s in ASSETS) / NA)
bench[0] -= FEE


def sr(x):
    x = [v for v in x if v == v and abs(v) < float('inf')]
    if len(x) < 2:
        return float('nan')
    m = sum(x) / len(x)
    sd = (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** 0.5
    return float('nan') if sd <= 0 else m / sd * (ANN ** 0.5)


def cum(x):
    p = 1.0
    for v in x:
        p *= 1.0 + v
    return p - 1.0


def mdd(x):
    p = peak = 1.0; worst = 0.0
    for v in x:
        p *= 1.0 + v
        peak = max(peak, p)
        worst = min(worst, p / peak - 1.0)
    return worst


def vol_ann(x):
    m = sum(x) / len(x)
    return (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** 0.5 * (ANN ** 0.5)


oos_net = [net[k] for k in oos]
oos_gross = [gross[k] for k in oos]
oos_cost = sum(rows[k][5] for k in oos)
is_net = [net[k] for k in is_idx]
vol = vol_ann(oos_net)
vol_b = vol_ann(bench)
print('BOOK  net SR %.4f cum %.4f%% mdd %.2f%% vol %.2f%% | gross SR %.4f cum %.4f%% | cost %.4f%%'
      % (sr(oos_net), 100 * cum(oos_net), 100 * mdd(oos_net), 100 * vol, sr(oos_gross), 100 * cum(oos_gross), 100 * oos_cost))
print('B&H   EW 1/3 SPY/TLT/GLD same OOS bars: SR %.4f cum %.4f%% vol %.2f%%' % (sr(bench), 100 * cum(bench), 100 * vol_b))
print('IS    SR %.4f cum %.2f%%' % (sr(is_net), 100 * cum(is_net)))


def geom(p):
    return int(math.log(rng.random()) / math.log(1 - p)) + 1


def boot_idx(L):
    out = []
    while len(out) < L:
        st = rng.randint(0, L - 1)
        ln = min(geom(1.0 / BLK_SR), L - len(out))
        out.extend((st + j) % L for j in range(ln))
    return out[:L]


x = oos_net
L = len(x)
boot = sorted(sr([x[i] for i in boot_idx(L)]) for _ in range(B))
ci_a = (boot[int(0.05 * B)], boot[int(0.95 * B)])
p_a = sum(1 for v in boot if v <= 0) / B
gate_a = ci_a[0] > 0
print('gate(a) SR %.4f CI (%.4f, %.4f) P(SR<=0) %.5f -> %s' % (sr(x), ci_a[0], ci_a[1], p_a, 'PASS' if gate_a else 'FAIL'))

diff_pt = sr(x) - sr(bench)
dif = []
for _ in range(B):
    ii = boot_idx(L)
    dif.append(sr([x[i] for i in ii]) - sr([bench[i] for i in ii]))
dif.sort()
ci_b = (dif[int(0.05 * B)], dif[int(0.95 * B)])
p_b = sum(1 for v in dif if v <= 0) / B
gate_b = ci_b[0] > 0
print('gate(b) book SR %.4f vs EW SR %.4f | diff %.4f CI (%.4f, %.4f) P<=0 %.5f -> %s'
      % (sr(x), sr(bench), diff_pt, ci_b[0], ci_b[1], p_b, 'PASS' if gate_b else 'FAIL'))

# gate (c): realised vol of the book lower than the benchmark, bootstrap CI of vol(bench) - vol(book)
vol_diff_pt = vol_b - vol
vd = []
for _ in range(B):
    ii = boot_idx(L)
    vd.append(vol_ann([bench[i] for i in ii]) - vol_ann([x[i] for i in ii]))
vd.sort()
ci_c = (vd[int(0.05 * B)], vd[int(0.95 * B)])
p_c = sum(1 for v in vd if v <= 0) / B
gate_c = ci_c[0] > 0
print('gate(c) vol bench %.4f book %.4f diff %.4f CI (%.4f, %.4f) P<=0 %.5f -> %s'
      % (vol_b, vol, vol_diff_pt, ci_c[0], ci_c[1], p_c, 'PASS' if gate_c else 'FAIL'))

# gate (d): placebo - same dates, same weight multiset each month, random assignment
obs_sr = sr(x)
pick_rng = random.Random(20261225)
plac = []
for _ in range(BPL):
    wmap = {}
    for e in sorted(exec_set):
        vals = [w_exec[e][s] for s in ASSETS]
        pick_rng.shuffle(vals)
        wmap[e] = {s: v for s, v in zip(ASSETS, vals)}
    pw2, cur_w = None, None
    pl = []
    for k in range(len(net)):
        j = rows[k][1]
        if j in wmap:
            cur_w = wmap[j]
        if cur_w is None:
            pl.append(0.0)
            continue
        if pw2 is None:
            cc = FEE * sum(abs(cur_w[s]) for s in ASSETS)
        else:
            cc = FEE * sum(abs(cur_w.get(s, 0.0) - pw2.get(s, 0.0)) for s in ASSETS)
        pl.append(sum(cur_w.get(s, 0.0) * r_all[s][j] for s in ASSETS) - cc)
        pw2 = cur_w
    plac.append(sr([pl[k] for k in oos]))
plac.sort()
p95 = plac[int(0.95 * BPL)]
p_d = (1 + sum(1 for v in plac if v >= obs_sr)) / (BPL + 1)
gate_d = obs_sr > p95
print('gate(d) observed SR %.4f vs placebo mean %.4f median %.4f p95 %.4f (%.1f pct) p %.4f -> %s'
      % (obs_sr, sum(plac) / BPL, plac[BPL // 2], p95, 100 * sum(1 for v in plac if v < obs_sr) / BPL, p_d, 'PASS' if gate_d else 'FAIL'))

# no-look-ahead structural re-check: truncate the raw series at D[i], recompute the weights
chk_rng = random.Random(20261226)
cand = [i for i in decisions if i + 1 <= N - 2]
idxs = [chk_rng.choice(cand) for _ in range(200)]
no_la_bad = 0
rd = {s: sorted(raw[s][1]) for s in ASSETS}
for i in idxs:
    # forward-fill only up to D[i]
    c2 = {}
    ok = True
    for s in ASSETS:
        ds = rd[s]
        n_up = bisect.bisect_right(ds, cal[i])
        if n_up < LB + 1:
            ok = False; break
        c2[s] = [0.0] + [raw[s][1][ds[k]] / raw[s][1][ds[k - 1]] - 1.0 for k in range(1, n_up)]
    if not ok:
        no_la_bad += 1; continue
    xs2 = [c2[s][-LB:] for s in ASSETS]
    mu2 = [sum(v) / LB for v in xs2]
    S2 = [[sum((xs2[a][k] - mu2[a]) * (xs2[b][k] - mu2[b]) for k in range(LB)) / (LB - 1) for b in range(NA)] for a in range(NA)]
    Sig2 = [[0.5 * S2[a][b] + (0.5 * S2[a][a] if a == b else 0.0) for b in range(NA)] for a in range(NA)]
    best, best_var = None, None
    for mask in range(1, 1 << NA):
        act = [a for a in range(NA) if mask & (1 << a)]
        inv = inv_small([[Sig2[a][b] for b in act] for a in act])
        if inv is None:
            continue
        one = [sum(inv[r][c_] for c_ in range(len(act))) for r in range(len(act))]
        tot = sum(one)
        if abs(tot) < 1e-300:
            continue
        ww = [v / tot for v in one]
        if any(v <= 0.0 for v in ww):
            continue
        wfull = [0.0] * NA
        for k_, a in enumerate(act):
            wfull[a] = ww[k_]
        var = sum(wfull[a] * Sig2[a][b] * wfull[b] for a in range(NA) for b in range(NA))
        if best_var is None or var < best_var:
            best_var, best = var, wfull
    if best is None:
        best = [1.0 / NA] * NA
    if any(abs(best[k_] - w_exec[i + 1][ASSETS[k_]]) > 1e-9 for k_ in range(NA)):
        no_la_bad += 1
print('no-look-ahead re-checks %d mismatches %d -> %s' % (len(idxs), no_la_bad, 'PASS' if no_la_bad == 0 else 'FAIL'))

ov25 = [k for k in oos if dates[k] >= '2025-01-01']
b25 = [bench[k - oos[0]] for k in ov25]
if ov25:
    print('secondary 2025+ window: %d bars %s..%s book net SR %.4f cum %.2f%% vs bench SR %.4f cum %.2f%%'
          % (len(ov25), dates[ov25[0]], dates[ov25[-1]], sr([net[k] for k in ov25]), 100 * cum([net[k] for k in ov25]), sr(b25), 100 * cum(b25)))

verdict = 'PASS' if (gate_a and gate_b and gate_c and gate_d) else 'FAIL'
if not powered:
    verdict = 'UNDERPOWERED'

w_avg = {s: sum(rows[k][2][s] for k in oos) / len(oos) for s in ASSETS}
print('mean weights over OOS:', {k: round(100 * v, 1) for k, v in w_avg.items()})

out = dict(
    trial=TRIAL, h='H254', name='spy_tlt_gld_minvar_portfolio_monthly_daily_long_only', family='CROSS:minvar-3-asset',
    run_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
    prereg='research/h254/PREREG_H254.md (sealed 2026-12-26T15:10Z)', prereg_sha256=PREREG_SHA,
    rule='60-day sample covariance (ddof=1) of close-to-close returns ending at D[i]; Sigma=0.5*S+0.5*diag(S); w=argmin w\'Sigma w s.t. sum w=1, w>=0 by exact active-set enumeration; month-end (i>=60) decision, next-open execution, hold to next month first execution; 5 bps/side on sum|dw|; 252 ann; OOS >= 2018-01-01; benchmark EW 1/3 daily rebalanced one 5 bps entry',
    data='data_proof/[%s].csv (%d assets), common grid %d bars %s..%s' % (','.join(ASSETS), NA, N, cal[0], cal[-1]),
    panel_rows=len(rows), panel_start=dates[0], panel_end=dates[-1],
    oos_bars=len(oos), oos_start=dates[oos[0]], oos_end=dates[oos[-1]], is_bars=len(is_idx),
    min_bars_for_verdict=MIN_BARS_FOR_VERDICT, powered=powered,
    decisions=len(decisions), oos_rebalances=sum(1 for k in oos if rows[k][1] in exec_set), mean_weights_oos=w_avg,
    book_net=dict(sr=sr(oos_net), cum=cum(oos_net), mdd=mdd(oos_net), vol_ann=100 * vol, cost_pct=100 * oos_cost),
    book_gross=dict(sr=sr(oos_gross), cum=cum(oos_gross)),
    in_sample=dict(sr=sr(is_net) if is_idx else None, cum=cum(is_net) if is_idx else 0.0, bars=len(is_idx)),
    bench_ew_basket=dict(sr=sr(bench), cum=cum(bench), vol_ann=100 * vol_b, entry_cost_bps=1e4 * FEE),
    gate_a=dict(sr=sr(x), ci90=[ci_a[0], ci_a[1]], p_sr_le_0=p_a, B=B, block=BLK_SR, seed=SEED, pass_=gate_a),
    gate_b=dict(sr_diff=diff_pt, ci90=[ci_b[0], ci_b[1]], p_le_0=p_b, book_sr=sr(x), bench_sr=sr(bench), B=B, block=BLK_SR, seed=SEED, pass_=gate_b),
    gate_c=dict(vol_bench=vol_b, vol_book=vol, vol_diff=vol_diff_pt, ci90=[ci_c[0], ci_c[1]], p_le_0=p_c, B=B, block=BLK_SR, seed=SEED, pass_=gate_c),
    gate_d=dict(observed_sr=obs_sr, placebo_mean=sum(plac) / BPL, placebo_median=plac[BPL // 2], placebo_p95=p95, observed_pct=100 * sum(1 for v in plac if v < obs_sr) / BPL, p_one_sided=p_d, n=BPL, seed=20261225, pass_=gate_d),
    no_lookahead=dict(rechecks=len(idxs), mismatches=no_la_bad, pass_=(no_la_bad == 0)),
    verdict=verdict, gates_passed=sum([gate_a, gate_b, gate_c, gate_d]), promoted=False, variant_queued=False,
)
if ov25:
    out['secondary_2025'] = dict(bars=len(ov25), start=dates[ov25[0]], end=dates[ov25[-1]], book_net_sr=sr([net[k] for k in ov25]), book_net_cum=cum([net[k] for k in ov25]), bench_sr=sr(b25), bench_cum=cum(b25))
with open('research/seed_diag/h254_seed' + str(SEED) + '.json', 'w') as f:
    json.dump(out, f, indent=1)
print('VERDICT', verdict, dict(a=gate_a, b=gate_b, c=gate_c, d=gate_d))
print('wrote research/h254/h254_results.json')
