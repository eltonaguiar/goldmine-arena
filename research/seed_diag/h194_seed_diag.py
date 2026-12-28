"""H194 - DUAL-ASSET Z-SCORE MEAN-REVERSION SPY/TLT (monthly decisions, long-only, always invested, hysteresis band), daily.

Pre-registration: research/h194/PREREG_H194.md (sealed 2026-12-25T20:28Z) BEFORE any
return, Sharpe, drawdown, CI or gate statistic was computed for this arm.

Rule (fixed, zero parameters, no grid):
  data_proof/{SPY,TLT}.csv read exactly like proof_lib.load_symbol
  (OHLC scaled by adjclose/close, close = adjclose, non-positive rows dropped).
  Common date grid D[0..N-1].
  z(i) = (log(close_SPY(D[i])/close_TLT(D[i])) - mean over D[i-59..i]) / sd over D[i-59..i]  (ddof=1)
  Walk decision dates (last grid date of each month, i >= 60), starting w = (0.5, 0.5):
      z <= -1.0 -> w = (1.0, 0.0)  (SPY)
      z >= +1.0 -> w = (0.0, 1.0)  (TLT)
      else keep previous w  (hysteresis)
  Execute at the OPEN of D[i+1]; hold until the next month's first execution date.
  r_a(j)   = open_a(D[j+1]) / open_a(D[j]) - 1
  gross(j) = w_SPY(j) * r_SPY(j) + w_TLT(j) * r_TLT(j)
  cost(j)  = 0.0005 * (|d w_SPY| + |d w_TLT|)   (weights 0 before first execution)
  net(j)   = gross(j) - cost(j) ; 252 annualisation.

Benchmark C: static EW 50/50 SPY/TLT (daily rebalanced), one 5 bps entry.
"""
import csv, json, random, datetime as dt, math
from collections import OrderedDict

FEE = 0.0005
ANN = 252.0
LB = 60
OOS_START = '2018-01-01'
B = 4000
BLK_SR = 20
BLK_MEAN = 20
BPL = 500
import sys as _sys
SEED = int(_sys.argv[1])
MIN_BARS_FOR_VERDICT = 2000
A = 'SPY'
BB = 'TLT'
ASSETS = [A, BB]
rng = random.Random(SEED)


def load_symbol(sym):
    """proof_lib.load_symbol semantics: OHLC scaled by adjclose/close, close = adjclose,
    non-positive rows dropped; date-indexed OrderedDict."""
    op, cl = OrderedDict(), OrderedDict()
    with open('data_proof/%s.csv' % sym, newline='') as f:
        rd = csv.reader(f)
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


data = {}
for s in ASSETS:
    data[s] = load_symbol(s)
    ds = sorted(data[s][1].keys())
    print('  %s: %d bars %s..%s' % (s, len(ds), ds[0], ds[-1]))

grid = sorted(set.intersection(*[set(data[s][1].keys()) for s in ASSETS]))
grid = [d for d in grid if all(d in data[s][0] for s in ASSETS)]
print('common grid: %d bars %s..%s' % (len(grid), grid[0], grid[-1]))

lr = [math.log(data[A][1][d] / data[BB][1][d]) for d in grid]


def zscore(i):
    if i < LB - 1:
        return None
    w = lr[i - LB + 1:i + 1]
    m = sum(w) / LB
    sd = (sum((v - m) ** 2 for v in w) / (LB - 1)) ** 0.5
    if sd <= 0:
        return None
    return (lr[i] - m) / sd


# decision dates: last grid date of each month with i >= LB and a next grid date
decisions = []
for i in range(LB, len(grid) - 1):
    if grid[i + 1][:7] != grid[i][:7]:
        decisions.append(i)
print('decision dates: %d first %s last %s' % (len(decisions), grid[decisions[0]], grid[decisions[-1]]))

