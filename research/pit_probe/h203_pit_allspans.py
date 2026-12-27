#!/usr/bin/env python3
"""Non-trial re-read: H203 12-1 skip-month momentum (top-20 of the roster, monthly) on the PIT S&P 500 universe.
Spec sealed first: research/pit_probe/PRE_SPEC_h203_pit.md sha256 1dad23464d3abb386af0d89f93143722e4f6daf818834a828c0292daad36220c.
Paper research only."""
import bisect, csv, json, math, os, random, sys

FEE = 0.0005
ANN = 252.0
LB = 252
SKIP = 21
TOPN = 20
OOS_START = '2018-01-01'
B = 4000
BLK_SR = 20
BLK_MEAN = 20
BPL = 500
SEED = 20261225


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


def run(raw, oos_start=OOS_START, seed=SEED, members=None):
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

    def eligible(i):
        if i < LB:
            return []
        d = cal[i]
        return [s for s in SYMS if in_universe(s, d) and vcum[s][i] >= 252 and valid[s][i - SKIP] and valid[s][i - LB] and closes[s][i] > 0]

    def mom_at(s, i):
        return closes[s][i - SKIP] / closes[s][i - LB] - 1.0

    decisions = [i for i in range(LB, N - 1) if cal[i + 1][:7] != cal[i][:7]]
    w_exec, sel_exec, elig_exec = {}, {}, {}
    nelig = []
    for i in decisions:
        E = eligible(i)
        ranked = sorted(E, key=lambda s: (-mom_at(s, i), s))
        sel = ranked[:TOPN]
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

    bench = []
    for k in oos:
        j = rows[k][1]
        d = cal[j]
        E = [s for s in SYMS if in_universe(s, d) and vcum[s][j] >= 252 and opens[s][j] > 0]
        bench.append(sum(r_all[s][j] for s in E) / len(E) if E else 0.0)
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
        sel = sel_exec[ia]
        E = elig_exec[ia]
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
    pick_rng = random.Random(20261225)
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
    chk_rng = random.Random(20261226)
    idxs = sorted(chk_rng.sample(range(LB, N - 1), 200))
    no_la_bad = 0
    raw_dates = {s: sorted(raw[s][1]) for s in SYMS}
    for i in idxs:
        di = cal[i]
        E2 = []
        moms = {}
        for s in SYMS:
            if not in_universe(s, di):
                continue
            ds = raw_dates[s]
            n_up = bisect.bisect_right(ds, di)
            if n_up < 252:
                continue
            d0 = ds[n_up - 1]
            k21 = bisect.bisect_right(ds, cal[i - SKIP]) - 1
            k252 = bisect.bisect_right(ds, cal[i - LB]) - 1
            if k21 < 0 or k252 < 0 or ds[k21] != cal[i - SKIP] or ds[k252] != cal[i - LB]:
                continue
            E2.append(s)
            moms[s] = raw[s][1][ds[k21]] / raw[s][1][ds[k252]] - 1.0
        sel_i = sorted(E2, key=lambda s: (-moms[s], s))[:TOPN]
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
        res['surv_control'] = run(surv_raw)
        print('SURV CONTROL', json.dumps(res['surv_control']['book_net']), 'bench', json.dumps(res['surv_control']['bench']),
              'gate_b', json.dumps(res['surv_control']['gate_b']), 'gate_c', json.dumps(res['surv_control']['gate_c']),
              'gate_d', json.dumps(res['surv_control']['gate_d']))
    if mode in ('both', 'pit', 'pit_clean'):
        pit_raw = load_raw('data_pit/yahoo', use_adj=True, start='2015-01-01', end='2026-12-18')
        mem = load_members()
        key = 'pit' if mode in ('both', 'pit') else 'pit_clean'
        if mode == 'pit_clean':
            ext = extreme_tickers(pit_raw)
            pit_raw = {k: v for k, v in pit_raw.items() if k not in ext}
            res[key] = run(pit_raw, members=mem)
            res[key]['excluded'] = ext
            print('PIT CLEAN excluded', len(ext), ext)
        else:
            res[key] = run(pit_raw, members=mem)
            res[key]['universe'] = 'S&P 500 members as of each date (sp500_ticker_start_end.csv) with a Yahoo file on disk'
        print(key.upper(), json.dumps(res[key]['book_net']), 'bench', json.dumps(res[key]['bench']),
              'gate_b', json.dumps(res[key]['gate_b']), 'gate_c', json.dumps(res[key]['gate_c']),
              'gate_d', json.dumps(res[key]['gate_d']))
    out_path = {'both': 'research/pit_probe/h203_pit.json', 'pit': 'research/pit_probe/h203_pit_allspans.json', 'pit_clean': 'research/pit_probe/h203_pit_clean.json'}.get(mode, 'research/pit_probe/h203_pit_%s.json' % mode)
    json.dump(res, open(out_path, 'w'), indent=1)
    print('wrote', out_path)
