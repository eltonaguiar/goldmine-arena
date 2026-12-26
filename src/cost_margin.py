"""cost_margin.py - break-even cost per side for every arena config (read-only).

Why: the fleet adopted "measured cost for decisions, 5 bps only for cross-class
comparability" (plan amendment 2026-12-15 01:40Z) and gate 4 only asks whether a
config still has SR>0 at a flat 20 bps. This answers the sharper question: at what
per-side cost does a config's edge reach zero?

Net daily return at per-side cost c (decimal): r(c) = gross - c * turnover.
Sharpe(c) is zero exactly when mean(r(c)) = 0 -> c* = mean(gross)/mean(turnover).
Break-even is reported in bps per side. Reads series_all.npz only; changes
nothing (arena.json, pages, paper book untouched).
"""
import json
import numpy as np
import gates as G

LADDER = [("5", 5.0), ("10", 10.0), ("20", 20.0), ("40", 40.0)]

def main():
    data = G.load()
    cv = json.load(open("research/gates.json"))["cv"]
    fam_best = {r["family"]: r for r in cv["families"]}

    rows = []
    for cls in sorted(data):
        d = data[cls]
        g, t, meta, dates = d["gross"], d["turn"], d["meta"], np.array(d["dates"])
        is_m = dates <= G.IS_END
        oo_m = ~is_m
        prows, _, _, _, _ = G.panel(d)
        for j, m in enumerate(meta):
            gj, tj = g[:, j], t[:, j]
            mg, mt = float(gj.mean()), float(tj.mean())
            be = 1e4 * mg / mt if (mt > 0 and mg > 0) else float("nan")
            mo_g, mo_t = float(gj[oo_m].mean()), float(tj[oo_m].mean())
            be_oos = 1e4 * mo_g / mo_t if (mo_t > 0 and mo_g > 0) else float("nan")
            mi_g, mi_t = float(gj[is_m].mean()), float(tj[is_m].mean())
            be_is = 1e4 * mi_g / mi_t if (mi_t > 0 and mi_g > 0) else float("nan")
            sr = {k: G.sr(gj - (c / 1e4) * tj, cls) for k, c in LADDER}
            chk = abs(float((gj - (be / 1e4) * tj).mean())) if np.isfinite(be) else float("nan")
            pr = prows[j]
            rows.append(dict(id=m["id"], cls=cls, family=m["family"], params=m["params"],
                             is_sr=pr["is"], oos_sr=pr["oos"], fold_pos=pr["fold_pos"],
                             entries=pr["entries"], be_bps=be, be_is_bps=be_is,
                             be_oos_bps=be_oos, sr=sr, mean_gross_bps=1e4 * mg,
                             mean_turn=mt, be_check_abs_mean=chk))
    by_id = {r["id"]: r for r in rows}

    print("break-even cost per side (bps): cost at which net Sharpe = 0")
    print(f"{'family':17s} {'best-by-IS':15s} {'class':9s} {'SR@5':>6s} {'SR@10':>6s} {'SR@20':>6s} {'SR@40':>6s} {'BE':>7s} {'BE_OOS':>7s} {'folds':>5s}")
    fam_out = []
    for fam in sorted(fam_best):
        b = fam_best[fam]["best_by_is"]; r = by_id[b]
        fo = dict(family=fam, id=b, cls=r["cls"], sr=r["sr"], be_bps=r["be_bps"],
                  be_is_bps=r["be_is_bps"], be_oos_bps=r["be_oos_bps"],
                  fold_pos=r["fold_pos"], entries=r["entries"],
                  pbo_mean=fam_best[fam]["pbo_mean"], dsr_prob_N=fam_best[fam]["dsr_prob_N"],
                  dsr_margin_ann_N=fam_best[fam]["sr_margin_ann_N"],
                  sr20_ann=fam_best[fam]["best_sr20_ann"],
                  gate1=fam_best[fam]["gate1_5of6"], gate2=fam_best[fam]["gate2_pbo"],
                  gate3=fam_best[fam]["gate3_dsr"], gate4=fam_best[fam]["gate4_cost20"])
        fam_out.append(fo)
        print(f"{fam:17s} {b:15s} {r['cls']:9s} {r['sr']['5']:6.2f} {r['sr']['10']:6.2f} {r['sr']['20']:6.2f} {r['sr']['40']:6.2f} {r['be_bps']:7.1f} {r['be_oos_bps']:7.1f} {r['fold_pos']:5d}")

    # coverage counts
    n = len(rows)
    bes = np.array([r["be_bps"] for r in rows], float)
    fin = bes[np.isfinite(bes)]
    pos5 = sum(1 for r in rows if np.isfinite(r["sr"]["5"]) and r["sr"]["5"] > 0)
    pos20 = sum(1 for r in rows if np.isfinite(r["sr"]["20"]) and r["sr"]["20"] > 0)
    pos40 = sum(1 for r in rows if np.isfinite(r["sr"]["40"]) and r["sr"]["40"] > 0)
    print(f"\nconfigs n={n}: SR>0 at 5bps {pos5} | at 20bps {pos20} | at 40bps {pos40}")
    print(f"break-even finite {len(fin)} ({len(fin)/n:.1%}) | <20bps {int((fin<20).sum())} | 20-50 {int(((fin>=20)&(fin<50)).sum())} | 50-100 {int(((fin>=50)&(fin<100)).sum())} | >=100 {int((fin>=100).sum())} | median {np.median(fin):.1f}")

    # family median break-even among configs that are positive in >=5/6 folds and OOS>0
    fam_med = {}
    for fam in sorted(fam_best):
        sel = [r for r in rows if r["family"] == fam and r["fold_pos"] >= 5 and np.isfinite(r["oos_sr"]) and r["oos_sr"] > 0 and np.isfinite(r["be_bps"])]
        v = np.array([r["be_bps"] for r in sel], float)
        fam_med[fam] = dict(n=len(sel), be_median=float(np.median(v)) if len(v) else float("nan"),
                            be_p25=float(np.percentile(v, 25)) if len(v) else float("nan"),
                            be_p75=float(np.percentile(v, 75)) if len(v) else float("nan"),
                            n_be_below20=int((v < 20).sum()) if len(v) else 0)
        print(f"  {fam:17s} fold5+&OOS+ n={len(sel):4d}  BE median {fam_med[fam]['be_median']:8.1f}  p25 {fam_med[fam]['be_p25']:8.1f}  p75 {fam_med[fam]['be_p75']:8.1f}  below 20bps: {fam_med[fam]['n_be_below20']}")

    # turnover-heavy candidates: fold>=5, OOS>0, entries>=20, by OOS
    cand = sorted([r for r in rows if r["fold_pos"] >= 5 and np.isfinite(r["oos_sr"]) and r["oos_sr"] > 0 and r["entries"] >= 20],
                  key=lambda r: -r["oos_sr"])[:12]
    print("\ncandidates fold_pos>=5, OOS>0, entries>=20 (screened on OOS -> not validated)")
    print(f"{'id':15s} {'family':16s} {'IS':>5s} {'OOS':>5s} {'folds':>5s} {'ent':>4s} {'BE':>8s} {'BE_OOS':>8s} {'SR20':>5s}")
    cand_out = []
    for r in cand:
        print(f"{r['id']:15s} {r['family']:16s} {r['is_sr']:5.2f} {r['oos_sr']:5.2f} {r['fold_pos']:5d} {r['entries']:4d} {r['be_bps']:8.1f} {r['be_oos_bps']:8.1f} {r['sr']['20']:5.2f}")
        cand_out.append(dict(id=r["id"], cls=r["cls"], family=r["family"], params=r["params"], is_sr=r["is_sr"], oos_sr=r["oos_sr"], fold_pos=r["fold_pos"], entries=r["entries"], be_bps=r["be_bps"], be_oos_bps=r["be_oos_bps"], sr=r["sr"]))

    max_chk = max((r["be_check_abs_mean"] for r in rows if np.isfinite(r["be_check_abs_mean"])), default=float("nan"))
    # The build this reading came from is named from arena.json itself, not typed by
    # hand: the old hardcoded "arena.py 01:13Z build" was stale by 2026-12-26 and made
    # a fresh file look like it described an 11-day-old build.
    arena_gen = "unknown"
    try:
        arena_gen = json.load(open("arena.json")).get("generated_utc", "unknown")
    except (OSError, ValueError):
        pass
    out = dict(generated_utc=__import__("datetime").datetime.now(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               source=f"series_all.npz (arena.json build {arena_gen}, {n} configs)", arena_generated_utc=arena_gen, cost_bps=5.0,
               method="net r(c)=gross-c*turnover; zero-mean cost c*=mean(gross)/mean(turnover) in bps/side",
               max_be_selfcheck_abs_mean=max_chk,
               counts=dict(n=n, pos5=pos5, pos20=pos20, pos40=pos40, be_finite=len(fin),
                           be_lt20=int((fin < 20).sum()), be_20_50=int(((fin >= 20) & (fin < 50)).sum()),
                           be_50_100=int(((fin >= 50) & (fin < 100)).sum()), be_ge100=int((fin >= 100).sum()),
                           be_median=float(np.median(fin))),
               families=fam_out, family_median_be=fam_med, candidates=cand_out)
    json.dump(out, open("research/cost_margin.json", "w"), indent=1, default=float)
    print("\nwrote research/cost_margin.json; max |mean| at break-even:", max_chk)

if __name__ == "__main__":
    main()
