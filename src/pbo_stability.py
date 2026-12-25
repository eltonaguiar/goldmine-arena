"""Block-count sensitivity of the PBO gate (gate 2), for every family.

PBO in gates.py is CSCV with S=8 blocks (cv_validate.py). A family whose PBO is
near 0.50 can read "pass" or "fail" depending only on the block count, so a
single S=8 reading is not a margin. This script recomputes the same statistic
for S=4, 6, 8, 10, 12 on the identical return matrix (same rules, same costs,
same split, per class then config-weighted) for ALL 8 families, and records for
each family how many block counts put PBO below 0.50.

History: this script used to be hardcoded to `FAM = "Trend"` and was never run by
refresh.sh, so research/pbo-stability.json sat at the 2026-12-23 build while
gates.json moved on; and when MomentumRotation first cleared all four gates
(2026-12-25) it had no stability reading at all. It now reads the family list
from series_all.npz, writes every family, and refresh.sh runs it after
cv_validate.py so the file can never quote an older build. verify_numbers.py
checks the S=8 value against research/gates.json.

Output (research/pbo-stability.json):
  families.<Family>.cscv.<S>.pbo         config-weighted mean per-class PBO
  families.<Family>.splits_below_050      e.g. "4 of 5"
  families.<Family>.below_050_at_s        list of S where PBO < 0.50
  families.<Family>.clears_all_four       gate flags from research/gates.json
  top-level family/cscv/splits_below_050  legacy keys for Trend (or first 4/4 family)
"""
import datetime
import json
import os
import numpy as np
import gates as G

COST = G.COST_PUB
BLOCK_COUNTS = (4, 6, 8, 10, 12)


def pbo_for_family(panel, fam, S):
    """Config-weighted mean of per-class CSCV PBO for one family at S blocks."""
    vals, ws = [], []
    for cls, p in panel.items():
        net = p["gross"] - p["turn"] * COST
        cols = [j for j, m in enumerate(p["meta"]) if m["family"] == fam]
        if not cols:
            continue
        vals.append(G.pbo_cscv(net[:, cols], S))
        ws.append(len(cols))
    return float(np.average(vals, weights=ws)), [float(v) for v in vals], ws


def main():
    panel = G.load("series_all.npz")
    generated = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ")
    fams = sorted({m["family"] for p in panel.values() for m in p["meta"]})

    gates_flags = {}
    if os.path.exists("research/gates.json"):
        try:
            Gj = json.load(open("research/gates.json"))
            for f in Gj["cv"]["families"]:
                gates_flags[f["family"]] = {
                    "gate1_5of6": bool(f["gate1_5of6"]), "gate2_pbo": bool(f["gate2_pbo"]),
                    "gate3_dsr": bool(f["gate3_dsr"]), "gate4_cost20": bool(f["gate4_cost20"]),
                    "pbo_mean_s8": float(f["pbo_mean"]),
                }
        except Exception as exc:  # pragma: no cover - gates.json is written just before
            print(f"pbo_stability: could not read research/gates.json ({exc})")

    out = {
        "generated_utc": generated,
        "source": "series_all.npz",
        "cost_bps_per_side": COST * 1e4,
        "block_counts": list(BLOCK_COUNTS),
        "families": {},
    }
    print("%-18s %s  below_050" % ("family", "  ".join(f"S={S:<2d}" for S in BLOCK_COUNTS)))
    for fam in fams:
        cscv = {}
        below = []
        for S in BLOCK_COUNTS:
            pbo, per_class, ws = pbo_for_family(panel, fam, S)
            cscv[str(S)] = {"pbo": round(pbo, 4),
                             "per_class": [round(v, 4) for v in per_class],
                             "configs": ws}
            if pbo < 0.5:
                below.append(S)
        gf = gates_flags.get(fam, {})
        clears = bool(gf.get("gate1_5of6") and gf.get("gate2_pbo")
                      and gf.get("gate3_dsr") and gf.get("gate4_cost20"))
        out["families"][fam] = {
            "gate2_pbo_s8": cscv["8"]["pbo"],
            "clears_all_four": clears,
            "cscv": cscv,
            "below_050_at_s": below,
            "splits_below_050_count": len(below),
            "splits_below_050": "%d of %d" % (len(below), len(BLOCK_COUNTS)),
            **gf,
        }
        print("%-18s %s  %d of %d%s" % (
            fam, "  ".join("%.4f" % cscv[str(S)]["pbo"] for S in BLOCK_COUNTS),
            len(below), len(BLOCK_COUNTS), "   <-- clears all four at S=8" if clears else ""))

    clearing = [f for f in fams if out["families"][f]["clears_all_four"]]
    out["families_clearing_all_four"] = clearing
    # Legacy top-level keys (pre-2026-12-25 schema was Trend-only): keep them pointing
    # at Trend when present, else the first family clearing all four.
    legacy_fam = "Trend" if "Trend" in out["families"] else (clearing[0] if clearing else fams[0])
    out["family"] = legacy_fam
    out["cscv"] = out["families"][legacy_fam]["cscv"]
    out["splits_below_050"] = out["families"][legacy_fam]["splits_below_050"]

    json.dump(out, open("research/pbo-stability.json", "w"), indent=1)
    print(f"wrote research/pbo-stability.json ({len(fams)} families, "
          f"all-four families: {', '.join(clearing) or 'none'})")


if __name__ == "__main__":
    main()