w_exec = {}
z_exec = {}
w = {A: 0.5, BB: 0.5}
for i in decisions:
    z = zscore(i)
    assert z is not None
    if z <= -1.0:
        w = {A: 1.0, BB: 0.0}
    elif z >= 1.0:
        w = {A: 0.0, BB: 1.0}
    w_exec[i + 1] = dict(w)
    z_exec[i + 1] = z

n_ret = len(grid) - 1
w_day = []
cur = None
exec_set = set(w_exec)
for i in range(n_ret):
    if i in exec_set:
        cur = w_exec[i]
    w_day.append(cur)

rows = []
for i in range(n_ret):
    if w_day[i] is None:
        continue
    r = {s: data[s][0][grid[i + 1]] / data[s][0][grid[i]] - 1.0 for s in ASSETS}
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
    net.append(g - c)
    gross.append(g)
    cost.append(c)
    pw = ww

dates = [x[0] for x in rows]
oos = [k for k in range(len(rows)) if dates[k] >= OOS_START]
is_idx = [k for k in range(len(rows)) if dates[k] < OOS_START]
print('OOS bars %d %s..%s | IS bars %d' % (len(oos), dates[oos[0]], dates[oos[-1]], len(is_idx)))
rebal_oos = [k for k in oos if rows[k][1] in exec_set]
print('OOS rebalance execution dates: %d' % len(rebal_oos))
print('mean OOS weights: %s %.3f, %s %.3f' % (A, sum(rows[k][2][A] for k in oos) / len(oos), BB, sum(rows[k][2][BB] for k in oos) / len(oos)))

powered = len(oos) >= MIN_BARS_FOR_VERDICT
print('powered (>=%d OOS bars): %s' % (MIN_BARS_FOR_VERDICT, powered))


