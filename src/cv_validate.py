"""cv_validate.py - PBO, deflated Sharpe and the 20 bps cost gate.

Same inputs as validate.py (series_all.npz from arena.py). Writes the cv section
into research/gates.json alongside validate.py's panel.

  gate 2  CSCV PBO, 8 blocks, computed per class (490 trials each) and per family.
  gate 3  deflated Sharpe, src/dsr.py formula, non-normality corrected:
          DSR = Phi((SR_d - SR0_d) sqrt(T-1) / sqrt(1 - g3 SR_d + ((g4-1)/4) SR_d^2))
          with SR0_d the expected maximum of N null trials at the same (daily)
          frequency, from the measured dispersion of daily Sharpes.
  gate 4  the same returns re-priced at 20 bps per side (gross - 0.0020 * turnover).
"""
import json, math
import numpy as np
import gates as G
import sys
sys.path.insert(0, "src")
import dsr as D

def daily_sr(r):
    r = np.asarray(r, float); r = r[np.isfinite(r)]
    s = r.std(ddof=1)
    return float("nan") if (len(r) < 30 or s == 0) else float(r.mean() / s)

def dsr_prob(r, sr0_d):
    r = np.asarray(r, float); r = r[np.isfinite(r)]
    T = len(r); sd = r.std(ddof=1)
    if T < 30 or sd == 0: return float("nan"), float("nan"), float("nan")
    sr_d = r.mean() / sd
    g3 = float(((r - r.mean()) ** 3).mean() / sd ** 3)
    g4 = float(((r - r.mean()) ** 4).mean() / sd ** 4)   # raw/Pearson kurtosis
    p, z = D.deflated_sharpe(sr_d, T, g3, g4, sr0_d)
    return p, sr_d, z

