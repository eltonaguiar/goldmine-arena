#!/usr/bin/env python3
"""Non-trial re-read: H226 wide-roster minimum-variance book on the PIT S&P 500 universe.
Spec sealed first: research/pit_probe/PRE_SPEC_h226_pit.md
sha256 3ae6bf2558a57ffdb0aee8acabc3b5356526c4b9b86421584448dad8d4b98fcb.
Paper research only."""
import bisect, csv, json, math, os, random, sys, time
import numpy as np

FEE = 0.0005; ANN = 252.0; LB = 60; CAP = 0.05; SHRINK = 0.5
OOS_START = '2018-01-01'; B = 4000; BLK_SR = 20; BPL = 500
SEED = 20261226; SEED_PLACEBO = 20261225; MIN_BARS = 2000


def load_raw(dirpath, use_adj=False, start=None, end=None):
    raw = {}
    files = sorted(f for f in os.listdir(dirpath) if f.endswith('.csv'))
    for f in files:
        sym = f[:-4]
        op, cl = {}, {}
        with open(os.path.join(dirpath, f), newline='') as fh:
            rd = csv.reader(fh)
            hdr = next(rd)
            try:
                i_d, i_o, i_c = hdr.index('date'), hdr.index('open'), hdr.index('close')
            except ValueError:
                continue
            i_a = hdr.index('adjclose') if 'adjclose' in hdr else None
            for row in rd:
                if not row or not row[i_d]:
                    continue
                d = row[i_d].strip()
                if start and d < start:
                    continue
                if end and d > end:
                    continue
                try:
                    o = float(row[i_o]); c = float(row[i_c])
                except (ValueError, IndexError):
                    continue
                if not (o > 0 and c > 0):
                    continue
                if use_adj and i_a is not None:
                    try:
                        a = float(row[i_a])
                    except (ValueError, IndexError):
                        a = None
                    if a and a > 0:
                        o = o * a / c
                        c = a
                op[d] = o; cl[d] = c
        if op:
            raw[sym] = (op, cl)
    return raw


def load_members():
    """ticker -> all (start, end) membership spans."""
    mem = {}
    for row in csv.DictReader(open('data_pit/sp500_ticker_start_end.csv')):
        t = row['ticker'].strip()
        if t:
            mem.setdefault(t, []).append((row['start_date'].strip(), row['end_date'].strip() or '9999-12-31'))
    for t in mem:
        mem[t].sort()
    return mem


def load_members_lastspan():
    """ticker -> last (start, end) span only (convention of h203_pit.py / h224_pit.py)."""
    mem = {}
    for row in csv.DictReader(open('data_pit/sp500_ticker_start_end.csv')):
        t = row['ticker'].strip()
        if t:
            mem[t] = (row['start_date'].strip(), row['end_date'].strip() or '9999-12-31')
    return mem


def minvar(Sig):
    """Exact primal-dual active set for min w'Sig w s.t. sum w = 1, 0 <= w <= cap (H226 code)."""
    n = Sig.shape[0]; cap = max(CAP, 2.0 / n)
    w = np.zeros(n); free = np.ones(n, dtype=bool); wF = None
    for _ in range(10 * n + 50):
        F = np.where(free)[0]; X = np.where(~free)[0]
        if len(F) == 0:
            return w
        A = Sig[np.ix_(F, F)]
        b = Sig[np.ix_(F, X)] @ w[X] if len(X) else np.zeros(len(F))
        c = 1.0 - w[X].sum()
        Ai1 = np.linalg.solve(A, np.ones(len(F))); Aib = np.linalg.solve(A, b)
        mu2 = (c + np.ones(len(F)) @ Aib) / (np.ones(len(F)) @ Ai1)
        wF = mu2 * Ai1 - Aib
        hi = F[wF > cap]; lo = F[wF < 0]
        if len(hi) or len(lo):
            w[hi] = cap; w[lo] = 0.0; free[hi] = False; free[lo] = False; continue
        w[F] = wF
        g = 2 * Sig @ w; lam = g[F].mean()
        rel = [k for k in X if (w[k] <= 1e-15 and g[k] < lam - 1e-12) or (w[k] >= cap - 1e-15 and g[k] > lam + 1e-12)]
        if not rel:
            return polish(Sig, w, cap)
        free[rel] = True
    return polish(Sig, w, cap)


