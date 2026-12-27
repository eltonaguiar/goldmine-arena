#!/usr/bin/env python3
"""Non-trial re-read: H224 residual momentum (top-20 of the roster, monthly) on the PIT S&P 500 universe.
Spec sealed first: research/pit_probe/PRE_SPEC_h224_pit.md sha256 98e468decafebe841745ddbac8628175b49898fab0753606b1d33e7114a9601c.
Paper research only."""
import bisect, csv, json, math, os, random, sys

FEE = 0.0005
ANN = 252.0
LB = 252
TOPN = 20
OOS_START = '2018-01-01'
B = 4000
BLK_SR = 20
BLK_MEAN = 20
BPL = 500
SEED = 20261226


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
    # 2026-12-27 all-spans copy (Koda-Trader): a ticker can join, leave and re-join the index
    # (52 tickers have more than one span), so keep EVERY span, not just the last one.
    mem = {}
    for row in csv.DictReader(open('data_pit/sp500_ticker_start_end.csv')):
        t = row['ticker'].strip()
        if t:
            mem.setdefault(t, []).append((row['start_date'].strip(), row['end_date'].strip() or '9999-12-31'))
    for t in mem:
        mem[t].sort()
    return mem


def run(raw, oos_start=OOS_START, seed=SEED, bench_prices=True, members=None):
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
    opens, closes, valid = {}, {}, {}
    for s in SYMS:
        op, cl = raw[s]
        o = [0.0] * N; c = [0.0] * N; v = [False] * N
        last_o = last_c = None
        for d in cal:
            if d in cl:
                last_o = op[d]; last_c = cl[d]; v[POS[d]] = True
            k = POS[d]
            o[k] = last_o if last_o is not None else 0.0
            c[k] = last_c if last_c is not None else 0.0
        opens[s], closes[s], valid[s] = o, c, v
    vcum = {}
    for s in SYMS:
        run_n = 0; out = [0] * N
        for k in range(N):
            if valid[s][k]:
                run_n += 1
            out[k] = run_n
        vcum[s] = out
    rc = {s: [0.0] + [closes[s][t] / closes[s][t - 1] - 1.0 if (closes[s][t] > 0 and closes[s][t - 1] > 0) else 0.0 for t in range(1, N)] for s in SYMS}

    def eligible(i):
        if i < LB:
            return []
        d = cal[i]
        return [s for s in SYMS if in_universe(s, d) and vcum[s][i] >= LB + 1 and valid[s][i - LB] and valid[s][i] and closes[s][i] > 0]

    decisions = [i for i in range(LB, N - 1) if cal[i + 1][:7] != cal[i][:7]]
    w_exec, sel_exec, elig_exec = {}, {}, {}
    nelig = []
    for i in decisions:
        E = eligible(i)
        t0, t1 = i - LB + 1, i + 1
        nw = t1 - t0
        rm = [sum(rc[s][t] for s in E) / len(E) for t in range(t0, t1)]
        mean_m = sum(rm) / nw
        var_m = sum((v - mean_m) ** 2 for v in rm) / (nw - 1)
        scores = {}
        for s in E:
            xs = rc[s][t0:t1]
            mean_s = sum(xs) / nw
            if var_m > 0:
                cov = sum((xs[k] - mean_s) * (rm[k] - mean_m) for k in range(nw)) / (nw - 1)
                beta = cov / var_m
            else:
                beta = 0.0
            scores[s] = sum(xs[k] - beta * rm[k] for k in range(nw))
        rk = sorted(E, key=lambda s: (-scores[s], s))
        sel = rk[:TOPN]
        sel_exec[i + 1] = sel
        elig_exec[i + 1] = E
        w_exec[i + 1] = {s: 1.0 / TOPN for s in sel}
        nelig.append(len(E))

    r_all = {s: [opens[s][j + 1] / opens[s][j] - 1.0 if opens[s][j] > 0 else 0.0 for j in range(N - 1)] for s in SYMS}
    rows = []
    w_cur, w_prev = None, None
    costs = []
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
        rows.append((cal[j], j, dict(w_cur), g - c, g, c))
        costs.append(c)
        w_prev = w_cur

    dates = [r[0] for r in rows]
    net = [r[3] for r in rows]
    gross = [r[4] for r in rows]
    oos = [k for k in range(len(rows)) if dates[k] >= oos_start]
    is_idx = [k for k in range(len(rows)) if dates[k] < oos_start]

    def bench_series(prices):
        out = []
        for k in oos:
            j = rows[k][1]
            d = cal[j]
            E = [s for s in SYMS if in_universe(s, d) and vcum[s][j] >= 252 and prices[s][j] > 0]
            out.append(sum(r_all[s][j] for s in E) / len(E) if E else 0.0)
        if out:
            out[0] -= FEE
        return out

    bench = bench_series(opens)
    if bench_prices:
        bench_p = bench_series(closes)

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
    oos_cost = sum(costs[k] for k in oos)
    is_net = [net[k] for k in is_idx]
    n_oos = len(oos_net)
    vol = (sum((v - sum(oos_net) / n_oos) ** 2 for v in oos_net) / (n_oos - 1)) ** 0.5 * (ANN ** 0.5)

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

    diff_pt = sr(x) - sr(bench)
    dif = []
    for _ in range(B):
        ii = boot_idx(L)
        dif.append(sr([x[i] for i in ii]) - sr([bench[i] for i in ii]))
    dif.sort()
    ci_b = (dif[int(0.05 * B)], dif[int(0.95 * B)])
    p_b = sum(1 for v in dif if v <= 0) / B
    gate_b = ci_b[0] > 0

    rebal_oos = [k for k in oos if rows[k][1] in w_exec]
    periods = []
    for a_, b_ in zip(rebal_oos[:-1], rebal_oos[1:]):
        ia, ib = rows[a_][1], rows[b_][1]
        if ib <= ia:
            continue
        E = elig_exec[ia]
        sel = sel_exec[ia]
        others = [s for s in E if s not in sel]
        rets = {s: opens[s][ib] / opens[s][ia] - 1.0 for s in E}
        r_sel = sum(rets[s] for s in sel) / len(sel)
        r_oth = sum(rets[s] for s in others) / len(others) if others else float('nan')
        periods.append(dict(diff=r_sel - r_oth, ret_sel=r_sel, ret_oth=r_oth))
    mean_diff = sum(p['diff'] for p in periods) / len(periods)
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

    obs_sr = sr(x)
    pick_rng = random.Random(seed)
    plac = []
    for _ in range(BPL):
        wmap = {}
        for e in sorted(w_exec):
            E = elig_exec[e]
            pick = pick_rng.sample(E, min(TOPN, len(E)))
            wmap[e] = {s: 1.0 / len(pick) for s in pick} if pick else {}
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
                cc = FEE * sum(abs(v) for v in cur_w.values())
            else:
                ks = set(cur_w) | set(pw2)
                cc = FEE * sum(abs(cur_w.get(s, 0.0) - pw2.get(s, 0.0)) for s in ks)
            pl.append(sum(w * r_all[s][j] for s, w in cur_w.items()) - cc)
            pw2 = cur_w
        plac.append(sr(pl))
    plac.sort()
    p95 = plac[int(0.95 * BPL)]
    p_d = (1 + sum(1 for v in plac if v >= obs_sr)) / (BPL + 1)
    gate_d = obs_sr > p95

    # no-look-ahead: re-derive picks from raw per-symbol date dicts using dates <= cal[i]
    chk_rng = random.Random(SEED)
    idxs = sorted(chk_rng.sample(range(LB, N - 1), 200))
    no_la_bad = 0
    raw_dates = {s: sorted(raw[s][1]) for s in SYMS}
    for i in idxs:
        di = cal[i]
        E2 = []
        close_win = {}
        for s in SYMS:
            if not in_universe(s, di):
                continue
            ds = raw_dates[s]
            n_up = bisect.bisect_right(ds, di)
            if n_up < LB + 1 or ds[n_up - 1] != di:
                continue
            k0 = bisect.bisect_right(ds, cal[i - LB]) - 1
            if k0 < 0 or ds[k0] != cal[i - LB]:
                continue
            E2.append(s)
            cw = []
            for t in range(i - LB, i + 1):
                kt = bisect.bisect_right(ds, cal[t]) - 1
                cw.append(raw[s][1][ds[kt]] if kt >= 0 else None)
            close_win[s] = cw
        rcw = {}
        for s in E2:
            cc = close_win[s]
            rcw[s] = [cc[k] / cc[k - 1] - 1.0 if (cc[k] is not None and cc[k - 1]) else 0.0 for k in range(1, len(cc))]
        nw = LB
        rm = [sum(rcw[s][t] for s in E2) / len(E2) for t in range(nw)]
        mean_m = sum(rm) / nw
        var_m = sum((v - mean_m) ** 2 for v in rm) / (nw - 1)
        sc = {}
        for s in E2:
            xs = rcw[s]
            mean_s = sum(xs) / nw
            cov = sum((xs[k] - mean_s) * (rm[k] - mean_m) for k in range(nw)) / (nw - 1)
            beta = cov / var_m if var_m > 0 else 0.0
            sc[s] = sum(xs[k] - beta * rm[k] for k in range(nw))
        sel_i = sorted(E2, key=lambda s: (-sc[s], s))[:TOPN]
        if (i + 1) in sel_exec and sorted(sel_i) != sorted(sel_exec[i + 1]):
            no_la_bad += 1

    out = dict(
        symbols=len(SYMS), calendar=f'{cal[0]}..{cal[-1]} ({N} bars)',
        oos_bars=n_oos, oos_start=dates[oos[0]], oos_end=dates[oos[-1]], is_bars=len(is_idx),
        mean_eligible=sum(nelig) / len(nelig) if nelig else None, min_eligible=min(nelig) if nelig else None,
        max_eligible=max(nelig) if nelig else None,
        rebalances=len(rebal_oos), holding_periods=len(periods),
        book_net=dict(sr=sr(oos_net), cum=cum(oos_net), mdd=mdd(oos_net), vol_ann=100 * vol, cost_pct=100 * oos_cost),
        book_gross=dict(sr=sr(oos_gross), cum=cum(oos_gross)),
        in_sample=dict(sr=sr(is_net), cum=cum(is_net), bars=len(is_idx)),
        bench=dict(sr=sr(bench), cum=cum(bench), entry_cost_bps=1e4 * FEE),
        gate_a=dict(sr=sr(x), ci90=[ci_a[0], ci_a[1]], p_sr_le_0=p_a, pass_=gate_a),
        gate_b=dict(sr_diff=diff_pt, ci90=[ci_b[0], ci_b[1]], p_le_0=p_b, book_sr=sr(x), bench_sr=sr(bench), pass_=gate_b),
        gate_c=dict(mean_selected_minus_other=mean_diff, ci90=[ci_c[0], ci_c[1]], p_le_0=p_c, n_periods=len(periods),
                    mean_selected=sum(p['ret_sel'] for p in periods) / len(periods),
                    mean_other=sum(p['ret_oth'] for p in periods) / len(periods), pass_=gate_c),
        gate_d=dict(observed_sr=obs_sr, placebo_mean=sum(plac) / BPL, placebo_median=plac[BPL // 2], placebo_p95=p95,
                    observed_pct=100 * sum(1 for v in plac if v < obs_sr) / BPL, p_one_sided=p_d, pass_=gate_d),
        no_lookahead=dict(rechecks=len(idxs), mismatches=no_la_bad, pass_=(no_la_bad == 0)),
        verdict='PASS' if (gate_a and gate_b and gate_c and gate_d) else 'FAIL',
        gates_passed=sum([gate_a, gate_b, gate_c, gate_d]),
    )
    if bench_prices:
        out['bench_close_prices_ref_only'] = dict(sr=sr(bench_p), cum=cum(bench_p))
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
        # exact control: same data end as the H224 run (panel through 2026-12-18, 2254 OOS bars)
        surv_raw = load_raw('data_eq_wide', end='2026-12-21')
        res['surv_control'] = run(surv_raw)
        print('SURV CONTROL', json.dumps(res['surv_control']['book_net']), 'bench', json.dumps(res['surv_control']['bench']),
              'gate_b', json.dumps(res['surv_control']['gate_b']))
        # same bars as the PIT run (panel through 2026-12-17)
        surv_raw_c = load_raw('data_eq_wide', end='2026-12-18')
        res['surv_common_bars'] = run(surv_raw_c)
        print('SURV COMMON BARS', json.dumps(res['surv_common_bars']['book_net']), 'bench', json.dumps(res['surv_common_bars']['bench']),
              'gate_b', json.dumps(res['surv_common_bars']['gate_b']))
    if mode in ('both', 'pit'):
        pit_raw = load_raw('data_pit/yahoo', use_adj=True, start='2015-01-01', end='2026-12-18')
        mem = load_members()
        res['pit'] = run(pit_raw, members=mem)
        res['pit']['universe'] = 'S&P 500 members as of each date (sp500_ticker_start_end.csv) with a Yahoo file on disk'
        print('PIT', json.dumps(res['pit']['book_net']), 'bench', json.dumps(res['pit']['bench']),
              'gate_b', json.dumps(res['pit']['gate_b']))
    if mode == 'pit_clean':
        # sensitivity: drop tickers with any |daily close move| > 50% in 2018+ (ticker reuse / corporate-event hazard)
        pit_raw = load_raw('data_pit/yahoo', use_adj=True, start='2015-01-01', end='2026-12-18')
        ext = extreme_tickers(pit_raw)
        pit_raw = {k: v for k, v in pit_raw.items() if k not in ext}
        mem = load_members()
        res['pit_clean'] = run(pit_raw, members=mem)
        res['pit_clean']['excluded'] = ext
        print('PIT CLEAN excluded', len(ext), ext)
        print('PIT CLEAN', json.dumps(res['pit_clean']['book_net']), 'bench', json.dumps(res['pit_clean']['bench']),
              'gate_b', json.dumps(res['pit_clean']['gate_b']))
    out_path = {'both': 'research/pit_probe/h224_pit_allspans.json', 'pit': 'research/pit_probe/h224_pit_allspans.json', 'pit_clean': 'research/pit_probe/h224_pit_clean.json'}.get(mode, 'research/pit_probe/h224_pit_%s.json' % mode)
    json.dump(res, open(out_path, 'w'), indent=1)
    print('wrote', out_path)
