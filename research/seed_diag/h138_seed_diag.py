"""H138 - VOLATILITY-MANAGED 60/40 PORTFOLIO (SPY 0.60 / TLT 0.40, monthly scale factor from
20-day realised vol, target 10% annualised), daily, long-only.

Pre-registration: research/h138/PREREG_H138.md (sealed 2026-12-25T07:57Z) BEFORE any
return, Sharpe, drawdown, CI or gate statistic was computed for this arm.

Rule (fixed, zero parameters, no grid):
  data_proof/{SPY,TLT}.csv read exactly like proof_lib.load_symbol
  (OHLC scaled by adjclose/close, close = adjclose, non-positive rows dropped).
  Common date grid D[0..N-1].
  r_a(j)    = open_a(D[j+1]) / open_a(D[j]) - 1        for j = 0..N-2
  r_base(j) = 0.60 * r_SPY(j) + 0.40 * r_TLT(j)
  sigma(i)  = sqrt(252) * sample_std(ddof=1) of { r_base(i-20), ..., r_base(i-1) }   (i >= 20)
  On the LAST grid date of each month (i >= 20):
      s(i) = min(1.0, 0.10 / sigma(i)) ; w_SPY = 0.60 * s(i), w_TLT = 0.40 * s(i) (rest cash)
  Execute at the OPEN of D[i+1]; hold until the next month's first execution date.
  gross(j) = sum_a w_a(j) * r_a(j)
  cost(j)  = 0.0005 * sum_a |w_a(j) - w_a(j-1)|   (weights 0 before first execution)
  net(j)   = gross(j) - cost(j) ; 252 annualisation.

Benchmark C: unmanaged constant 60/40 buy-and-hold over the same OOS bars, one 5 bps entry.
"""
import csv, json, random, datetime as dt, math
from collections import OrderedDict

FEE = 0.0005
ANN = 252.0
VOL_WIN = 20
TARGET_VOL = 0.10
OOS_START = '2018-01-01'
B = 4000
BLK_SR = 20
BLK_MEAN = 20
BPL = 500
import sys as _sys
SEED = int(_sys.argv[1])
MIN_BARS_FOR_VERDICT = 2000
MIN_GROUP_PERIODS = 10
ASSETS = ['SPY', 'TLT']
W = {'SPY': 0.60, 'TLT': 0.40}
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

n_ret = len(grid) - 1
ret = []
for i in range(n_ret):
    ret.append({s: data[s][0][grid[i + 1]] / data[s][0][grid[i]] - 1.0 for s in ASSETS})
base_ret = [sum(W[s] * ret[i][s] for s in ASSETS) for i in range(n_ret)]
print('base returns: %d bars %s..%s' % (len(base_ret), grid[0], grid[-1]))


def sample_std(v):
    n = len(v)
    m = sum(v) / n
    return (sum((x - m) ** 2 for x in v) / (n - 1)) ** 0.5


def sigma_at(i):
    """Annualised trailing 20-day realised vol of the 60/40 base portfolio using bars i-20..i-1."""
    if i < VOL_WIN:
        return None
    return (ANN ** 0.5) * sample_std(base_ret[i - VOL_WIN:i])


# decision dates: last grid date of each month with i >= VOL_WIN and a next grid date
decisions = []
for i in range(VOL_WIN, len(grid) - 1):
    if grid[i + 1][:7] != grid[i][:7]:
        decisions.append(i)
print('decision dates: %d first %s last %s' % (len(decisions), grid[decisions[0]], grid[decisions[-1]]))

w_exec = {}
sig_exec = {}
s_exec = {}
for i in decisions:
    sig = sigma_at(i)
    sc = min(1.0, TARGET_VOL / sig)
    w_exec[i + 1] = {s: W[s] * sc for s in ASSETS}
    sig_exec[i + 1] = sig
    s_exec[i + 1] = sc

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
    rows.append((grid[i], i, w_day[i], ret[i]))

