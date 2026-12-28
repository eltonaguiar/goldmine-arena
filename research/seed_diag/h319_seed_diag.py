"""H319 - CRYPTO CROSS-SECTIONAL PRICE-VOLUME CORRELATION TILT, 8 COINS, FULLY INVESTED (2 highest 60-day corr(return, volume change) at 2/8, 2 lowest at 0, rest 1/8, weekly, long-only, gross 1.0, zero parameters).

Pre-registration: research/h319/PREREG_H319.md (sealed 2026-12-27T21:40Z,
sha256 5cdefdbb253001f7f459af9855ee2b6d0519261f538f759c0087701edcf2883b) BEFORE any
return, Sharpe, drawdown, CI or gate statistic was computed for this arm.

Rule (fixed, zero parameters, no grid):
  data_proof/<COIN>-USD.csv, proof_lib.load_symbol semantics, plus volume.
  rc_s(t) = ln(close_s(D[t]) / close_s(D[t-1]))
  u_s(t)  = ln(vol_s(D[t]) / vol_s(D[t-1])) when both volumes > 0, else 0.0
  rho_s(i) = Pearson corr(rc_s, u_s) over the n = 60 pairs ending at i (0.0 if a variance is 0)
  At the last common date of each ISO week (i >= 60): rank 8 DESCENDING (ties by ticker);
  base 1/8, 2 highest -> 2/8, 2 lowest -> 0 (fully invested, gross 1.0).
  Execute at the open of D[i+1]; hold to the next week's first execution date.
  r_s(j) = open_s(D[j+1])/open_s(D[j]) - 1 ; gross(j) = sum_s w_s(j) r_s(j)
  cost(j) = 0.0005 * sum_s |w_s(j) - w_s(j-1)| ; net = gross - cost ; 365 ann.
  Benchmark B: EW 1/8 daily rebalanced, one 5 bps entry.
  OOS on or after 2018-01-01. UNDERPOWERED if < 2,000 OOS bars.
"""
import csv, json, math, random, datetime as dt

FEE = 0.0005
ANN = 365.0
WIN = 60
LEG = 2
OOS_START = '2018-01-01'
B = 4000
BLK_SR = 20
BLK_MEAN = 20
BPL = 500
import sys as _sys
SEED = int(_sys.argv[1])
MIN_BARS_FOR_VERDICT = 2000
TRIAL = 318
ASSETS = ['BTC', 'ETH', 'SOL', 'ADA', 'DOGE', 'XRP', 'LTC', 'BCH']
NA = len(ASSETS)
PREREG_SHA = '5cdefdbb253001f7f459af9855ee2b6d0519261f538f759c0087701edcf2883b'
rng = random.Random(SEED)


def load_symbol(sym):
    op, cl, vo = {}, {}, {}
    with open('data_proof/%s-USD.csv' % sym, newline='') as f:
        rd = csv.reader(f)
        hdr = next(rd)
        i_o, i_c, i_a, i_v = hdr.index('open'), hdr.index('close'), hdr.index('adjclose'), hdr.index('volume')
        for row in rd:
            if not row or not row[0]:
                continue
            try:
                o = float(row[i_o]); c = float(row[i_c]); a = float(row[i_a]); v = float(row[i_v])
            except (ValueError, IndexError):
                continue
            if not (o > 0 and c > 0 and a > 0):
                continue
            f = a / c if c > 0 else 1.0
            op[row[0]] = o * f
            cl[row[0]] = a
            vo[row[0]] = v
    return op, cl, vo


data = {s: load_symbol(s) for s in ASSETS}
for s in ASSETS:
    ds = sorted(data[s][1])
    print('  %s: %d bars %s..%s' % (s, len(ds), ds[0], ds[-1]))
