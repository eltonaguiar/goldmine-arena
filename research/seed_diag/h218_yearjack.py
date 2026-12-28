"""H218 - CRYPTO CROSS-SECTIONAL MOMENTUM TILT, 4 COINS, FULLY INVESTED
(top coin 3/8, bottom 1/8, other two 1/4 each of BTC/ETH/ADA/SOL by 28-day return, weekly).

Pre-registration: research/h218/PREREG_H218.md (sealed 2026-12-26T05:03Z,
sha256 d5299a52ea3f1c35ea764e725493c368c6a4d2f0d29b0bf5f85266db13c704e1) BEFORE any
return, Sharpe, drawdown, CI or gate statistic was computed for this arm.
"""
import bisect, csv, json, math, random, datetime as dt
from operator import mul

FEE = 0.0005
ANN = 365.0
LB = 28
COINS = ['ADA', 'BTC', 'ETH', 'SOL']
OOS_START = '2018-01-01'
B = 4000
BLK_SR = 20
BLK_MEAN = 20
BPL = 500
SEED = 20261226
MIN_BARS_FOR_VERDICT = 2000
TRIAL = 217
PREREG_SHA = 'd5299a52ea3f1c35ea764e725493c368c6a4d2f0d29b0bf5f85266db13c704e1'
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
            op[row[0]] = o * (a / c)
            cl[row[0]] = a
    return op, cl


raw = {c: load_symbol(c + '-USD') for c in COINS}
cal = sorted(set.intersection(*[set(raw[c][1]) for c in COINS]))
N = len(cal)
print('coins loaded: %d | common grid %d bars %s..%s' % (len(COINS), N, cal[0], cal[-1]))
opens = {c: [raw[c][0][d] for d in cal] for c in COINS}
closes = {c: [raw[c][1][d] for d in cal] for c in COINS}
ORDER = {c: k for k, c in enumerate(COINS)}


def week_key(d):
    y, w, _ = dt.date.fromisoformat(d).isocalendar()
    return (y, w)


decisions = [i for i in range(LB, N - 1) if week_key(cal[i + 1]) != week_key(cal[i])]
print('decision dates: %d first %s last %s' % (len(decisions), cal[decisions[0]], cal[decisions[-1]]))

w_exec, sel_exec = {}, {}
for i in decisions:
    ranked = sorted(COINS, key=lambda c: (-(closes[c][i] / closes[c][i - LB] - 1.0), ORDER[c]))
    sel_exec[i + 1] = (ranked[0], ranked[-1])
    w_exec[i + 1] = {ranked[0]: 0.375, ranked[1]: 0.25, ranked[2]: 0.25, ranked[3]: 0.125}

r_all = {c: [opens[c][j + 1] / opens[c][j] - 1.0 for j in range(N - 1)] for c in COINS}
rows = []
w_cur, w_prev = None, None
for j in range(N - 1):
    if j in w_exec:
        w_cur = w_exec[j]
    if w_cur is None:
        continue
    if w_prev is None:
        cc = FEE * sum(abs(v) for v in w_cur.values())
    else:
        ks = set(w_cur) | set(w_prev)
        cc = FEE * sum(abs(w_cur.get(c, 0.0) - w_prev.get(c, 0.0)) for c in ks)
    g = sum(w * r_all[c][j] for c, w in w_cur.items())
    rows.append((cal[j], j, dict(w_cur), g - cc, g, cc))
    w_prev = w_cur
print('panel rows: %d %s..%s' % (len(rows), rows[0][0], rows[-1][0]))

dates = [r[0] for r in rows]
net = [r[3] for r in rows]
gross = [r[4] for r in rows]
import sys as _sys
_drop = _sys.argv[1] if len(_sys.argv) > 1 else ''
oos = [k for k in range(len(rows)) if dates[k] >= OOS_START and dates[k][:4] != _drop]
is_idx = [k for k in range(len(rows)) if dates[k] < OOS_START]
print('OOS bars %d %s..%s | IS bars %d' % (len(oos), dates[oos[0]], dates[oos[-1]], len(is_idx)))
powered = len(oos) >= MIN_BARS_FOR_VERDICT
print('powered (>=%d OOS bars): %s' % (MIN_BARS_FOR_VERDICT, powered))

bench = []
for k in oos:
    j = rows[k][1]
    bench.append(sum(r_all[c][j] for c in COINS) / len(COINS))
bench[0] -= FEE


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
oos_cost = sum(rows[k][5] for k in oos)
is_net = [net[k] for k in is_idx]
vol = (sum((v - sum(oos_net) / len(oos_net)) ** 2 for v in oos_net) / (len(oos_net) - 1)) ** 0.5 * (ANN ** 0.5)
print('BOOK  net SR %.4f cum %.4f%% mdd %.2f%% vol %.2f%% | gross SR %.4f cum %.4f%% | cost %.4f%%'
      % (sr(oos_net), 100 * cum(oos_net), 100 * mdd(oos_net), 100 * vol, sr(oos_gross), 100 * cum(oos_gross), 100 * oos_cost))
