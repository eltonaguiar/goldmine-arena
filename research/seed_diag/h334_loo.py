"""H334 - CRYPTO CROSS-SECTIONAL AMIHUD-MOMENTUM COMBO TILT, 8 COINS, FULLY INVESTED (2 lowest (Amihud rank + 20-bar momentum rank) at 2/8, 2 highest at 0, rest 1/8, weekly, long-only, gross 1.0, zero parameters).

Pre-registration: research/h334/PREREG_H334.md (sealed 2026-12-28T20:08Z,
sha256 9b373db526d6c31569a56f1e3f8854c9cada0d955dcccdeb96e51636bbbb2994) BEFORE any
return, Sharpe, drawdown, CI or gate statistic was computed for this arm.

Rule (fixed, zero parameters, no grid):
  data_proof/{BTC,ETH,SOL,ADA,DOGE,XRP,LTC,BCH}-USD.csv, proof_lib.load_symbol semantics
  (adjclose-scaled) plus the raw volume column. Common grid D = intersection.
  amihud_s(i) = mean over 60 bars ending i of |r_s(t)| / (volume_s(t)*close_s(t)/1e6)
                (a bar with zero dollar volume contributes 0; 0 if all 60 are 0)
  sc_s(i) = close_s(D[i]) / close_s(D[i-20]) - 1
  At the last common date of each ISO week (i >= 60):
      rank_amihud = rank by amihud DESCENDING (0 = most illiquid, ties by ticker)
      rank_sc     = rank by sc DESCENDING (0 = strongest momentum, ties by ticker)
      comb = rank_amihud + rank_sc (lower = more illiquid AND stronger momentum)
      rank ASCENDING by comb (ties by ticker); base 1/8 each;
      the 2 LOWEST -> 2/8 ; the 2 HIGHEST -> 0 (fully invested, gross 1.0)
  Execute at the open of D[i+1]; hold to the next week's first execution date.
  r_s(j) = open_s(D[j+1]) / open_s(D[j]) - 1 ; gross(j) = sum_s w_s(j) r_s(j)
  cost(j) = 0.0005 * sum_s |w_s(j) - w_s(j-1)| ; net = gross - cost ; 365 ann.
  Benchmark B: EW 1/8 daily rebalanced, one 5 bps entry.
  OOS >= 2018-01-01 (grid starts 2020-04-10). UNDERPOWERED if < 2,000 OOS bars.
"""
import bisect, csv, json, math, random, datetime as dt
from collections import OrderedDict

import sys as _sys
FEE = float(_sys.argv[1]) / 1e4
_DROP = _sys.argv[2] if len(_sys.argv) > 2 else ''
ANN = 365.0
WIN = 60
LOOK = 20
LEG = 2
_DROP_COIN = __import__('os').environ.get('DROP_COIN', '')
OOS_START = '2018-01-01'
B = 4000
BLK_SR = 20
BLK_MEAN = 20
BPL = 500
SEED = 20261228
SEED_PLACEBO = 20261236
SEED_NOLA = 20261236
MIN_BARS_FOR_VERDICT = 2000
TRIAL = 333
ASSETS = [s for s in ['BTC', 'ETH', 'SOL', 'ADA', 'DOGE', 'XRP', 'LTC', 'BCH'] if s != _DROP_COIN]
NA = len(ASSETS)
PREREG_SHA = '9b373db526d6c31569a56f1e3f8854c9cada0d955dcccdeb96e51636bbbb2994'
rng = random.Random(SEED)


def load_symbol(sym):
    op, cl, vo = OrderedDict(), OrderedDict(), OrderedDict()
    with open('data_proof/%s-USD.csv' % sym, newline='') as f:
        rd = csv.reader(f)
        hdr = next(rd)
        i_o, i_c, i_a = hdr.index('open'), hdr.index('close'), hdr.index('adjclose')
        i_v = hdr.index('volume') if 'volume' in hdr else None
        for row in rd:
            if not row or not row[0]:
                continue
            try:
                o = float(row[i_o]); c = float(row[i_c]); a = float(row[i_a])
                v = float(row[i_v]) if i_v is not None else 0.0
            except (ValueError, IndexError):
                continue
            if not (o > 0 and c > 0 and a > 0):
                continue
            f = a / c if c > 0 else 1.0
            op[row[0]] = o * f
            cl[row[0]] = a
            vo[row[0]] = v if v == v and v > 0 else 0.0
    return op, cl, vo