grid = sorted(set.intersection(*[set(data[s][1].keys()) for s in ASSETS]))
grid = [d for d in grid if all(d in data[s][0] for s in ASSETS)]
N = len(grid)
print('common grid: %d bars %s..%s' % (N, grid[0], grid[-1]))
O = {s: [data[s][0][d] for d in grid] for s in ASSETS}
C = {s: [data[s][1][d] for d in grid] for s in ASSETS}
V = {s: [data[s][2][d] for d in grid] for s in ASSETS}
rc = {s: [None] + [math.log(C[s][t] / C[s][t - 1]) for t in range(1, N)] for s in ASSETS}
uc = {s: [None] + [(math.log(V[s][t] / V[s][t - 1]) if (V[s][t] > 0 and V[s][t - 1] > 0) else 0.0) for t in range(1, N)] for s in ASSETS}


def corr_at(s, i):
    x = rc[s][i - WIN + 1:i + 1]
    y = uc[s][i - WIN + 1:i + 1]
    n = float(WIN)
    mx = sum(x) / n; my = sum(y) / n
    vx = sum((t - mx) ** 2 for t in x) / n
    vy = sum((t - my) ** 2 for t in y) / n
    if vx <= 0 or vy <= 0:
        return 0.0
    cv = sum((x[t] - mx) * (y[t] - my) for t in range(int(n))) / n
    return cv / math.sqrt(vx * vy)


def sig_at(i):
    return {s: corr_at(s, i) for s in ASSETS}


def week_key(d):
    y, w, _ = dt.date.fromisoformat(d).isocalendar()
    return (y, w)


decisions = [i for i in range(WIN, N - 1) if week_key(grid[i + 1]) != week_key(grid[i])]
print('decision dates: %d first %s last %s' % (len(decisions), grid[decisions[0]], grid[decisions[-1]]))

w_exec, hi_exec, lo_exec = {}, {}, {}
for i in decisions:
    sg = sig_at(i)
    order = sorted(ASSETS, key=lambda s: (-sg[s], s))
    w = {s: 1.0 / NA for s in ASSETS}
    hi, lo = order[:LEG], order[-LEG:]
    for s in hi:
        w[s] = 2.0 / NA
    for s in lo:
        w[s] = 0.0
    w_exec[i + 1] = w
    hi_exec[i + 1] = hi
    lo_exec[i + 1] = lo

exec_set = set(w_exec)
w_day = []
cur = None
for i in range(N - 1):
    if i in exec_set:
        cur = w_exec[i]
    w_day.append(cur)

rows = []
for i in range(N - 1):
    if w_day[i] is None:
        continue
    r = {s: O[s][i + 1] / O[s][i] - 1.0 for s in ASSETS}
    rows.append((grid[i], i, w_day[i], r))
print('panel rows %d %s..%s' % (len(rows), rows[0][0], rows[-1][0]))

net, gross, cost = [], [], []
pw = None
for (d, i, ww, r) in rows:
    if pw is None:
        c = FEE * sum(abs(ww[s]) for s in ASSETS)
    else:
        c = FEE * sum(abs(ww[s] - pw[s]) for s in ASSETS)
    g = sum(ww[s] * r[s] for s in ASSETS)
    net.append(g - c); gross.append(g); cost.append(c)
    pw = ww

dates = [x[0] for x in rows]
oos = [k for k in range(len(rows)) if dates[k] >= OOS_START]
is_idx = [k for k in range(len(rows)) if dates[k] < OOS_START]
print('OOS bars %d %s..%s | IS bars %d' % (len(oos), dates[oos[0]], dates[oos[-1]], len(is_idx)))
rebal_oos = [k for k in oos if rows[k][1] in exec_set]
print('OOS rebalance execution dates: %d' % len(rebal_oos))
powered = len(oos) >= MIN_BARS_FOR_VERDICT
print('powered (>=%d OOS bars): %s' % (MIN_BARS_FOR_VERDICT, powered))