def sr(x):
    x = [v for v in x if v == v and abs(v) < float('inf')]
    if len(x) < 2:
        return float('nan')
    m = sum(x) / len(x)
    sd = (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** 0.5
    if sd <= 0:
        return float('nan')
    return m / sd * (ANN ** 0.5)


def cum(x):
    p = 1.0
    for v in x:
        p *= (1.0 + v)
    return p - 1.0


def mdd(x):
    p, peak, worst = 1.0, 1.0, 0.0
    for v in x:
        p *= (1.0 + v)
        if p > peak:
            peak = p
        dd = p / peak - 1.0
        if dd < worst:
            worst = dd
    return worst


oos_net = [net[k] for k in oos]
oos_gross = [gross[k] for k in oos]
oos_cost = sum(cost[k] for k in oos)
is_net = [net[k] for k in is_idx]
bench_gross = [0.5 * rows[k][3][A] + 0.5 * rows[k][3][BB] for k in oos]
bench = list(bench_gross)
bench[0] = bench[0] - FEE
vol = (sum((v - sum(oos_net) / len(oos_net)) ** 2 for v in oos_net) / (len(oos_net) - 1)) ** 0.5 * (ANN ** 0.5)
print('BOOK  net SR %.4f cum %.4f%% mdd %.2f%% vol %.2f%% | gross SR %.4f cum %.4f%% | cost %.4f%%'
      % (sr(oos_net), 100 * cum(oos_net), 100 * mdd(oos_net), 100 * vol, sr(oos_gross), 100 * cum(oos_gross), 100 * oos_cost))
print('IS    SR %.4f cum %.2f%%' % (sr(is_net), 100 * cum(is_net)))
print('B&H   EW 50/50 SPY/TLT same OOS bars: SR %.4f cum %.4f%%' % (sr(bench), 100 * cum(bench)))


def geom(p):
    u = rng.random()
    return int(math.log(u) / math.log(1 - p)) + 1


def boot_sr(x, B_):
    L = len(x)
    out = []
    for _ in range(B_):
        s = []
        while len(s) < L:
            st = rng.randint(0, L - 1)
            ln = min(geom(1.0 / BLK_SR), L - len(s))
            s.extend(x[(st + j) % L] for j in range(ln))
        out.append(sr(s[:L]))
    return sorted(out)


# gate (a)
x = oos_net
L = len(x)
boot = boot_sr(x, B)
ci_a = (boot[int(0.05 * B)], boot[int(0.95 * B)])
p_a = sum(1 for v in boot if v <= 0) / B
gate_a = ci_a[0] > 0
print('gate(a) SR %.4f CI (%.4f, %.4f) P(SR<=0) %.3f -> %s' % (sr(x), ci_a[0], ci_a[1], p_a, 'PASS' if gate_a else 'FAIL'))

# gate (b)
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
print('gate(b) book SR %.4f vs EW B&H SR %.4f | diff %.4f CI (%.4f, %.4f) P<=0 %.3f -> %s'
      % (sr(x), sr(bench), diff_pt, ci_b[0], ci_b[1], p_b, 'PASS' if gate_b else 'FAIL'))

# gate (c): forecast content on OOS holding periods where the book SWITCHED (gross book vs EW)
pos_of = {rows[k][1]: k for k in range(len(rows))}
execs_all = sorted(exec_set)
periods = []
prev_w = {A: 0.5, BB: 0.5}
for e_prev, e_now in zip(execs_all[:-1], execs_all[1:]):
    w_now = w_exec[e_now]
    switched = (w_now[A] != prev_w[A]) or (w_now[BB] != prev_w[BB])
    gb = 1.0
    eb = 1.0
    for j in range(e_prev, e_now):
        kk = pos_of[j]
        gb *= (1.0 + gross[kk])
        eb *= (1.0 + 0.5 * rows[kk][3][A] + 0.5 * rows[kk][3][BB])
    if grid[e_prev] >= OOS_START:
        periods.append(dict(switched=switched, diff=(gb - 1.0) - (eb - 1.0)))
    prev_w = w_now
act = [p for p in periods if p['switched']]
assert act, 'no switched OOS periods'
mean_diff = sum(p['diff'] for p in act) / len(act)
print('OOS holding periods: %d | switched %d' % (len(periods), len(act)))
print('switched-period mean (book gross - EW): %.4f%%' % (100 * mean_diff))


def boot_diff(periods, B_):
    Lp = len(periods)
    out = []
    for _ in range(B_):
        s = []
        while len(s) < Lp:
            st = rng.randint(0, Lp - 1)
            ln = min(geom(1.0 / BLK_MEAN), Lp - len(s))
            s.extend(periods[(st + j) % Lp] for j in range(ln))
        s = s[:Lp]
        ac = [p['diff'] for p in s if p['switched']]
        out.append(sum(ac) / len(ac) if ac else float('nan'))
    return sorted(v for v in out if v == v)


bc = boot_diff(periods, B)
ci_c = (bc[int(0.05 * len(bc))], bc[int(0.95 * len(bc))])
p_c = sum(1 for v in bc if v <= 0) / len(bc)
gate_c = ci_c[0] > 0
print('gate(c) switched-period book-minus-EW: %.2f bp CI (%.2f, %.2f) bp P<=0 %.3f -> %s'
      % (1e4 * mean_diff, 1e4 * ci_c[0], 1e4 * ci_c[1], p_c, 'PASS' if gate_c else 'FAIL'))

# gate (d): matched-exposure placebo - same rebalance dates and weights, SPY/TLT swapped at random per rebalance
obs_sr = sr(x)
plac = []
swap_rng = random.Random(20261225)
for _ in range(BPL):
    pl = []
    pw2 = None
    for (d, i, ww, r) in rows:
        if i in exec_set:
            w0 = w_exec[i]
            cur_w = {A: w0[BB], BB: w0[A]} if swap_rng.random() < 0.5 else {A: w0[A], BB: w0[BB]}
        if pw2 is None:
            cc = FEE * sum(abs(cur_w[s]) for s in ASSETS)
        else:
            cc = FEE * sum(abs(cur_w[s] - pw2[s]) for s in ASSETS)
        pl.append(sum(cur_w[s] * r[s] for s in ASSETS) - cc)
        pw2 = cur_w
    plac.append(sr([pl[k] for k in oos]))
plac.sort()
p95 = plac[int(0.95 * BPL)]
p_d = (1 + sum(1 for v in plac if v >= obs_sr)) / (BPL + 1)
gate_d = obs_sr > p95
print('gate(d) observed SR %.4f vs placebo mean %.4f median %.4f p95 %.4f | pct %.1f p %.4f -> %s'
      % (obs_sr, sum(plac) / BPL, plac[BPL // 2], p95, 100 * sum(1 for v in plac if v < obs_sr) / BPL, p_d,
         'PASS' if gate_d else 'FAIL'))

# --- no-look-ahead structural re-check
chk = random.Random(20261225)
cand = [i for i in decisions if grid[i] >= OOS_START]
idxs = [chk.choice(cand) for _ in range(200)]
no_la_bad = 0
prev_exec = {}
last_w = {A: 0.5, BB: 0.5}
for i in decisions:
    prev_exec[i + 1] = dict(last_w)
    last_w = w_exec[i + 1]
for i in idxs:
    d = grid[i]
    sub = {s: {kk: vv for kk, vv in data[s][1].items() if kk <= d} for s in ASSETS}
    g2 = sorted(set(sub[A]) & set(sub[BB]))
    if grid[i - LB + 1] not in g2 or d not in g2:
        no_la_bad += 1
        continue
    pos = g2.index(d)
    vals = [math.log(sub[A][g2[k]] / sub[BB][g2[k]]) for k in range(pos - LB + 1, pos + 1)]
    m = sum(vals) / LB
    sd = (sum((v - m) ** 2 for v in vals) / (LB - 1)) ** 0.5
    z2 = (vals[-1] - m) / sd
    if abs(z2 - z_exec[i + 1]) > 1e-9:
        no_la_bad += 1
        continue
    pw_ = prev_exec[i + 1]
    if z2 <= -1.0:
        ew = {A: 1.0, BB: 0.0}
    elif z2 >= 1.0:
        ew = {A: 0.0, BB: 1.0}
    else:
        ew = dict(pw_)
    if ew[A] != w_exec[i + 1][A] or ew[BB] != w_exec[i + 1][BB]:
        no_la_bad += 1
print('no-look-ahead re-checks %d mismatches %d -> %s' % (len(idxs), no_la_bad, 'PASS' if no_la_bad == 0 else 'FAIL'))

# secondary descriptive 2025+ window
ov25 = [k for k in oos if dates[k] >= '2025-01-01']
b25 = [0.5 * rows[k][3][A] + 0.5 * rows[k][3][BB] for k in ov25]
b25_net = list(b25)
b25_net[0] = b25_net[0] - FEE
if ov25:
    print('secondary 2025+ window: %d bars %s..%s book net SR %.4f cum %.2f%% vs bench SR %.4f cum %.2f%%'
          % (len(ov25), dates[ov25[0]], dates[ov25[-1]], sr([net[k] for k in ov25]), 100 * cum([net[k] for k in ov25]),
             sr(b25_net), 100 * cum(b25_net)))

mean_w = {s: sum(rows[k][2][s] for k in oos) / len(oos) for s in ASSETS}
switches_oos = sum(1 for p in periods if p['switched'])

verdict = 'PASS' if (gate_a and gate_b and gate_c and gate_d) else 'FAIL'
if not powered:
    verdict = 'UNDERPOWERED'

out = dict(
    trial=194, h='H194', name='spy_tlt_zscore_band_monthly_daily_long_only',
    run_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
    prereg='research/h194/PREREG_H194.md (sealed 2026-12-25T20:28Z)',
    prereg_sha256='803398b5f8b3a6c62e419c98037ef86b875f1422f2f657923968fc4c039731b5',
    rule='z(i)=(log(close_SPY/close_TLT)-60d mean)/60d sd (ddof=1); z<=-1 -> SPY 1.0, z>=+1 -> TLT 1.0, else keep previous (hysteresis, start 0.5/0.5); monthly decision at last grid date of month, execute next open, hold to next month first execution date; daily return open(D[i+1])/open(D[i])-1; 5 bps/side on sum|change in weight|; 252 ann; OOS on or after 2018-01-01; benchmark EW 50/50 SPY/TLT daily rebalanced one 5 bps entry',
    data='data_proof/{SPY,TLT}.csv via proof_lib.load_symbol semantics (adjclose scaled OHLC); common grid 6,133 bars 2002-07-30..2026-12-11',
    panel_rows=len(rows), panel_start=dates[0], panel_end=dates[-1],
    oos_bars=len(oos), oos_start=dates[oos[0]], oos_end=dates[oos[-1]], is_bars=len(is_idx),
    min_bars_for_verdict=MIN_BARS_FOR_VERDICT, powered=powered,
    oos_rebalances=len(rebal_oos), holding_periods=len(periods),
    mean_weights_oos=mean_w,
    book_net=dict(sr=sr(oos_net), cum=cum(oos_net), mdd=mdd(oos_net), vol_ann=100 * vol, cost_pct=100 * oos_cost),
    book_gross=dict(sr=sr(oos_gross), cum=cum(oos_gross)),
    in_sample=dict(sr=sr(is_net), cum=cum(is_net), bars=len(is_idx)),
    bench_ew_buyhold=dict(sr=sr(bench), cum=cum(bench), gross_sr=sr(bench_gross), gross_cum=cum(bench_gross), entry_cost_bps=1e4 * FEE),
    gate_a=dict(sr=sr(x), ci90=[ci_a[0], ci_a[1]], p_sr_le_0=p_a, B=B, block=BLK_SR, pass_=gate_a),
    gate_b=dict(sr_diff=diff_pt, ci90=[ci_b[0], ci_b[1]], p_le_0=p_b, book_sr=sr(x), bench_sr=sr(bench), B=B, block=BLK_SR, pass_=gate_b),
    gate_c=dict(mean_active_diff=mean_diff, ci90=[ci_c[0], ci_c[1]], p_le_0=p_c, n_periods=len(periods), n_active=len(act),
                B=B, block=BLK_MEAN, pass_=gate_c),
    gate_d=dict(observed_sr=obs_sr, placebo_mean=sum(plac) / BPL, placebo_median=plac[BPL // 2], placebo_p95=p95,
                observed_pct=100 * sum(1 for v in plac if v < obs_sr) / BPL, p_one_sided=p_d, n=BPL, pass_=gate_d),
    no_lookahead=dict(rechecks=len(idxs), mismatches=no_la_bad, pass_=(no_la_bad == 0)),
    diagnostics=dict(mean_weight_spy=mean_w[A], mean_weight_tlt=mean_w[BB],
                      switches_oos=switches_oos, switched_periods=len(act), inactive_periods=len(periods) - len(act),
                      periods_mean_active_diff=mean_diff),
    verdict=verdict,
    promoted=False, variant_queued=False,
)
if ov25:
    out['secondary_2025'] = dict(bars=len(ov25), start=dates[ov25[0]], end=dates[ov25[-1]],
                                  book_net_sr=sr([net[k] for k in ov25]), book_net_cum=cum([net[k] for k in ov25]),
                                  bench_sr=sr(b25_net), bench_cum=cum(b25_net))
with open('research/seed_diag/h194_seed' + str(SEED) + '.json', 'w') as f:
    json.dump(out, f, indent=2, default=str)
print('VERDICT', verdict, dict(a=gate_a, b=gate_b, c=gate_c, d=gate_d))