print('panel rows %d %s..%s' % (len(rows), rows[0][0], rows[-1][0]))

net, gross, cost = [], [], []
pw = None
for (d, i, w, r) in rows:
    if pw is None:
        c = FEE * sum(abs(w[s]) for s in ASSETS)
    else:
        c = FEE * sum(abs(w[s] - pw[s]) for s in ASSETS)
    g = sum(w[s] * r[s] for s in ASSETS)
    net.append(g - c)
    gross.append(g)
    cost.append(c)
    pw = w

dates = [x[0] for x in rows]
oos = [k for k in range(len(rows)) if dates[k] >= OOS_START]
is_idx = [k for k in range(len(rows)) if dates[k] < OOS_START]
print('OOS bars %d %s..%s | IS bars %d' % (len(oos), dates[oos[0]], dates[oos[-1]], len(is_idx)))
rebal_oos = [k for k in oos if rows[k][1] in exec_set]
print('OOS rebalance execution dates: %d' % len(rebal_oos))
mean_w = {s: sum(rows[k][2][s] for k in oos) / len(oos) for s in ASSETS}
print('mean OOS weights: ' + ', '.join('%s %.4f' % (s, mean_w[s]) for s in ASSETS))
mean_exposure = sum(sum(rows[k][2][s] for s in ASSETS) for k in oos) / len(oos)
print('mean OOS exposure: %.4f' % mean_exposure)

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
bench_gross = [sum(W[s] * rows[k][3][s] for s in ASSETS) for k in oos]
bench = list(bench_gross)
bench[0] = bench[0] - FEE
vol = (sum((v - sum(oos_net) / len(oos_net)) ** 2 for v in oos_net) / (len(oos_net) - 1)) ** 0.5 * (ANN ** 0.5)
print('BOOK  net SR %.4f cum %.4f%% mdd %.2f%% vol %.2f%% | gross SR %.4f cum %.4f%% | cost %.4f%%'
      % (sr(oos_net), 100 * cum(oos_net), 100 * mdd(oos_net), 100 * vol, sr(oos_gross), 100 * cum(oos_gross), 100 * oos_cost))
print('IS    SR %.4f cum %.2f%%' % (sr(is_net), 100 * cum(is_net)))
print('B&H   unmanaged 60/40 same OOS bars: SR %.4f cum %.4f%%' % (sr(bench), 100 * cum(bench)))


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
print('gate(b) book SR %.4f vs unmanaged 60/40 B&H SR %.4f | diff %.4f CI (%.4f, %.4f) P<=0 %.3f -> %s'
      % (sr(x), sr(bench), diff_pt, ci_b[0], ci_b[1], p_b, 'PASS' if gate_b else 'FAIL'))

# gate (c): forecast content on OOS holding periods: realised vol after a de-risked decision vs realised vol after a full-exposure decision
periods = []
for a_, b_ in zip(rebal_oos[:-1], rebal_oos[1:]):
    ia, ib = rows[a_][1], rows[b_][1]
    if ib <= ia:
        continue
    seg = base_ret[ia:ib]
    if len(seg) < 2:
        continue
    realised = (ANN ** 0.5) * sample_std(seg)
    sc = s_exec[ia]
    periods.append(dict(exec_date=grid[ia], next_date=grid[ib], forecast_vol=sig_exec[ia], scale=sc,
                         derisked=(sc < 1.0), realised_vol=realised, bars=len(seg)))
der = [p for p in periods if p['derisked']]
full = [p for p in periods if not p['derisked']]
print('OOS holding periods: %d | de-risked %d | full %d' % (len(periods), len(der), len(full)))
c_evaluable = len(der) >= MIN_GROUP_PERIODS and len(full) >= MIN_GROUP_PERIODS
if der and full:
    mean_der = sum(p['realised_vol'] for p in der) / len(der)
    mean_full = sum(p['realised_vol'] for p in full) / len(full)