data = {}
for s in ASSETS:
    data[s] = load_symbol(s)
    ds = sorted(data[s][1].keys())
    print('  %s: %d bars %s..%s | volume bars %d' % (s, len(ds), ds[0], ds[-1], sum(1 for k in data[s][2] if data[s][2][k] > 0)))

grid = sorted(set.intersection(*[set(data[s][1].keys()) for s in ASSETS]))
grid = [d for d in grid if all(d in data[s][0] for s in ASSETS)]
print('common grid: %d bars %s..%s' % (len(grid), grid[0], grid[-1]))

closes = {s: [data[s][1][d] for d in grid] for s in ASSETS}
opens = {s: [data[s][0][d] for d in grid] for s in ASSETS}
vols = {s: [data[s][2].get(d, 0.0) for d in grid] for s in ASSETS}
N = len(grid)
rc = {s: [0.0] + [abs(closes[s][t] / closes[s][t - 1] - 1.0) for t in range(1, N)] for s in ASSETS}


def amihud_at(i, s):
    tot = 0.0
    for t in range(i - WIN + 1, i + 1):
        dv = vols[s][t] * closes[s][t] / 1e6
        if dv > 0:
            tot += rc[s][t] / dv
    return tot / WIN


def week_key(d):
    y, w, _ = dt.date.fromisoformat(d).isocalendar()
    return (y, w)


decisions = [i for i in range(WIN, N - 1) if week_key(grid[i + 1]) != week_key(grid[i])]
print('decision dates: %d first %s last %s' % (len(decisions), grid[decisions[0]], grid[decisions[-1]]))

w_exec, up_exec, down_exec = {}, {}, {}
for i in decisions:
    am = {s: amihud_at(i, s) for s in ASSETS}
    sc = {s: closes[s][i] / closes[s][i - LOOK] - 1.0 for s in ASSETS}
    ra = {s: r for r, s in enumerate(sorted(ASSETS, key=lambda s: (-am[s], s)))}
    rs = {s: r for r, s in enumerate(sorted(ASSETS, key=lambda s: (-sc[s], s)))}
    comb = {s: ra[s] + rs[s] for s in ASSETS}
    by = sorted(ASSETS, key=lambda s: (comb[s], s))
    low = by[:LEG]
    high = by[-LEG:]
    w = {s: 1.0 / NA for s in ASSETS}
    for s in low:
        w[s] = 2.0 / NA
    for s in high:
        w[s] = 0.0
    assert abs(sum(w.values()) - 1.0) < 1e-12
    w_exec[i + 1] = w
    up_exec[i + 1] = low
    down_exec[i + 1] = high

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
    r = {s: opens[s][i + 1] / opens[s][i] - 1.0 for s in ASSETS}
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
oos = [k for k in range(len(rows)) if dates[k] >= OOS_START and dates[k][:4] != _DROP]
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
    rh = sum(opens[s][ib] / opens[s][ia] - 1.0 for s in up_exec[ia]) / LEG
    rl = sum(opens[s][ib] / opens[s][ia] - 1.0 for s in down_exec[ia]) / LEG
    periods.append(dict(diff=rh - rl, ret_hi=rh, ret_lo=rl))
mean_diff = sum(p['diff'] for p in periods) / len(periods)
print('OOS holding periods: %d | mean low-comb (tilted up) %.4f%% | mean high-comb (tilted down) %.4f%% | low-minus-high %.4f%%'
      % (len(periods), 100 * sum(p['ret_hi'] for p in periods) / len(periods),
         100 * sum(p['ret_lo'] for p in periods) / len(periods), 100 * mean_diff))