def sr(x):
    x = [v for v in x if v == v and abs(v) < float('inf')]
    if len(x) < 2:
        return float('nan')
    m = sum(x) / len(x)
    sd = (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** 0.5
    return m / sd * (ANN ** 0.5) if sd > 0 else float('nan')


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


oos_net = [net[k] for k in oos]
oos_gross = [gross[k] for k in oos]
oos_cost = sum(cost[k] for k in oos)
is_net = [net[k] for k in is_idx]
bench = [sum(rows[k][3][s] for s in ASSETS) / NA for k in oos]
bench[0] -= FEE
vol = (sum((v - sum(oos_net) / len(oos_net)) ** 2 for v in oos_net) / (len(oos_net) - 1)) ** 0.5 * (ANN ** 0.5)
print('BOOK  net SR %.4f cum %.4f%% mdd %.2f%% vol %.2f%% | gross SR %.4f cum %.4f%% | cost %.4f%%'
      % (sr(oos_net), 100 * cum(oos_net), 100 * mdd(oos_net), 100 * vol, sr(oos_gross), 100 * cum(oos_gross), 100 * oos_cost))
print('IS    SR %.4f cum %.2f%%' % (sr(is_net), 100 * cum(is_net)))
print('B&H   EW-8 same OOS bars: SR %.4f cum %.4f%%' % (sr(bench), 100 * cum(bench)))


def geom(p):
    return int(math.log(rng.random()) / math.log(1 - p)) + 1


def boot_sr(x, B_):
    L = len(x); out = []
    for _ in range(B_):
        s = []
        while len(s) < L:
            st = rng.randint(0, L - 1)
            ln = min(geom(1.0 / BLK_SR), L - len(s))
            s.extend(x[(st + j) % L] for j in range(ln))
        out.append(sr(s[:L]))
    return sorted(out)


x = oos_net
L = len(x)
boot = boot_sr(x, B)
ci_a = (boot[int(0.05 * B)], boot[int(0.95 * B)])
p_a = sum(1 for v in boot if v <= 0) / B
gate_a = ci_a[0] > 0
print('gate(a) SR %.4f CI (%.4f, %.4f) P(SR<=0) %.5f -> %s' % (sr(x), ci_a[0], ci_a[1], p_a, 'PASS' if gate_a else 'FAIL'))

diff_pt = sr(x) - sr(bench)
dif = []
for _ in range(B):
    idxs = []
    while len(idxs) < L:
        st = rng.randint(0, L - 1)
        ln = min(geom(1.0 / BLK_SR), L - len(idxs))
        idxs.extend((st + j) % L for j in range(ln))
    ii = idxs[:L]
    dif.append(sr([x[i] for i in ii]) - sr([bench[i] for i in ii]))
dif.sort()
ci_b = (dif[int(0.05 * B)], dif[int(0.95 * B)])
p_b = sum(1 for v in dif if v <= 0) / B
gate_b = ci_b[0] > 0
print('gate(b) book SR %.4f vs EW-8 SR %.4f | diff %.4f CI (%.4f, %.4f) P<=0 %.5f -> %s'
      % (sr(x), sr(bench), diff_pt, ci_b[0], ci_b[1], p_b, 'PASS' if gate_b else 'FAIL'))

periods = []
for a_, b_ in zip(rebal_oos[:-1], rebal_oos[1:]):
    ia, ib = rows[a_][1], rows[b_][1]
    if ib <= ia:
        continue
    rl = sum(O[s][ib] / O[s][ia] - 1.0 for s in lo_exec[ia]) / LEG
    rh = sum(O[s][ib] / O[s][ia] - 1.0 for s in hi_exec[ia]) / LEG
    periods.append(dict(diff=rh - rl, ret_lo=rl, ret_hi=rh))
mean_diff = sum(p['diff'] for p in periods) / len(periods)
print('OOS holding periods: %d | mean hi-minus-lo %.4f%%' % (len(periods), 100 * mean_diff))


def boot_mean(y, B_):
    L_ = len(y); out = []
    for _ in range(B_):
        s = []
        while len(s) < L_:
            st = rng.randint(0, L_ - 1)
            ln = min(geom(1.0 / BLK_MEAN), L_ - len(s))
            s.extend(y[(st + j) % L_] for j in range(ln))
        out.append(sum(s[:L_]) / L_)
    return sorted(out)


md = [p['diff'] for p in periods]
bm = boot_mean(md, B)
ci_c = (bm[int(0.05 * B)], bm[int(0.95 * B)])
p_c = sum(1 for v in bm if v <= 0) / B
gate_c = ci_c[0] > 0
print('gate(c) hi-minus-lo mean %.4f%% CI (%.4f%%, %.4f%%) P<=0 %.5f -> %s'
      % (100 * mean_diff, 100 * ci_c[0], 100 * ci_c[1], p_c, 'PASS' if gate_c else 'FAIL'))

obs_sr = sr(x)
plac = []
for _ in range(BPL):
    perm = ASSETS[:]
    rng.shuffle(perm)
    wmap = {}
    for i in decisions:
        sg = sig_at(i)
        order = sorted(ASSETS, key=lambda s: (-sg[s], s))
        w = {s: 1.0 / NA for s in ASSETS}
        for s in order[:LEG]:
            w[s] = 2.0 / NA
        for s in order[-LEG:]:
            w[s] = 0.0
        vals = sorted(w.values(), reverse=True)
        wmap[i + 1] = {perm[k]: vals[k] for k in range(NA)}
    pl = []
    pw2 = None
    for k in range(len(net)):
        i = rows[k][1]
        if i in wmap:
            cur_w = wmap[i]
        if pw2 is None:
            cc = FEE * sum(abs(cur_w[s]) for s in ASSETS)
        else:
            cc = FEE * sum(abs(cur_w[s] - pw2[s]) for s in ASSETS)
        pl.append(sum(cur_w[s] * rows[k][3][s] for s in ASSETS) - cc)
        pw2 = cur_w
    plac.append(sr([pl[k] for k in oos]))
plac.sort()
p95 = plac[int(0.95 * BPL)]
p_d = (1 + sum(1 for v in plac if v >= obs_sr)) / (BPL + 1)
gate_d = obs_sr > p95
print('gate(d) observed SR %.4f vs placebo mean %.4f median %.4f p95 %.4f | pct %.1f p %.4f -> %s'
      % (obs_sr, sum(plac) / BPL, plac[BPL // 2], p95, 100 * sum(1 for v in plac if v < obs_sr) / BPL, p_d,
         'PASS' if gate_d else 'FAIL'))

chk = random.Random(20261227)
cand = [i for i in decisions if grid[i] >= OOS_START]
idxs = [chk.choice(cand) for _ in range(200)]
no_la_bad = 0
for i in idxs:
    d = grid[i]
    sg2 = {}
    ok = True
    for s in ASSETS:
        cl = data[s][1]
        vv = data[s][2]
        ds = sorted(kk for kk in cl if kk <= d)
        if len(ds) < WIN + 1:
            ok = False; break
        dd = ds[-WIN - 1:]
        x2 = [math.log(cl[dd[t]] / cl[dd[t - 1]]) for t in range(1, len(dd))]
        y2 = [(math.log(vv[dd[t]] / vv[dd[t - 1]]) if (vv[dd[t]] > 0 and vv[dd[t - 1]] > 0) else 0.0) for t in range(1, len(dd))]
        n = float(WIN)
        mx = sum(x2) / n; my = sum(y2) / n
        vx = sum((t - mx) ** 2 for t in x2) / n
        vy = sum((t - my) ** 2 for t in y2) / n
        if vx <= 0 or vy <= 0:
            sg2[s] = 0.0
            continue
        cv = sum((x2[t] - mx) * (y2[t] - my) for t in range(int(n))) / n
        sg2[s] = cv / math.sqrt(vx * vy)
    if not ok:
        no_la_bad += 1; continue
    order = sorted(ASSETS, key=lambda s: (-sg2[s], s))
    if order[:LEG] != hi_exec[i + 1] or order[-LEG:] != lo_exec[i + 1]:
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

out = dict(
    trial=TRIAL, h='H319', name='crypto_xs_volretcorr_tilt_8_weekly_daily', family='CRYPTO:xs-volretcorr-tilt-8',
    run_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
    prereg='research/h319/PREREG_H319.md (sealed 2026-12-27T21:40Z)', prereg_sha256=PREREG_SHA,
    rule='rc=ln(close_t/close_t-1); u=ln(vol_t/vol_t-1) (0 if a volume is 0); rho=Pearson corr(rc,u) over the 60 pairs ending i (0 if a variance is 0); at last common date of each ISO week (i>=60) rank 8 DESCENDING (ties by ticker); base 1/8, 2 highest -> 2/8, 2 lowest -> 0 (fully invested); execute next open, hold to next week first execution; 5 bps/side on sum|dw|; 365 ann; OOS >= 2018-01-01; benchmark EW-8 daily rebalanced one 5 bps entry',
    data='data_proof/ 8 coins, adjclose-scaled; common grid %d bars %s..%s' % (N, grid[0], grid[-1]),
    panel_rows=len(rows), panel_start=dates[0], panel_end=dates[-1],
    oos_bars=len(oos), oos_start=dates[oos[0]], oos_end=dates[oos[-1]], is_bars=len(is_idx),
    min_bars_for_verdict=MIN_BARS_FOR_VERDICT, powered=powered,
    oos_rebalances=len(rebal_oos), holding_periods=len(periods),
    book_net=dict(sr=sr(oos_net), cum=cum(oos_net), mdd=mdd(oos_net), vol_ann=100 * vol, cost_pct=100 * oos_cost),
    book_gross=dict(sr=sr(oos_gross), cum=cum(oos_gross)),
    in_sample=dict(sr=sr(is_net) if is_idx else None, cum=cum(is_net) if is_idx else 0.0, bars=len(is_idx)),
    bench_ew_basket=dict(sr=sr(bench), cum=cum(bench), entry_cost_bps=1e4 * FEE),
    gate_a=dict(sr=sr(x), ci90=[ci_a[0], ci_a[1]], p_sr_le_0=p_a, B=B, block=BLK_SR, pass_=gate_a),
    gate_b=dict(sr_diff=diff_pt, ci90=[ci_b[0], ci_b[1]], p_le_0=p_b, book_sr=sr(x), bench_sr=sr(bench), B=B, block=BLK_SR, pass_=gate_b),
    gate_c=dict(mean_hi_minus_lo=mean_diff, ci90=[ci_c[0], ci_c[1]], p_le_0=p_c, n_periods=len(periods), B=B, block=BLK_MEAN, pass_=gate_c),
    gate_d=dict(observed_sr=obs_sr, placebo_mean=sum(plac) / BPL, placebo_median=plac[BPL // 2], placebo_p95=p95,
                observed_pct=100 * sum(1 for v in plac if v < obs_sr) / BPL, p_one_sided=p_d, n=BPL, pass_=gate_d),
    no_lookahead=dict(rechecks=len(idxs), mismatches=no_la_bad, pass_=(no_la_bad == 0)),
    diagnostics=dict(periods_mean_lo=sum(p['ret_lo'] for p in periods) / len(periods),
                     periods_mean_hi=sum(p['ret_hi'] for p in periods) / len(periods)),
    verdict=verdict,
    promoted=False, variant_queued=False,
)
if ov25:
    out['secondary_2025'] = dict(bars=len(ov25), start=dates[ov25[0]], end=dates[ov25[-1]],
                                 book_net_sr=sr([net[k] for k in ov25]), book_net_cum=cum([net[k] for k in ov25]),
                                 bench_sr=sr(b25), bench_cum=cum(b25))
with open('research/seed_diag/h319_seed' + str(SEED) + '.json', 'w') as f:
    json.dump(out, f, indent=2, default=str)
print('VERDICT', verdict, dict(a=gate_a, b=gate_b, c=gate_c, d=gate_d))