print('IS    SR %s cum %.2f%% (bars %d)' % (('%+.4f' % sr(is_net)) if is_idx else 'n/a', 100 * cum(is_net) if is_idx else 0.0, len(is_idx)))
print('B&H   EW 4-coin same OOS bars: SR %.4f cum %.4f%%' % (sr(bench), 100 * cum(bench)))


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

rebal_oos = [k for k in oos if rows[k][1] in w_exec]
periods = []
for a_, b_ in zip(rebal_oos[:-1], rebal_oos[1:]):
    ia, ib = rows[a_][1], rows[b_][1]
    if ib <= ia:
        continue
    lp, sp = sel_exec[ia]
    rl = opens[lp][ib] / opens[lp][ia] - 1.0
    rs = opens[sp][ib] / opens[sp][ia] - 1.0
    periods.append(dict(diff=rl - rs, ret_long=rl, ret_short=rs))
mean_diff = sum(p['diff'] for p in periods) / len(periods)
mean_l = sum(p['ret_long'] for p in periods) / len(periods)
mean_s = sum(p['ret_short'] for p in periods) / len(periods)
bc = []
Lp = len(periods)
for _ in range(B):
    s = []
    while len(s) < Lp:
        st = rng.randint(0, Lp - 1)
        ln = min(geom(1.0 / BLK_MEAN), Lp - len(s))
        s.extend(periods[(st + j) % Lp] for j in range(ln))
    s = s[:Lp]
    bc.append(sum(p['diff'] for p in s) / len(s))
bc.sort()
ci_c = (bc[int(0.05 * len(bc))], bc[int(0.95 * len(bc))])
p_c = sum(1 for v in bc if v <= 0) / len(bc)
gate_c = ci_c[0] > 0
print('gate(c) long-minus-short %.4f%% CI (%.4f%%, %.4f%%) p %.4f (n=%d; long %.4f%% vs short %.4f%%) -> %s'
      % (100 * mean_diff, 100 * ci_c[0], 100 * ci_c[1], p_c, len(periods), 100 * mean_l, 100 * mean_s, 'PASS' if gate_c else 'FAIL'))

obs_sr = sr(x)
Rj = {rows[k][1]: [r_all[c][rows[k][1]] for c in COINS] for k in oos}
ci_ = {c: k for k, c in enumerate(COINS)}
pick_rng = random.Random(SEED)
WMULT = [0.375, 0.25, 0.25, 0.125]
plac = []
for _ in range(BPL):
    wmap = {}
    for e in sorted(w_exec):
        order = pick_rng.sample(COINS, 4)
        vec = [0.0] * len(COINS)
        for c, wv in zip(order, WMULT):
            vec[ci_[c]] = wv
        wmap[e] = vec
    pw2, cur_w = None, None
    pl = []
    for k in oos:
        j = rows[k][1]
        if j in wmap:
            cur_w = wmap[j]
        if cur_w is None:
            pl.append(0.0)
            continue
        if pw2 is None:
            cc = FEE * sum(abs(v) for v in cur_w)
        else:
            cc = FEE * sum(abs(u - v) for u, v in zip(cur_w, pw2))
        pl.append(sum(map(mul, cur_w, Rj[j])) - cc)
        pw2 = cur_w
    plac.append(sr(pl))