else:
    mean_der = mean_full = float('nan')
diff_c = mean_der - mean_full
print('period realised vol: de-risked %.4f%% (n=%d) | full %.4f%% (n=%d) | diff %.4f%% = %.2f bp'
      % (100 * mean_der, len(der), 100 * mean_full, len(full), 100 * diff_c, 1e4 * diff_c))


def boot_mean_diff(periods_, B_, blk):
    Lv = len(periods_)
    out = []
    for _ in range(B_):
        s = []
        while len(s) < Lv:
            st = rng.randint(0, Lv - 1)
            ln = min(geom(1.0 / blk), Lv - len(s))
            s.extend(periods_[(st + j) % Lv] for j in range(ln))
        s = s[:Lv]
        dv = [p['realised_vol'] for p in s if p['derisked']]
        fv = [p['realised_vol'] for p in s if not p['derisked']]
        if len(dv) == 0 or len(fv) == 0:
            continue
        out.append(sum(dv) / len(dv) - sum(fv) / len(fv))
    return sorted(out)


if c_evaluable:
    bc = boot_mean_diff(periods, B, BLK_MEAN)
    ci_c = (bc[int(0.05 * len(bc))], bc[int(0.95 * len(bc))])
    p_c = sum(1 for v in bc if v <= 0) / len(bc)
    gate_c = ci_c[0] > 0
    print('gate(c) realised vol de-risked - full: diff %.2f bp CI (%.2f, %.2f) bp P<=0 %.3f -> %s'
          % (1e4 * diff_c, 1e4 * ci_c[0], 1e4 * ci_c[1], p_c, 'PASS' if gate_c else 'FAIL'))
else:
    bc = []
    ci_c = (float('nan'), float('nan'))
    p_c = float('nan')
    gate_c = False
    print('gate(c) NOT EVALUABLE (de-risked %d, full %d, need >= %d each) -> FAIL' % (len(der), len(full), MIN_GROUP_PERIODS))

# gate (d): matched-exposure placebo - same rebalance dates, same multiset of scale factors permuted across OOS holding periods
obs_sr = sr(x)
oos_list = list(oos)
scale_seq = [s_exec[rows[k][1]] for k in rebal_oos]
print('OOS scale factors: n=%d mean %.4f min %.4f max %.4f full %d' % (len(scale_seq), sum(scale_seq) / len(scale_seq), min(scale_seq), max(scale_seq), sum(1 for v in scale_seq if v >= 1.0)))
rebal_set = set(rebal_oos)
plac = []
for _ in range(BPL):
    sh = list(scale_seq)
    rng.shuffle(sh)
    sc_map = {}
    cnt = 0
    for k in rebal_oos:
        sc_map[k] = sh[cnt]
        cnt += 1
    w_seq = []
    cur = None
    for k in oos_list:
        if k in rebal_set:
            cur = {s: W[s] * sc_map[k] for s in ASSETS}
        w_seq.append(cur)
    pl = []
    pw = None
    for j, k in enumerate(oos_list):
        w = w_seq[j]
        if pw is None:
            cc = FEE * sum(abs(w[s]) for s in ASSETS)
        else:
            cc = FEE * sum(abs(w[s] - pw[s]) for s in ASSETS)
        r = rows[k][3]
        pl.append(sum(w[s] * r[s] for s in ASSETS) - cc)
        pw = w
    plac.append(sr(pl))