def polish(Sig, w, cap):
    """Projected-gradient polish to the exact optimum (H226 code)."""
    L = 2.0 * float(np.max(np.linalg.eigvalsh(Sig)))
    for _ in range(200000):
        g = 2.0 * Sig @ w
        v = w - g / L
        lo, hi = float(v.min()) - cap - 1.0, float(v.max()) + 1.0
        for _ in range(200):
            th = 0.5 * (lo + hi)
            if np.clip(v + th, 0.0, cap).sum() > 1.0:
                hi = th
            else:
                lo = th
        wn = np.clip(v + th, 0.0, cap)
        if np.max(np.abs(wn - w)) < 1e-15:
            return wn
        w = wn
    return w


def run(raw, oos_start=OOS_START, seed=SEED, members=None, verbose=False):
    rng = random.Random(seed)
    SYMS = sorted(raw)

    def in_universe(s, d):
        if members is None:
            return True
        m = members.get(s)
        if not m:
            return False
        if isinstance(m, tuple):
            return m[0] <= d <= m[1]
        return any(a <= d <= b for a, b in m)

    cal = sorted(set().union(*[set(raw[s][1]) for s in SYMS]))
    N = len(cal)
    POS = {d: k for k, d in enumerate(cal)}
    opens = {}; closes = {}; valid = {}
    for s in SYMS:
        op, cl = raw[s]
        o = [0.0] * N; c = [0.0] * N; v = [False] * N
        lo_ = lc_ = None
        for d, k in POS.items():
            if d in cl:
                lo_ = op[d]; lc_ = cl[d]; v[k] = True
            o[k] = lo_ if lo_ is not None else 0.0
            c[k] = lc_ if lc_ is not None else 0.0
        opens[s], closes[s], valid[s] = o, c, v
    vcum = {}
    for s in SYMS:
        run_n = 0; out = [0] * N
        for k in range(N):
            if valid[s][k]:
                run_n += 1
            out[k] = run_n
        vcum[s] = out

    decisions = [i for i in range(LB, N - 1) if cal[i + 1][:7] != cal[i][:7]]
    w_exec, elig_exec = {}, {}
    nelig = []; guarded = 0; capbind = 0
    t0 = time.time()
    for _n, i in enumerate(decisions):
        E = [s for s in SYMS if in_universe(s, cal[i]) and vcum[s][i] >= LB + 1 and closes[s][i] > 0 and closes[s][i - LB] > 0]
        n = len(E)
        elig_exec[i + 1] = E
        nelig.append(n)
        if n < 40:
            guarded += 1
            w_exec[i + 1] = {s: 1.0 / n for s in E}
            continue
        R = np.array([[closes[s][t] / closes[s][t - 1] - 1.0 for t in range(i - LB + 1, i + 1)] for s in E])
        S = np.cov(R, ddof=1)
        Sig = SHRINK * S + (1.0 - SHRINK) * np.diag(np.diag(S))
        w = minvar(Sig)
        if w.max() >= max(CAP, 2.0 / n) - 1e-9:
            capbind += 1
        w_exec[i + 1] = {s: float(x) for s, x in zip(E, w)}
        if verbose and (_n + 1) % 12 == 0:
            print('  decision %d/%d %s n=%d %.1fs' % (_n + 1, len(decisions), cal[i], n, time.time() - t0), flush=True)

    r_all = {s: [opens[s][j + 1] / opens[s][j] - 1.0 if opens[s][j] > 0 else 0.0 for j in range(N - 1)] for s in SYMS}
    rows = []; w_cur = w_prev = None; costs = []
    for j in range(N - 1):
        if j in w_exec:
            w_cur = w_exec[j]
        if w_cur is None:
            continue
        if w_prev is None:
            c = FEE * sum(abs(v) for v in w_cur.values())
        else:
            ks = set(w_cur) | set(w_prev)
            c = FEE * sum(abs(w_cur.get(s, 0.0) - w_prev.get(s, 0.0)) for s in ks)
        g = sum(w * r_all[s][j] for s, w in w_cur.items())
        rows.append((cal[j], j, dict(w_cur), g - c, g, c)); costs.append(c); w_prev = w_cur

    dates = [r[0] for r in rows]; net = [r[3] for r in rows]; gross = [r[4] for r in rows]
    oos = [k for k in range(len(rows)) if dates[k] >= oos_start]
    is_idx = [k for k in range(len(rows)) if dates[k] < oos_start]
    powered = len(oos) >= MIN_BARS

    bench = []
    for k in oos:
        j = rows[k][1]
        d = cal[j]
        E = [s for s in SYMS if in_universe(s, d) and vcum[s][j] >= LB + 1 and opens[s][j] > 0]
        bench.append(sum(r_all[s][j] for s in E) / len(E) if E else 0.0)
    bench[0] -= FEE

    def sr(x):
        x = [v for v in x if v == v and abs(v) < float('inf')]
        if len(x) < 2:
            return float('nan')
        m = sum(x) / len(x); sd = (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** 0.5
        return float('nan') if sd <= 0 else m / sd * (ANN ** 0.5)

    def cum(x):
        p = 1.0
        for v in x:
            p *= 1.0 + v
        return p - 1.0

    def mdd(x):
        p = peak = 1.0; worst = 0.0
        for v in x:
            p *= 1.0 + v; peak = max(peak, p); worst = min(worst, p / peak - 1.0)
        return worst

    def vol(x):
        m = sum(x) / len(x)
        return (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** 0.5 * (ANN ** 0.5)

    def geom(p):
        return int(math.log(rng.random()) / math.log(1 - p)) + 1

    def draw_idx(L):
        s = []
        while len(s) < L:
            st = rng.randint(0, L - 1); ln = min(geom(1.0 / BLK_SR), L - len(s))
            s.extend((st + j) % L for j in range(ln))
        return s[:L]

    def boot_sr(x, B_):
        return sorted(sr([x[i] for i in draw_idx(len(x))]) for _ in range(B_))

    oos_net = [net[k] for k in oos]; oos_gross = [gross[k] for k in oos]
    oos_cost = sum(costs[k] for k in oos); is_net = [net[k] for k in is_idx]
    print('BOOK  net SR %.4f cum %.4f%% mdd %.2f%% vol %.2f%% | gross SR %.4f cum %.4f%% | cost %.4f%%'
          % (sr(oos_net), 100 * cum(oos_net), 100 * mdd(oos_net), 100 * vol(oos_net), sr(oos_gross), 100 * cum(oos_gross), 100 * oos_cost), flush=True)
    print('IS    SR %.4f cum %.2f%%' % (sr(is_net), 100 * cum(is_net)), flush=True)
    print('B&H   EW eligible same OOS bars: SR %.4f cum %.4f%% vol %.2f%%' % (sr(bench), 100 * cum(bench), 100 * vol(bench)), flush=True)

    x = oos_net; L = len(x); boot = boot_sr(x, B)
    ci_a = (boot[int(0.05 * B)], boot[int(0.95 * B)]); p_a = sum(1 for v in boot if v <= 0) / B; gate_a = ci_a[0] > 0
    print('gate(a) SR %.4f CI (%.4f, %.4f) P(SR<=0) %.5f -> %s' % (sr(x), ci_a[0], ci_a[1], p_a, 'PASS' if gate_a else 'FAIL'), flush=True)

    dif = sorted(sr([x[i] for i in ii]) - sr([bench[i] for i in ii]) for ii in (draw_idx(L) for _ in range(B)))
    ci_b = (dif[int(0.05 * B)], dif[int(0.95 * B)]); p_b = sum(1 for v in dif if v <= 0) / B; gate_b = ci_b[0] > 0
    print('gate(b) diff %.4f CI (%.4f, %.4f) P<=0 %.5f -> %s' % (sr(x) - sr(bench), ci_b[0], ci_b[1], p_b, 'PASS' if gate_b else 'FAIL'), flush=True)

    dv = sorted(vol([bench[i] for i in ii]) - vol([x[i] for i in ii]) for ii in (draw_idx(L) for _ in range(B)))
    ci_c = (dv[int(0.05 * B)], dv[int(0.95 * B)]); p_c = sum(1 for v in dv if v <= 0) / B; gate_c = ci_c[0] > 0
    print('gate(c) vol bench %.4f book %.4f diff %.4f CI (%.4f, %.4f) P<=0 %.5f -> %s'
          % (vol(bench), vol(x), vol(bench) - vol(x), ci_c[0], ci_c[1], p_c, 'PASS' if gate_c else 'FAIL'), flush=True)

    obs_sr = sr(x); pick = random.Random(SEED_PLACEBO)
    months = sorted(w_exec)
    plac = []
    for _ in range(BPL):
        wmap = {}
        for e in months:
            pool = sorted(w_exec[e]); vals = list(w_exec[e].values()); pick.shuffle(vals)
            wmap[e] = dict(zip(pool, vals))
        pl = []; cur = None; prev = None
        for k in range(len(rows)):
            i = rows[k][1]
            if i in wmap:
                cur = wmap[i]
            c = FEE * sum(abs(v) for v in cur.values()) if prev is None else FEE * sum(abs(cur.get(s, 0.0) - prev.get(s, 0.0)) for s in set(cur) | set(prev))
            pl.append(sum(w * r_all[s][i] for s, w in cur.items()) - c); prev = cur
        plac.append(sr([pl[k] for k in oos]))
    plac.sort(); p95 = plac[int(0.95 * BPL)]
    p_d = (1 + sum(1 for v in plac if v >= obs_sr)) / (BPL + 1); gate_d = obs_sr > p95
    print('gate(d) observed SR %.4f vs placebo mean %.4f median %.4f p95 %.4f | pct %.1f p %.4f -> %s'
          % (obs_sr, sum(plac) / BPL, plac[BPL // 2], p95, 100 * sum(1 for v in plac if v < obs_sr) / BPL, p_d, 'PASS' if gate_d else 'FAIL'), flush=True)

    chk = random.Random(SEED_PLACEBO)
    cand = [i for i in decisions if cal[i] >= OOS_START]
    idxs = [chk.choice(cand) for _ in range(200)]
    sdates = {s: sorted(raw[s][1]) for s in SYMS}
    bad = 0
    for i in idxs:
        d = cal[i]; E = []; cl61 = {}
        for s in SYMS:
            if not in_universe(s, d):
                continue
            ds = sdates[s]; k = bisect.bisect_right(ds, d)
            if k >= LB + 1 and ds[k - 1] == d:
                E.append(s); cl61[s] = [raw[s][1][ds[m]] for m in range(k - LB - 1, k)]
        n = len(E)
        if n < 40:
            continue
        R = np.array([[cl61[s][t] / cl61[s][t - 1] - 1.0 for t in range(1, LB + 1)] for s in E])
        S = np.cov(R, ddof=1); Sig = SHRINK * S + (1.0 - SHRINK) * np.diag(np.diag(S)); w = minvar(Sig)
        wt = dict(zip(E, w)); stored = w_exec[i + 1]
        top5 = sorted(wt.items(), key=lambda kv: -kv[1])[:5]
        if set(E) != set(stored) or any(abs(wt[s] - stored.get(s, -1)) > 1e-9 for s, _ in top5):
            bad += 1
    print('no-look-ahead re-checks %d mismatches %d -> %s' % (len(idxs), bad, 'PASS' if bad == 0 else 'FAIL'), flush=True)

    out = dict(
        symbols=len(SYMS), calendar='%s..%s (%d bars)' % (cal[0], cal[-1], N),
        oos_bars=len(oos), oos_start=dates[oos[0]], oos_end=dates[oos[-1]], is_bars=len(is_idx),
        powered=powered, rebalances=sum(1 for k in oos if rows[k][1] in w_exec),
        mean_eligible=sum(nelig) / len(nelig) if nelig else None, min_eligible=min(nelig) if nelig else None,
        max_eligible=max(nelig) if nelig else None, guard_months=guarded, cap_binding_months=capbind,
        book_net=dict(sr=sr(oos_net), cum=cum(oos_net), mdd=mdd(oos_net), vol_ann=vol(oos_net), cost_pct=oos_cost),
        book_gross=dict(sr=sr(oos_gross), cum=cum(oos_gross)),
        in_sample=dict(sr=sr(is_net), cum=cum(is_net), bars=len(is_idx)),
        bench=dict(sr=sr(bench), cum=cum(bench), vol_ann=vol(bench), entry_cost_bps=1e4 * FEE),
        gate_a=dict(sr=sr(x), ci90=[ci_a[0], ci_a[1]], p_sr_le_0=p_a, pass_=gate_a),
        gate_b=dict(sr_diff=sr(x) - sr(bench), ci90=[ci_b[0], ci_b[1]], p_le_0=p_b, book_sr=sr(x), bench_sr=sr(bench), pass_=gate_b),
        gate_c=dict(vol_bench=vol(bench), vol_book=vol(x), vol_diff=vol(bench) - vol(x), ci90=[ci_c[0], ci_c[1]], p_le_0=p_c, pass_=gate_c),
        gate_d=dict(observed_sr=obs_sr, placebo_mean=sum(plac) / BPL, placebo_median=plac[BPL // 2], placebo_p95=p95,
                    observed_pct=100 * sum(1 for v in plac if v < obs_sr) / BPL, p_one_sided=p_d, n=BPL, pass_=gate_d),
        no_lookahead=dict(rechecks=len(idxs), mismatches=bad, pass_=(bad == 0)),
        verdict='PASS' if (gate_a and gate_b and gate_c and gate_d) else 'FAIL',
        gates_passed=sum([gate_a, gate_b, gate_c, gate_d]),
    )
    if not powered:
        out['verdict'] = 'UNDERPOWERED'
    return out


def extreme_tickers(raw, thresh=0.5, start='2018-01-01'):
    out = []
    for s in sorted(raw):
        prev = None
        for d in sorted(raw[s][1]):
            if d < start:
                continue
            c = raw[s][1][d]
            if prev is not None and prev > 0:
                if abs(c / prev - 1.0) > thresh:
                    out.append(s)
                    break
            prev = c
    return out


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'both'
    res = {}
    if mode in ('both', 'surv'):
        surv_raw = load_raw('data_eq_wide', end='2026-12-21')
        res['surv_control'] = run(surv_raw, verbose=True)
        print('SURV CONTROL', json.dumps(res['surv_control']['book_net']), 'bench', json.dumps(res['surv_control']['bench']), 'gates', res['surv_control']['gates_passed'], flush=True)
    if mode in ('both', 'surv_common'):
        surv_raw_c = load_raw('data_eq_wide', end='2026-12-18')
        res['surv_common_bars'] = run(surv_raw_c)
        print('SURV COMMON BARS', json.dumps(res['surv_common_bars']['book_net']), 'bench', json.dumps(res['surv_common_bars']['bench']), 'gates', res['surv_common_bars']['gates_passed'], flush=True)
    if mode in ('both', 'pit', 'pit_lastspan', 'pit_clean'):
        pit_raw = load_raw('data_pit/yahoo', use_adj=True, start='2015-01-01', end='2026-12-18')
        if mode == 'pit_clean':
            ext = extreme_tickers(pit_raw)
            pit_raw = {k: v for k, v in pit_raw.items() if k not in ext}
            res['pit_clean'] = run(pit_raw, members=load_members(), verbose=True)
            res['pit_clean']['excluded'] = ext
            print('PIT CLEAN excluded', len(ext), ext, flush=True)
            print('PIT CLEAN', json.dumps(res['pit_clean']['book_net']), 'bench', json.dumps(res['pit_clean']['bench']), 'gates', res['pit_clean']['gates_passed'], flush=True)
        elif mode == 'pit_lastspan':
            res['pit_lastspan'] = run(pit_raw, members=load_members_lastspan())
            print('PIT LASTSPAN', json.dumps(res['pit_lastspan']['book_net']), 'bench', json.dumps(res['pit_lastspan']['bench']), 'gates', res['pit_lastspan']['gates_passed'], flush=True)
        else:
            res['pit'] = run(pit_raw, members=load_members(), verbose=True)
            res['pit']['universe'] = 'S&P 500 members as of each date (sp500_ticker_start_end.csv, all membership spans) with a Yahoo file on disk'
            print('PIT', json.dumps(res['pit']['book_net']), 'bench', json.dumps(res['pit']['bench']), 'gates', res['pit']['gates_passed'], flush=True)
    out_path = {'both': 'research/pit_probe/h226_pit.json', 'pit': 'research/pit_probe/h226_pit.json', 'pit_clean': 'research/pit_probe/h226_pit_clean.json', 'pit_lastspan': 'research/pit_probe/h226_pit_lastspan.json'}.get(mode, 'research/pit_probe/h226_pit_%s.json' % mode)
    json.dump(res, open(out_path, 'w'), indent=1)
    print('wrote', out_path)
