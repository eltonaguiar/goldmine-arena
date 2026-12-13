"""Is the one family that clears all four gates today clearing them, or straddling them?

Trend reads PBO 0.4914 against a 0.50 cut-off - a 0.0086 margin. PBO in gates.py is CSCV
with S=8 blocks. This recomputes the same statistic for S=4,6,8,10,12 on the identical
return matrix (same rules, same costs, same split, per class then config-weighted), so a
reader can see whether the reading is a property of the family or of the block count.
"""
import json, numpy as np, gates as G

FAM = "Trend"
COST = G.COST_PUB

def main():
    panel = G.load("series_all.npz")
    out = {"family": FAM, "cost_bps_per_side": COST * 1e4, "cscv": {}}
    print("%-4s %-8s %s" % ("S", "PBO", "per class"))
    for S in (4, 6, 8, 10, 12):
        vals, ws = [], []
        for cls, p in panel.items():
            net = p["gross"] - p["turn"] * COST
            cols = [j for j, m in enumerate(p["meta"]) if m["family"] == FAM]
            if not cols: continue
            vals.append(G.pbo_cscv(net[:, cols], S)); ws.append(len(cols))
        pbo = float(np.average(vals, weights=ws))
        out["cscv"][str(S)] = {"pbo": round(pbo, 4), "per_class": [round(v, 4) for v in vals], "configs": ws}
        print("%-4d %-8.4f %s" % (S, pbo, [round(v, 3) for v in vals]))
    ok = sum(1 for v in out["cscv"].values() if v["pbo"] < 0.5)
    out["splits_below_050"] = "%d of %d" % (ok, len(out["cscv"]))
    print("PBO below 0.50 in", out["splits_below_050"], "block counts")
    json.dump(out, open("research/pbo-stability.json", "w"), indent=1)

if __name__ == "__main__":
    main()