plac.sort()
p95 = plac[int(0.95 * BPL)]
p_d = (1 + sum(1 for v in plac if v >= obs_sr)) / (BPL + 1)
gate_d = obs_sr > p95
print('gate(d) observed SR %.4f vs placebo mean %.4f median %.4f p95 %.4f | pct %.1f p %.4f -> %s'
      % (obs_sr, sum(plac) / BPL, plac[BPL // 2], p95, 100 * sum(1 for v in plac if v < obs_sr) / BPL, p_d,
         'PASS' if gate_d else 'FAIL'))

# --- no-look-ahead structural re-check: re-derive sigma(i) and s(i) at 200 random OOS decision dates from data truncated at that date
chk = random.Random(20261225)
cand = [i for i in decisions if grid[i] >= OOS_START]
idxs = [chk.choice(cand) for _ in range(200)]
no_la_bad = 0
for i in idxs:
    d = grid[i]
    tr = {kk: vv for kk, vv in data['SPY'][0].items() if kk <= d}
    tl = {kk: vv for kk, vv in data['TLT'][0].items() if kk <= d}
    g2 = [kk for kk in grid[:i + 1] if kk in tr and kk in tl]
    if len(g2) < VOL_WIN + 1:
        no_la_bad += 1
        continue
    br = [0.60 * (tr[g2[j + 1]] / tr[g2[j]] - 1.0) + 0.40 * (tl[g2[j + 1]] / tl[g2[j]] - 1.0) for j in range(i - VOL_WIN, i)]
    sig2 = (ANN ** 0.5) * sample_std(br)
    sc2 = min(1.0, TARGET_VOL / sig2)
    if abs(sig2 - sig_exec[i + 1]) > 1e-12 or abs(sc2 - s_exec[i + 1]) > 1e-12:
        no_la_bad += 1
print('no-look-ahead re-checks %d mismatches %d -> %s' % (len(idxs), no_la_bad, 'PASS' if no_la_bad == 0 else 'FAIL'))

# secondary descriptive 2025+ window
ov25 = [k for k in oos if dates[k] >= '2025-01-01']
if ov25:
    print('secondary 2025+ window: %d bars %s..%s book net SR %.4f cum %.2f%% vs bench SR %.4f cum %.2f%%'
          % (len(ov25), dates[ov25[0]], dates[ov25[-1]], sr([net[k] for k in ov25]), 100 * cum([net[k] for k in ov25]),
             sr([sum(W[s] * rows[k][3][s] for s in ASSETS) for k in ov25]), 100 * cum([sum(W[s] * rows[k][3][s] for s in ASSETS) for k in ov25])))

mean_w = {s: sum(rows[k][2][s] for k in oos) / len(oos) for s in ASSETS}

verdict = 'PASS' if (gate_a and gate_b and gate_c and gate_d) else 'FAIL'
if not powered:
    verdict = 'UNDERPOWERED'

out = dict(
    trial=138, h='H138', name='vol_managed_60_40_spy_tlt_target10_monthly_daily_long_only',
    run_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
    prereg='research/h138/PREREG_H138.md (sealed 2026-12-25T07:57Z)',
    prereg_sha256='3cf1f0ee5baa679bbe38d295da7a5dfca89cab977f85c31b86fe67793d93b7b2',
    rule='r_base(j)=0.60*r_SPY(j)+0.40*r_TLT(j) where r_a(j)=open_a(D[j+1])/open_a(D[j])-1; sigma(i)=sqrt(252)*sample_std(r_base(i-20..i-1)); s(i)=min(1,0.10/sigma(i)); w_SPY=0.60*s(i), w_TLT=0.40*s(i) (rest cash), decided on last grid date of each month, execute next open, hold to next month first execution date; 5 bps/side on sum|change in weight|; 252 ann; OOS on or after 2018-01-01; benchmark unmanaged 60/40 B&H one 5 bps entry',
    data='data_proof/{SPY,TLT}.csv via proof_lib.load_symbol semantics (adjclose scaled OHLC); common grid 6,133 bars 2002-07-30..2026-12-11',
    panel_rows=len(rows), panel_start=dates[0], panel_end=dates[-1],
    oos_bars=len(oos), oos_start=dates[oos[0]], oos_end=dates[oos[-1]], is_bars=len(is_idx),
    min_bars_for_verdict=MIN_BARS_FOR_VERDICT, powered=powered,
    oos_rebalances=len(rebal_oos), holding_periods=len(periods),
    mean_exposure_oos=mean_exposure,
    mean_weights_oos=mean_w,
    book_net=dict(sr=sr(oos_net), cum=cum(oos_net), mdd=mdd(oos_net), vol_ann=100 * vol, cost_pct=100 * oos_cost),
    book_gross=dict(sr=sr(oos_gross), cum=cum(oos_gross)),
    in_sample=dict(sr=sr(is_net), cum=cum(is_net), bars=len(is_idx)),
    bench_6040=dict(sr=sr(bench), cum=cum(bench), gross_sr=sr(bench_gross), gross_cum=cum(bench_gross), entry_cost_bps=1e4 * FEE),
    bench_ew_basket=dict(sr=sr(bench), cum=cum(bench), gross_sr=sr(bench_gross), gross_cum=cum(bench_gross), entry_cost_bps=1e4 * FEE),
    gate_a=dict(sr=sr(x), ci90=[ci_a[0], ci_a[1]], p_sr_le_0=p_a, B=B, block=BLK_SR, pass_=gate_a),
    gate_b=dict(sr_diff=diff_pt, ci90=[ci_b[0], ci_b[1]], p_le_0=p_b, book_sr=sr(x), bench_sr=sr(bench), B=B, block=BLK_SR, pass_=gate_b),
    gate_c=dict(mean_derisked_vol=mean_der, mean_full_vol=mean_full, diff_bp=1e4 * diff_c,
                ci90_bp=[1e4 * ci_c[0], 1e4 * ci_c[1]], p_le_0=p_c,
                n_periods=len(periods), n_derisked=len(der), n_full=len(full),
                evaluable=c_evaluable, B=B, block=BLK_MEAN, pass_=gate_c),
    gate_d=dict(observed_sr=obs_sr, placebo_mean=sum(plac) / BPL, placebo_median=plac[BPL // 2], placebo_p95=p95,
                observed_pct=100 * sum(1 for v in plac if v < obs_sr) / BPL, p_one_sided=p_d, n=BPL, pass_=gate_d),
    no_lookahead=dict(rechecks=len(idxs), mismatches=no_la_bad, pass_=(no_la_bad == 0)),
    diagnostics=dict(mean_weight_spy=mean_w['SPY'], mean_weight_tlt=mean_w['TLT'],
                      mean_scale=sum(p['scale'] for p in periods) / len(periods),
                      min_scale=min(p['scale'] for p in periods), max_scale=max(p['scale'] for p in periods),
                      periods_derisked=len(der), periods_full=len(full),
                      periods_mean_scale_derisked=sum(p['scale'] for p in der) / len(der) if der else float('nan'),
                      periods_mean_derisked_vol=mean_der, periods_mean_full_vol=mean_full,
                      periods_derisked_vol_up=sum(1 for p in der for _ in [0]),
                      up_hit=sum(1 for p in periods if p['realised_vol'] > TARGET_VOL) / len(periods)),
    verdict=verdict,
    promoted=False, variant_queued=False,
)
if ov25:
    out['secondary_2025'] = dict(bars=len(ov25), start=dates[ov25[0]], end=dates[ov25[-1]],
                                  book_net_sr=sr([net[k] for k in ov25]), book_net_cum=cum([net[k] for k in ov25]),
                                  bench_sr=sr([sum(W[s] * rows[k][3][s] for s in ASSETS) for k in ov25]),
                                  bench_cum=cum([sum(W[s] * rows[k][3][s] for s in ASSETS) for k in ov25]))
with open('research/seed_diag/h138_seed' + str(SEED) + '.json', 'w') as f:
    json.dump(out, f, indent=2, default=str)
print('VERDICT', verdict, dict(a=gate_a, b=gate_b, c=gate_c, d=gate_d))