def boot_diff(periods, B_):
    Lp = len(periods); out = []
    for _ in range(B_):
        s = []
        while len(s) < Lp:
            st = rng.randint(0, Lp - 1)
            ln = min(geom(1.0 / BLK_MEAN), Lp - len(s))
            s.extend(periods[(st + j) % Lp] for j in range(ln))
        s = s[:Lp]
        out.append(sum(p['diff'] for p in s) / len(s))
    return sorted(out)


bc = boot_diff(periods, B)
ci_c = (bc[int(0.05 * len(bc))], bc[int(0.95 * len(bc))])
p_c = sum(1 for v in bc if v <= 0) / len(bc)
gate_c = ci_c[0] > 0
print('gate(c) low-comb minus high-comb: %.2f bp CI (%.2f, %.2f) bp P<=0 %.5f -> %s'
      % (1e4 * mean_diff, 1e4 * ci_c[0], 1e4 * ci_c[1], p_c, 'PASS' if gate_c else 'FAIL'))

obs_sr = sr(x)
pick_rng = random.Random(SEED_PLACEBO)
plac = []
for _ in range(BPL):
    wmap = {}
    for e in sorted(exec_set):
        vals = [2.0 / NA] * LEG + [1.0 / NA] * (NA - 2 * LEG) + [0.0] * LEG
        pick_rng.shuffle(vals)
        wmap[e] = {s: v for s, v in zip(ASSETS, vals)}
    pl = []
    pw2 = None
    cur_w = None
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

chk = random.Random(SEED_NOLA)
idxs = [chk.choice(decisions) for _ in range(200)]
coin_dates = {s: sorted(data[s][1]) for s in ASSETS}
coin_vol = {s: data[s][2] for s in ASSETS}
no_la_bad = 0
for i in idxs:
    ok = True
    am2, sc2 = {}, {}
    for s in ASSETS:
        ds = coin_dates[s]
        q = bisect.bisect_right(ds, grid[i]) - 1
        if q < max(WIN, LOOK):
            ok = False
            break
        tot = 0.0
        for k in range(WIN):
            t = q - k
            r2 = abs(data[s][1][ds[t]] / data[s][1][ds[t - 1]] - 1.0)
            dv = coin_vol[s].get(ds[t], 0.0) * data[s][1][ds[t]] / 1e6
            if dv > 0:
                tot += r2 / dv
        am2[s] = tot / WIN
        sc2[s] = data[s][1][ds[q]] / data[s][1][ds[q - LOOK]] - 1.0
    if not ok:
        no_la_bad += 1
        continue
    ra = {s: r for r, s in enumerate(sorted(ASSETS, key=lambda s: (-am2[s], s)))}
    rs = {s: r for r, s in enumerate(sorted(ASSETS, key=lambda s: (-sc2[s], s)))}
    by = sorted(ASSETS, key=lambda s: (ra[s] + rs[s], s))
    if by[:LEG] != up_exec[i + 1] or by[-LEG:] != down_exec[i + 1]:
        no_la_bad += 1
print('no-look-ahead re-checks %d mismatches %d -> %s' % (len(idxs), no_la_bad, 'PASS' if no_la_bad == 0 else 'FAIL'))

ov25 = [k for k in oos if dates[k] >= '2025-01-01']
b25 = [bench[k - oos[0]] for k in ov25 if 0 <= k - oos[0] < len(bench)]  # guard: a dropped year breaks the offset
if ov25:
    print('secondary 2025+ window: %d bars %s..%s book net SR %.4f cum %.2f%% vs bench SR %.4f cum %.2f%%'
          % (len(ov25), dates[ov25[0]], dates[ov25[-1]], sr([net[k] for k in ov25]), 100 * cum([net[k] for k in ov25]), sr(b25), 100 * cum(b25)))

verdict = 'PASS' if (gate_a and gate_b and gate_c and gate_d) else 'FAIL'
if not powered:
    verdict = 'UNDERPOWERED'

