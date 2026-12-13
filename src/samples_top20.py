"""samples_top20.py - write samples/arena_top20.json from arena.json + research/gates.json.

The top-20 rows are the 20 highest raw-Sharpe portfolios of the current roster, with the
fields a reader needs to judge them. PBO is attached at the granularity it is actually
measured: CSCV over a class's 490 trials, and the mean of those per-class runs within a
family. There is no per-portfolio PBO in this build - a row carries its class and family
reading, labelled as such, so nobody reads a class statistic as a single-config result.
"""
import json, os, time

BASE = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())

def main():
    arena = json.load(open("arena.json"))
    gates = json.load(open("research/gates.json"))
    cv = gates["cv"]
    pbo_class = cv["pbo_by_class"]
    pbo_family = {f["family"]: f["pbo_mean"] for f in cv["families"]}
    gate_family = {f["family"]: {"gate1_5of6": f["gate1_5of6"], "gate2_pbo": f["gate2_pbo"],
                                 "gate3_dsr": f["gate3_dsr"], "gate4_cost20": f["gate4_cost20"]}
                   for f in cv["families"]}

    rows = sorted(arena["portfolios"], key=lambda p: -p["sharpe"])[:20]
    out_rows = []
    for r in rows:
        row = {k: r[k] for k in ["id", "class", "family", "params", "total", "cagr", "sharpe",
                                 "sortino", "vol", "max_dd", "calmar", "pf", "under_water",
                                 "tail63", "sharpe63", "score"]}
        row["pbo_class"] = round(pbo_class[r["class"]], 4)
        row["pbo_family_mean"] = round(pbo_family[r["family"]], 4)
        out_rows.append(row)

    doc = {
        "generated_utc": BASE,
        "counts": arena["counts"],
        "note": ("top 20 of %d by raw Sharpe; series/positions omitted. pbo_class is the CSCV "
                 "PBO over that class's 490 trials (8 blocks); pbo_family_mean is the mean of the "
                 "per-class runs on that family's columns. Neither is a per-portfolio PBO."
                 % arena["counts"]["total"]),
        "pbo_by_class": {k: round(v, 4) for k, v in pbo_class.items()},
        "pbo_by_family": {k: round(v, 4) for k, v in pbo_family.items()},
        "family_gates": gate_family,
        "rows": out_rows,
    }
    fam_keys = ["family", "n", "pbo_mean", "pbo_by_class", "best_by_is", "best_class", "best_oos",
                "best_fold_pos", "sr0_daily_N", "dsr_prob_N", "dsr_prob_Neff", "sr_margin_ann_N",
                "best_sr20_ann", "best_oos20_ann", "frac_positive20_oos", "frac_positive5_oos",
                "gate1_5of6", "gate2_pbo", "gate3_dsr", "gate4_cost20"]
    summary = {
        "source": "research/gates.json from validate.py + cv_validate.py (working repo root, run by refresh.sh). Those writers and their inputs (gates.py, series_all.npz) are not part of this published mirror, so this summary is copied from their output, not recomputed here.",
        "roster": gates["panel"]["roster"], "n_configs": gates["panel"]["n_configs"],
        "is_end": gates["panel"]["is_end"], "folds": gates["panel"]["folds"],
        "purge_bars": gates["panel"]["purge_bars"],
        "cost_bps_per_side": gates["panel"]["cost_bps_per_side"], "cost_bps_wide": cv["cost_bps_wide"],
        "rank_ic_all": gates["panel"]["rank_ic_all"],
        "pbo_by_class": cv["pbo_by_class"],
        "mean_pairwise_corr_by_class": cv["mean_pairwise_corr_by_class"],
        "n_eff_total": cv["n_eff_total"], "sr0_daily_N": cv["sr0_daily_N"],
        "sr0_daily_Neff": cv["sr0_daily_Neff"],
        "families_passing_all_four": sum(1 for f in cv["families"]
                                         if f["gate1_5of6"] and f["gate2_pbo"]
                                         and f["gate3_dsr"] and f["gate4_cost20"]),
        "families": [{k: f[k] for k in fam_keys} for f in cv["families"]],
    }
    os.makedirs("samples", exist_ok=True)
    json.dump(doc, open("samples/arena_top20.json", "w"), indent=1, default=float)
    json.dump(summary, open("samples/gates_summary.json", "w"), indent=1, default=float)
    print("wrote samples/arena_top20.json (%d rows) and samples/gates_summary.json" % len(out_rows))
    for r in out_rows[:5]:
        print(" %-14s %-14s sh %.3f pbo_cls %.3f pbo_fam %.3f"
              % (r["id"], r["family"], r["sharpe"], r["pbo_class"], r["pbo_family_mean"]))

if __name__ == "__main__":
    main()
