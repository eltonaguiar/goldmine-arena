"""validate.py - gate panel for the frozen arena roster (2,450 configs, 8 families).

Every reading is recomputed from series_all.npz (gross daily returns, turnover and
position weights written by arena.py). Nothing here reads a cached result.

Reported per family: in-sample and out-of-sample Sharpe, trade count (entries
counted from the position matrix), and the purged 6-fold result for the config
that the leaderboard would pick (highest in-sample Sharpe).

Out-of-sample = bars after 2024-12-31. Sharpe annualised per class
(365 crypto, 260 FX, 252 else). 5 bps per side.
"""
import json, math
import numpy as np
import gates as G

def main():
    data = G.load()
    panel = []
    for cls in sorted(data):
        rows, R, is_m, oo_m, fl = G.panel(data[cls])
        panel += rows
        print(f"{cls:10s} {len(rows):4d} configs  bars IS/OOS {rows[0]['is_bars']}/{rows[0]['oos_bars']}")

    fams = sorted({r["family"] for r in panel})
    print(f"\n{'family':18s} {'n':>4s} {'IS med':>7s} {'OOS med':>8s} {'%pos OOS':>8s} {'IC':>6s} "
          f"{'best-by-IS':>12s} {'IS':>6s} {'OOS':>6s} {'folds':>6s} {'trades':>7s}")
    out = []
    for fam in fams:
        f = [r for r in panel if r["family"] == fam]
        is_s = np.array([r["is"] for r in f], float)
        oo_s = np.array([r["oos"] for r in f], float)
        best = max(f, key=lambda r: (r["is"] if np.isfinite(r["is"]) else -9e9))
        ics = []
        for cls in sorted({r["class"] for r in f}):
            ff = [r for r in f if r["class"] == cls]
            ics.append(G.spearman([r["is"] for r in ff], [r["oos"] for r in ff]))
        ics = [x for x in ics if np.isfinite(x)]
        row = {
            "family": fam, "n": len(f),
            "is_median": float(np.nanmedian(is_s)), "oos_median": float(np.nanmedian(oo_s)),
            "is_pos_frac": float(np.nanmean(is_s > 0)), "oos_pos_frac": float(np.nanmean(oo_s > 0)),
            "rank_ic_mean_of_class": float(np.mean(ics)) if ics else float("nan"),
            "best_by_is": {"id": best["id"], "class": best["class"], "params": best["params"],
                           "is": best["is"], "oos": best["oos"], "folds": best["folds"],
                           "fold_pos": best["fold_pos"], "entries": best["entries"]},
            "configs_5of6": int(sum(1 for r in f if r["fold_pos"] >= 5)),
            "entries_total": int(sum(r["entries"] for r in f)),
            "entries_median": int(np.median([r["entries"] for r in f])),
        }
        out.append(row)
        print(f"{fam:18s} {row['n']:4d} {row['is_median']:7.2f} {row['oos_median']:8.2f} "
              f"{100*row['oos_pos_frac']:7.0f}% {row['rank_ic_mean_of_class']:6.2f} "
              f"{row['best_by_is']['id']:>12s} {row['best_by_is']['is']:6.2f} "
              f"{row['best_by_is']['oos']:6.2f} {row['best_by_is']['fold_pos']:3d}/6 "
              f"{row['best_by_is']['entries']:7d}")

    allis = np.array([r["is"] for r in panel], float); alloo = np.array([r["oos"] for r in panel], float)
    summary = {
        "roster": "2,450 configs / 5 classes / 8 families (frozen run A)",
        "cost_bps_per_side": G.COST_PUB * 1e4, "is_end": G.IS_END,
        "folds": G.FOLDS, "purge_bars": G.PURGE,
        "n_configs": len(panel),
        "is_median_all": float(np.nanmedian(allis)), "oos_median_all": float(np.nanmedian(alloo)),
        "is_pos_frac_all": float(np.nanmean(allis > 0)), "oos_pos_frac_all": float(np.nanmean(alloo > 0)),
        "rank_ic_all": G.spearman(list(allis), list(alloo)),
        "families": out,
    }
    print(f"\nall {len(panel)} configs: IS median {summary['is_median_all']:.2f}, OOS median "
          f"{summary['oos_median_all']:.2f}, rank IC IS->OOS {summary['rank_ic_all']:.3f}, "
          f"OOS positive {100*summary['oos_pos_frac_all']:.0f}%")
    json.dump(summary, open("research/gates_panel.json", "w"), indent=1, default=float)
    print("wrote research/gates_panel.json")

if __name__ == "__main__":
    main()
