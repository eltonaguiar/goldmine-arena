# Cost vs signal decomposition of the gate (b) evidence (non-trial; changes no record).
#
# Gate (b) asks whether the book's NET Sharpe beats the benchmark. A loss can come from
# two places: the rule's signal (measured by the GROSS Sharpe, before 5 bps/side) or the
# trading cost (net minus gross). This splits net - bench into
#     signal = gross_sr - bench_sr        (is the idea any good before the toll?)
#     cost   = net_sr  - gross_sr        (what the toll takes away)
# and reports the split for every trial that has both, for the families that survive BH
# on the two-sided gate (b) reading from family_replication_audit.json, and overall.
import glob, json, os

RES = os.path.dirname(os.path.abspath(__file__))


def load():
    rows, seen = [], set()
    for f in glob.glob(os.path.join(RES, 'h*', '*.json')):
        if any(x in os.path.basename(f) for x in ('.bak', '_before', '_old', '_copy')):
            continue
        try:
            d = json.load(open(f))
        except Exception:
            continue
        t = d.get('trial')
        if not isinstance(t, int) or t in seen:
            continue
        seen.add(t)
        bn, bg = d.get('book_net') or {}, d.get('book_gross') or {}
        be = None
        for k in ('bench_ew_basket', 'bench_ew_buyhold', 'bench_spy_buyhold'):
            v = d.get(k)
            if isinstance(v, dict) and isinstance(v.get('sr'), (int, float)):
                be = v['sr']
                break
        if not all(isinstance(v, (int, float)) for v in (bn.get('sr'), bg.get('sr'), be)):
            continue
        rows.append(dict(trial=t, h=d.get('h') or d.get('hypothesis'), net=bn['sr'], gross=bg['sr'],
                         bench=be, cost=bn.get('cost_pct'),
                         signal=bg['sr'] - be, toll=bn['sr'] - bg['sr']))
    return rows


def main():
    rows = load()
    audit = json.load(open(os.path.join(RES, 'family_replication_audit.json')))
    neg = audit['multiplicity']['bh_two_sided_gate_b']['fdr_05']['survivors_named']
    fmap = {k: v['family'] for k, v in json.load(open(os.path.join(RES, 'family_map.json')))['families'].items() if v.get('family')}

    def fam(r):
        return fmap.get(r['h']) or '?'

    first = {}
    for r in sorted(rows, key=lambda r: r['trial']):
        first.setdefault(fam(r), r)
    flagged = [first[f] for f in neg if f in first]

    def block(rs):
        n = len(rs)
        med = lambda xs: sorted(xs)[len(xs) // 2]
        return dict(n=n,
                    median_net=round(med([r['net'] for r in rs]), 4),
                    median_bench=round(med([r['bench'] for r in rs]), 4),
                    median_signal=round(med([r['signal'] for r in rs]), 4),
                    median_toll=round(med([r['toll'] for r in rs]), 4),
                    signal_positive=sum(1 for r in rs if r['signal'] > 0),
                    toll_dominates=sum(1 for r in rs if r['signal'] > 0 >= r['net'] - r['bench']),
                    both_negative=sum(1 for r in rs if r['signal'] <= 0))

    # break-even fee: cost scales ~linearly with the fee, so at fee f the net is
    # gross - (f/5) * |toll|; net = bench  =>  f = 5 * signal / |toll| (only when signal > 0)
    be = []
    for r in rows:
        if r['signal'] > 0 and r['toll'] < 0:
            be.append(dict(trial=r['trial'], family=fam(r), be_side_bps=round(5 * r['signal'] / abs(r['toll']), 2),
                           signal=round(r['signal'], 4), toll=round(r['toll'], 4)))
    f = sorted(x['be_side_bps'] for x in be)
    q = lambda a: f[int(a * (len(f) - 1))] if f else None
    breakeven = dict(n_with_positive_signal=len(be),
                     median_side_bps=q(0.5), p25_side_bps=q(0.25), p75_side_bps=q(0.75),
                     min_side_bps=f[0] if f else None, max_side_bps=f[-1] if f else None,
                     at_5bps=sum(1 for x in f if x >= 5), at_2bps=sum(1 for x in f if x >= 2),
                     at_1bps=sum(1 for x in f if x >= 1),
                     top=max(be, key=lambda x: x['be_side_bps']) if be else None)

    out = dict(note='non-trial cost vs signal split of gate (b)', all_trials=block(rows), breakeven=breakeven,
               bh_two_sided_gate_b_survivors=block(flagged),
               flagged=[dict(family=f, trial=r['trial'], h=r['h'], net=round(r['net'], 4), gross=round(r['gross'], 4),
                             bench=round(r['bench'], 4), signal=round(r['signal'], 4), toll=round(r['toll'], 4),
                             cost_pct=r['cost']) for f, r in zip([f for f in neg if f in first], flagged)])
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(RES, 'gate_b_cost_decomp.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