plac.sort()
p95 = plac[int(0.95 * BPL)]
p_d = (1 + sum(1 for v in plac if v >= obs_sr)) / (BPL + 1)
gate_d = obs_sr > p95
print('gate(d) observed SR %.4f vs placebo mean %.4f median %.4f p95 %.4f (%.1f pct) p %.4f -> %s'
      % (obs_sr, sum(plac) / BPL, plac[BPL // 2], p95, 100 * sum(1 for v in plac if v < obs_sr) / BPL, p_d, 'PASS' if gate_d else 'FAIL'))

chk_rng = random.Random(20261226)
idxs = sorted(chk_rng.sample(decisions, min(200, len(decisions))))
no_la_bad = 0
raw_dates = {c: sorted(raw[c][1]) for c in COINS}
for i in idxs:
    moms = {}
    for c in COINS:
        ds = raw_dates[c]
        qn = bisect.bisect_right(ds, cal[i]) - 1
        ql = bisect.bisect_right(ds, cal[i - LB]) - 1
        moms[c] = raw[c][1][ds[qn]] / raw[c][1][ds[ql]] - 1.0
    rk = sorted(COINS, key=lambda c: (-moms[c], ORDER[c]))
    if (rk[0], rk[-1]) != sel_exec[i + 1]:
        no_la_bad += 1
print('no-look-ahead re-checks %d mismatches %d -> %s' % (len(idxs), no_la_bad, 'PASS' if no_la_bad == 0 else 'FAIL'))

ov25 = [k for k in oos if dates[k] >= '2025-01-01']
b25 = []
for k in ov25:
    j = rows[k][1]
    b25.append(sum(r_all[c][j] for c in COINS) / len(COINS))
if ov25:
    b25[0] -= FEE
    print('secondary 2025+ window: %d bars %s..%s book net SR %.4f cum %.2f%% vs bench SR %.4f cum %.2f%%'
          % (len(ov25), dates[ov25[0]], dates[ov25[-1]], sr([net[k] for k in ov25]), 100 * cum([net[k] for k in ov25]), sr(b25), 100 * cum(b25)))

verdict = 'PASS' if (gate_a and gate_b and gate_c and gate_d) else 'FAIL'
if not powered:
    verdict = 'UNDERPOWERED'

count_top = {c: 0 for c in COINS}
count_bot = {c: 0 for c in COINS}
for e in sel_exec:
    count_top[sel_exec[e][0]] += 1
    count_bot[sel_exec[e][1]] += 1
switches = sum(1 for a_, b_ in zip(rebal_oos[:-1], rebal_oos[1:]) if sel_exec[rows[a_][1]] != sel_exec[rows[b_][1]])

out = dict(
    trial=TRIAL, h='H218', name='crypto_xs_momentum_tilt_4_weekly', family='CRYPTO:xs-momentum-tilt-4',
    run_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
    prereg='research/h218/PREREG_H218.md (sealed 2026-12-26T05:03Z)', prereg_sha256=PREREG_SHA,
    label_note='H217 is taken by CRYPTO:xs-lowvol (renumbered from H191); this trial is H218 at counter 217.',
    rule='mom_s(i)=close_s(D[i])/close_s(D[i-28])-1 on the common grid; at last common date of each ISO week i>=28 rank DESCENDING (ties by ticker), top 3/8, bottom 1/8, other two 1/4; next-open execution; 5 bps/side; 365 ann; OOS >= 2018-01-01; benchmark EW 4-coin daily rebalanced one 5 bps entry',
    data='data_proof/{BTC,ETH,ADA,SOL}-USD.csv via proof_lib semantics, common grid %d bars %s..%s' % (N, cal[0], cal[-1]),
    panel_rows=len(rows), panel_start=dates[0], panel_end=dates[-1],
    oos_bars=len(oos), oos_start=dates[oos[0]], oos_end=dates[oos[-1]], is_bars=len(is_idx),
    min_bars_for_verdict=MIN_BARS_FOR_VERDICT, powered=powered,
    decisions=len(decisions), oos_rebalances=len(rebal_oos), holding_periods=len(periods),
    book_net=dict(sr=sr(oos_net), cum=cum(oos_net), mdd=mdd(oos_net), vol_ann=100 * vol, cost_pct=100 * oos_cost),
    book_gross=dict(sr=sr(oos_gross), cum=cum(oos_gross)),
    in_sample=dict(sr=sr(is_net) if is_idx else None, cum=cum(is_net) if is_idx else 0.0, bars=len(is_idx)),
    bench_ew_buyhold=dict(sr=sr(bench), cum=cum(bench), entry_cost_bps=1e4 * FEE),
    gate_a=dict(sr=sr(x), ci90=[ci_a[0], ci_a[1]], p_sr_le_0=p_a, B=B, block=BLK_SR, seed=SEED, pass_=gate_a),
    gate_b=dict(sr_diff=diff_pt, ci90=[ci_b[0], ci_b[1]], p_le_0=p_b, book_sr=sr(x), bench_sr=sr(bench), B=B, block=BLK_SR, seed=SEED, pass_=gate_b),
    gate_c=dict(mean_active_diff=mean_diff, ci90=[ci_c[0], ci_c[1]], p_le_0=p_c, n_periods=len(periods), mean_long=mean_l, mean_short=mean_s, B=B, block=BLK_MEAN, seed=SEED, pass_=gate_c),
    gate_d=dict(observed_sr=obs_sr, placebo_mean=sum(plac) / BPL, placebo_median=plac[BPL // 2], placebo_p95=p95, observed_pct=100 * sum(1 for v in plac if v < obs_sr) / BPL, p_one_sided=p_d, n=BPL, seed=SEED, pass_=gate_d),
    no_lookahead=dict(rechecks=len(idxs), mismatches=no_la_bad, pass_=(no_la_bad == 0)),
    diagnostics=dict(switches_oos=switches, times_top=count_top, times_bottom=count_bot),
    verdict=verdict, gates_passed=sum([gate_a, gate_b, gate_c, gate_d]), promoted=False, variant_queued=False,
)
if ov25:
    out['secondary_2025'] = dict(bars=len(ov25), start=dates[ov25[0]], end=dates[ov25[-1]], book_net_sr=sr([net[k] for k in ov25]), book_net_cum=cum([net[k] for k in ov25]), bench_sr=sr(b25), bench_cum=cum(b25))
with open('research/seed_diag/h218_yearjack_%s.json' % (_drop or 'all'), 'w') as f:
    json.dump(out, f, indent=1)
print('VERDICT', verdict, dict(a=gate_a, b=gate_b, c=gate_c, d=gate_d))
print('wrote research/h218/h218_results.json')
