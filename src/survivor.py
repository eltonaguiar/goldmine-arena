"""Survivorship sensitivity: how much of the arena's out-of-sample edge is one name?

audit.md HIGH: the universe is 25 names hand-picked in 2026, so a class winner can be
NVDA-shaped. This harness rebuilds the *whole* roster five times, each time deleting
the class's best-performing symbol (largest full-period total return, measured from the
cached bars), and compares per-family out-of-sample Sharpe with the baseline.

No parameter is re-selected anywhere: same grid, same rules, same costs, same split.
Reads series_all.npz (baseline) and series_all_ex<SYM>.npz (written by
`GM_EXCLUDE=<SYM> GM_SUFFIX=_ex<SYM> python3 arena.py`).
"""
import json, math
import numpy as np
import gates as G

DROPS = {"NVDA": "EQUITY", "GLD": "ETF", "BTC-USD": "CRYPTO",
         "USDJPY=X": "FOREX", "GC=F": "COMMODITY"}
IS_END = G.IS_END

def key(m): return (m["class"], m["family"], json.dumps(m["params"], sort_keys=True))

def oos_sr(panel, cost=G.COST_PUB):
    """Per-config net daily returns (gross - turnover*cost), Sharpe on bars after IS_END."""
    out = {}
    for cls, p in panel.items():
        dates = np.array(p["dates"])
        mask = dates > IS_END
        net = p["gross"][mask] - p["turn"][mask] * cost
        for j, m in enumerate(p["meta"]):
            out[key(m)] = G.sr(net[:, j], cls)
    return out

def med(d, cls=None, fam=None):
    v = [x for k, x in d.items()
         if np.isfinite(x) and (cls is None or k[0] == cls) and (fam is None or k[1] == fam)]
    return (len(v), float(np.median(v)) if v else float("nan"))

def is_sr(panel, cost=G.COST_PUB):
    """Sharpe on bars up to and including IS_END (the window a user would rank on)."""
    out = {}
    for cls, p in panel.items():
        dates = np.array(p["dates"])
        mask = dates <= IS_END
        net = p["gross"][mask] - p["turn"][mask] * cost
        for j, m in enumerate(p["meta"]):
            out[key(m)] = G.sr(net[:, j], cls)
    return out

def main():
    base = G.load("series_all.npz")
    b_sr = oos_sr(base)
    b_is = is_sr(base)
    picks = {}
    for cls in base:
        ks = [k for k in b_is if k[0] == cls and np.isfinite(b_is[k])]
        best = max(ks, key=lambda k: b_is[k])
        picks[cls] = {"key": best, "is": round(b_is[best], 3), "oos": round(b_sr.get(best, float("nan")), 3)}
        print("best-by-IS %-9s %-16s %-42s IS %+.2f OOS %+.2f"
              % (cls, best[1], best[2][:42], b_is[best], b_sr.get(best, float("nan"))))
    rows, detail = [], {}
    for sym, cls in DROPS.items():
        suf = "_ex" + sym.replace("-", "").replace("=", "").replace(".", "")
        try:
            ex = G.load("series_all%s.npz" % suf)
        except FileNotFoundError:
            print("MISSING series_all%s.npz - run arena.py with GM_EXCLUDE=%s" % (suf, sym)); continue
        e_sr = oos_sr(ex)
        n0, m0 = med(b_sr, cls=cls)
        n1, m1 = med(e_sr, cls=cls)
        common = [k for k in b_sr if k in e_sr and k[0] == cls and np.isfinite(b_sr[k]) and np.isfinite(e_sr[k])]
        flipped = sum(1 for k in common if b_sr[k] > 0 >= e_sr[k])
        unflip = sum(1 for k in common if b_sr[k] <= 0 < e_sr[k])
        fams = {}
        for f in sorted({k[1] for k in common}):
            fa = med({k: b_sr[k] for k in common}, fam=f)
            fb = med({k: e_sr[k] for k in common}, fam=f)
            fams[f] = {"n": fa[0], "base": round(fa[1], 3), "drop": round(fb[1], 3),
                       "delta": round(fb[1] - fa[1], 3)}
        rows.append({"dropped": sym, "class": cls, "n": n1,
                     "base_median_oos": round(m0, 3), "drop_median_oos": round(m1, 3),
                     "delta": round(m1 - m0, 3),
                     "pos_to_neg": flipped, "neg_to_pos": unflip, "compared": len(common),
                     "families": fams})
        pk = picks[cls]["key"]
        pick_after = e_sr.get(pk, float("nan"))
        detail[sym] = {"n": n1, "median": round(m1, 3), "pos_frac": round(float(np.mean([e_sr[k] > 0 for k in common])), 3),
                       "pick": {"family": pk[1], "params": json.loads(pk[2]),
                                "is": picks[cls]["is"], "oos_base": picks[cls]["oos"],
                                "oos_without": round(float(pick_after), 3),
                                "delta": round(float(pick_after) - picks[cls]["oos"], 3)}}
        print("   its best-by-IS %s %s: OOS %+.2f -> %+.2f"
              % (pk[1], pk[2][:34], picks[cls]["oos"], pick_after))
        print("%-9s %-9s OOS median %+.3f -> %+.3f (%+.3f)  %d/%d configs flip + -> -"
              % (sym, cls, m0, m1, m1 - m0, flipped, len(common)))

    # how the widely-quoted roster figure moves when each winner is gone
    roster = []
    for sym in DROPS:
        suf = "_ex" + sym.replace("-", "").replace("=", "").replace(".", "")
        try: p = G.load("series_all%s.npz" % suf)
        except FileNotFoundError: continue
        s = oos_sr(p)
        v = [x for x in s.values() if np.isfinite(x)]
        roster.append({"dropped": sym, "n": len(v), "median_oos": round(float(np.median(v)), 3),
                       "pos_frac": round(float(np.mean([x > 0 for x in v])), 3)})
        print("   roster without %-9s n %d  OOS median %+.3f  %d%% positive"
              % (sym, len(v), np.median(v), round(100 * np.mean([x > 0 for x in v]))))
    v0 = [x for x in b_sr.values() if np.isfinite(x)]
    out = {"generated_utc": __import__("datetime").datetime.now(__import__("datetime").UTC).isoformat(timespec="seconds"),
           "is_end": IS_END, "cost_bps_per_side": G.COST_PUB * 1e4, "note": "net of 5 bps/side, per-class annualisation, Sharpe on bars after IS_END",
           "baseline": {"n": len(v0), "median_oos": round(float(np.median(v0)), 3),
                        "pos_frac": round(float(np.mean([x > 0 for x in v0])), 3)},
           "best_by_is": {c: {"family": v["key"][1], "params": json.loads(v["key"][2]), "is": v["is"], "oos": v["oos"]} for c, v in picks.items()},
           "classes": rows, "roster_without": roster, "detail": detail}
    json.dump(out, open("research/survivorship.json", "w"), indent=1)
    print("baseline n %d OOS median %+.3f %d%% positive" % (len(v0), np.median(v0), round(100 * np.mean([x > 0 for x in v0]))))
    print("wrote research/survivorship.json")

if __name__ == "__main__":
    main()