def main():
    data = G.load()
    panel = json.load(open("research/gates_panel.json"))

    # ---- per-config daily readings, all classes ----
    daily = []      # (id, class, family, sr_d, sr_ann, oos_sr_ann, sr20_ann, oos20_ann, turn, r, r20)
    pbo_cls = {}
    rho_cls = {}
    for cls in sorted(data):
        d = data[cls]
        R5 = d["gross"] - G.COST_PUB * d["turn"]
        R20 = d["gross"] - G.COST_WIDE * d["turn"]
        idx = np.array(d["dates"]); is_m = idx <= G.IS_END; oo_m = ~is_m
        pbo_cls[cls] = G.pbo_cscv(R5, S=8)
        M = np.corrcoef(R5.T); np.fill_diagonal(M, np.nan)
        rho_cls[cls] = float(np.nanmean(M))
        for j, m in enumerate(d["meta"]):
            daily.append({
                "id": m["id"], "class": cls, "family": m["family"],
                "sr_d": daily_sr(R5[:, j]),
                "sr_ann": G.sr(R5[:, j], cls), "oos_ann": G.sr(R5[oo_m, j], cls),
                "sr20_ann": G.sr(R20[:, j], cls), "oos20_ann": G.sr(R20[oo_m, j], cls),
                "turn": float(d["turn"][:, j].sum()),
            })

    sds = np.array([x["sr_d"] for x in daily], float)
    var_d = float(np.var(sds[np.isfinite(sds)], ddof=1))
    n_cfg = len(daily)
    n_eff_cls = {c: 1 + (490 - 1) * (1 - rho_cls[c]) for c in rho_cls}
    n_eff = float(sum(n_eff_cls.values()))
    sr0_n = D.expected_max_sr(var_d, n_cfg)
    sr0_e = D.expected_max_sr(var_d, max(n_eff, 2.0))
    print(f"daily-SR dispersion: var {var_d:.3e}  N {n_cfg}  N_eff {n_eff:.0f} "
          f"(rho per class {', '.join(f'{c} {rho_cls[c]:.2f}' for c in sorted(rho_cls))})")
    print(f"SR0 daily: N={n_cfg} {sr0_n:.4f} | N_eff={n_eff:.0f} {sr0_e:.4f}")

    # ---- per family: gates ----
    fams = sorted({x["family"] for x in daily})
    out = []
    print(f"\n{'family':18s} {'PBO':>6s} {'DSR p(N)':>9s} {'SR-SR0':>7s} {'SR20':>6s} {'OOS20':>6s} {'%pos20':>7s}")
    for fam in fams:
        f = [x for x in daily if x["family"] == fam]
        prow = next(r for r in panel["families"] if r["family"] == fam)
        best_id = prow["best_by_is"]["id"]
        # rebuild the best config's return series (same cost basis as validate.py)
        cls = prow["best_by_is"]["class"]; d = data[cls]
        j = next(i for i, m in enumerate(d["meta"]) if m["id"] == best_id)
        R5 = (d["gross"] - G.COST_PUB * d["turn"])[:, j]
        R20 = (d["gross"] - G.COST_WIDE * d["turn"])[:, j]
        idx = np.array(d["dates"]); oo_m = idx > G.IS_END
        p_n, sr_d, z_n = dsr_prob(R5, sr0_n)
        p_e, _, _ = dsr_prob(R5, sr0_e)
        # PBO on this family's own matrix (pooled across classes: same-class only,
        # because class calendars differ, so run per class and average the counts)
        mat = []
        for c2 in sorted({x["class"] for x in f}):
            d2 = data[c2]
            cols = [i for i, m in enumerate(d2["meta"]) if m["family"] == fam]
            mat.append((c2, G.pbo_cscv((d2["gross"] - G.COST_PUB * d2["turn"])[:, cols], S=8)))
        pbo_fam = float(np.nanmean([v for _, v in mat]))
        row = {
            "family": fam, "n": len(f),
            "pbo_by_class": dict(mat), "pbo_mean": pbo_fam,
            "best_by_is": best_id, "best_class": cls,
            "best_oos": prow["best_by_is"]["oos"], "best_folds": prow["best_by_is"]["folds"],
            "best_fold_pos": prow["best_by_is"]["fold_pos"],
            "sr0_daily_N": sr0_n, "sr0_daily_Neff": sr0_e,
            "best_sr_daily": sr_d, "dsr_prob_N": p_n, "dsr_prob_Neff": p_e,
            "sr_margin_ann_N": (sr_d - sr0_n) * math.sqrt(G.ppy(cls)),
            "best_sr20_ann": G.sr(R20, cls), "best_oos20_ann": G.sr(R20[oo_m], cls),
            "frac_positive20_oos": float(np.nanmean([x["oos20_ann"] > 0 for x in f])),
            "frac_positive5_oos": float(np.nanmean([x["oos_ann"] > 0 for x in f])),
        }
        # four gates
        row["gate1_5of6"] = row["best_fold_pos"] >= 5
        row["gate2_pbo"] = bool(pbo_fam < 0.5)
        row["gate3_dsr"] = bool(row["sr_margin_ann_N"] > 0)
        row["gate4_cost20"] = bool(row["best_sr20_ann"] > 0)
        out.append(row)
        print(f"{fam:18s} {pbo_fam:6.2f} {p_n:9.3f} {row['sr_margin_ann_N']:7.2f} "
              f"{row['best_sr20_ann']:6.2f} {row['best_oos20_ann']:6.2f} "
              f"{100*row['frac_positive20_oos']:6.0f}%")

    cv = {
        "pbo_by_class": pbo_cls,
        "mean_pairwise_corr_by_class": rho_cls,
        "n_eff_by_class": n_eff_cls, "n_eff_total": n_eff,
        "daily_sr_variance": var_d, "sr0_daily_N": sr0_n, "sr0_daily_Neff": sr0_e,
        "cost_bps_wide": G.COST_WIDE * 1e4,
        "families": out,
    }
    print("\nPBO by class:", {c: round(v, 3) for c, v in pbo_cls.items()})
    json.dump({"panel": panel, "cv": cv}, open("research/gates.json", "w"), indent=1, default=float)
    print("wrote research/gates.json")

if __name__ == "__main__":
    main()