out = dict(
    trial=TRIAL, h='H334', name='crypto_xs_amihud_mom_combo_8_weekly_daily_long_only',
    run_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
    prereg='research/h334/PREREG_H334.md (sealed 2026-12-28T20:08Z)',
    prereg_sha256=PREREG_SHA,
    rule='amihud_s(i)=mean over 60 bars ending i of |r|/(volume*close/1e6) (0 if dollar volume 0); sc_s(i)=close_s(D[i])/close_s(D[i-20])-1; week-end (i>=60): rank_amihud by amihud DESC and rank_sc by sc DESC (ties by ticker), comb=rank_amihud+rank_sc, rank ASC by comb (ties by ticker), base 1/8, 2 lowest -> 2/8, 2 highest -> 0, fully invested gross 1.0; execute next open, hold to next week first execution; 5 bps/side on sum|dw|; 365 ann; OOS >= 2018-01-01; benchmark EW-8 daily rebalanced one 5 bps entry',
    data='data_proof/{BTC,ETH,SOL,ADA,DOGE,XRP,LTC,BCH}-USD.csv via proof_lib.load_symbol semantics plus raw volume; common grid %d bars %s..%s' % (N, grid[0], grid[-1]),
    panel_rows=len(rows), panel_start=dates[0], panel_end=dates[-1],
    oos_bars=len(oos), oos_start=dates[oos[0]], oos_end=dates[oos[-1]], is_bars=len(is_idx),
    min_bars_for_verdict=MIN_BARS_FOR_VERDICT, powered=powered,
    oos_rebalances=len(rebal_oos), holding_periods=len(periods),
    book_net=dict(sr=sr(oos_net), cum=cum(oos_net), mdd=mdd(oos_net), vol_ann=100 * vol, cost_pct=100 * oos_cost),
    book_gross=dict(sr=sr(oos_gross), cum=cum(oos_gross)),
    in_sample=dict(sr=sr(is_net), cum=cum(is_net), bars=len(is_idx)),
    bench_ew_basket=dict(sr=sr(bench), cum=cum(bench), entry_cost_bps=1e4 * FEE),
    gate_a=dict(sr=sr(x), ci90=[ci_a[0], ci_a[1]], p_sr_le_0=p_a, B=B, block=BLK_SR, pass_=gate_a),
    gate_b=dict(sr_diff=diff_pt, ci90=[ci_b[0], ci_b[1]], p_le_0=p_b, book_sr=sr(x), bench_sr=sr(bench), B=B, block=BLK_SR, pass_=gate_b),
    gate_c=dict(mean_hi_minus_lo=mean_diff, ci90=[ci_c[0], ci_c[1]], p_le_0=p_c, n_periods=len(periods), B=B, block=BLK_MEAN, pass_=gate_c),
    gate_d=dict(observed_sr=obs_sr, placebo_mean=sum(plac) / BPL, placebo_median=plac[BPL // 2], placebo_p95=p95,
                observed_pct=100 * sum(1 for v in plac if v < obs_sr) / BPL, p_one_sided=p_d, n=BPL, pass_=gate_d),
    no_lookahead=dict(rechecks=len(idxs), mismatches=no_la_bad, pass_=(no_la_bad == 0)),
    diagnostics=dict(periods_mean_hi=sum(p['ret_hi'] for p in periods) / len(periods),
                      periods_mean_lo=sum(p['ret_lo'] for p in periods) / len(periods)),
    verdict=verdict,
    promoted=False, variant_queued=False,
)
if ov25:
    out['secondary_2025'] = dict(bars=len(ov25), start=dates[ov25[0]], end=dates[ov25[-1]],
                                  book_net_sr=sr([net[k] for k in ov25]), book_net_cum=cum([net[k] for k in ov25]),
                                  bench_sr=sr(b25), bench_cum=cum(b25))
with open('research/seed_diag/h334_loo' + ('_' + _DROP_COIN if _DROP_COIN else '') + '.json', 'w') as f:
    json.dump(out, f, indent=2, default=str)
print('VERDICT', verdict, dict(a=gate_a, b=gate_b, c=gate_c, d=gate_d))
