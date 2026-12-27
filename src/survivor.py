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
    ex_panel_ends = {}
    for sym, cls in DROPS.items():
        suf = "_ex" + sym.replace("-", "").replace("=", "").replace(".", "")
        try:
            ex = G.load("series_all%s.npz" % suf)
        except FileNotFoundError:
            print("MISSING series_all%s.npz - run arena.py with GM_EXCLUDE=%s" % (suf, sym)); continue
        ex_panel_ends[sym] = {c: str(ex[c]["dates"][-1]) for c in ex}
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
    try:
        arena_gen = json.load(open("arena.json")).get("generated_utc", "unknown")
    except (OSError, ValueError):
        arena_gen = "unknown"
    out = {"generated_utc": __import__("datetime").datetime.now(__import__("datetime").UTC).isoformat(timespec="seconds"),
           "arena_generated_utc": arena_gen,
           "baseline_ends": {c: str(base[c]["dates"][-1]) for c in base},
           "ex_panel_ends": ex_panel_ends,
           "is_end": IS_END, "cost_bps_per_side": G.COST_PUB * 1e4, "note": "net of 5 bps/side, per-class annualisation, Sharpe on bars after IS_END",
           "baseline": {"n": len(v0), "median_oos": round(float(np.median(v0)), 3),
                        "pos_frac": round(float(np.mean([x > 0 for x in v0])), 3)},
           "best_by_is": {c: {"family": v["key"][1], "params": json.loads(v["key"][2]), "is": v["is"], "oos": v["oos"]} for c, v in picks.items()},
           "classes": rows, "roster_without": roster, "detail": detail}
    json.dump(out, open("research/survivorship.json", "w"), indent=1)
    open("research/survivorship.md", "w", encoding="utf-8").write(render_md(out))
    print("baseline n %d OOS median %+.3f %d%% positive" % (len(v0), np.median(v0), round(100 * np.mean([x > 0 for x in v0]))))
    print("wrote research/survivorship.json and research/survivorship.md")


def render_md(out):
    """Markdown write-up generated from the same dict as survivorship.json.

    Added 2026-12-27: the .md used to be written by hand, so after the 2026-12-13 run
    it froze while the .json and the arena moved on (it still described the 2026-12-13
    readings and the old 2026-12-11 PBO table). Every number below comes from `out`.
    """
    b = out["baseline"]
    lines = []
    A = lines.append
    A("# Survivorship sensitivity — how much of the arena's edge is one name?")
    A("")
    A(f"Generated **{out['generated_utc']}** by `survivor.py` (-> `research/survivorship.json`, this file). "
      "Roster unchanged (2,450 configs, 5 classes, 8 families, FROZEN). No parameter re-selected anywhere: "
      "same grid, same rules, fills at the next open, 5 bps/side, OOS = bars after 2024-12-31, Sharpe "
      "annualised per class (365 crypto, 260 FX, 252 otherwise).")
    A("")
    A("`audit.md` HIGH: the universe is 25 names hand-picked in 2026, so an EQUITY leaderboard can be "
      "NVDA-shaped. This measures the narrow, testable part of that: **delete the class's best-performing "
      "symbol and rebuild the whole roster.**")
    A("")
    A("Method. `arena.py` has two env hooks (`GM_EXCLUDE`, `GM_SUFFIX`); the roster is rebuilt once per "
      "deleted winner, writing `arena_ex*.json` / `series_all_ex*.npz` and leaving the baseline artifacts "
      "untouched. `survivor_refresh.py` rebuilds any ex panel whose last closed date is behind the baseline, "
      "then runs `survivor.py`, which scores every config from the gross-returns and turnover matrices "
      "(configs matched by (class, family, params), not by id).")
    A("")
    if out.get("baseline_ends"):
        A("Panel last closed bars (baseline): " + ", ".join(f"{c} {d}" for c, d in sorted(out["baseline_ends"].items())) + ".")
        ex_ends = out.get("ex_panel_ends") or {}
        same = all(v == out["baseline_ends"] for v in ex_ends.values())
        A(f"Leave-one-out panels rebuilt on the same bars: **{'yes' if same else 'NO — one or more panels are behind the baseline'}** "
          f"(arena generated {out.get('arena_generated_utc', 'unknown')}).")
    A("")
    A("## Family-level out-of-sample median Sharpe, with and without the class winner")
    A("")
    A("| dropped | class | configs | OOS median | without it | delta | configs flipping + → − |")
    A("|---|---|---|---|---|---|---|")
    A(f"| — (baseline) | all | {b['n']} | **{b['median_oos']:+.3f}** | — | — | — |")
    for c in out.get("classes", []):
        A(f"| {c['dropped']} | {c['class']} | {c['n']} | {c['base_median_oos']:+.3f} | "
          f"{c['drop_median_oos']:+.3f} | **{c['delta']:+.3f}** | {c['pos_to_neg']} |")
    A("")
    A("Roster-wide OOS median without each winner:")
    for r in out.get("roster_without", []):
        A(f"- without {r['dropped']}: n {r['n']}, OOS median {r['median_oos']:+.3f}, {100 * r['pos_frac']:.1f}% positive")
    A(f"- baseline: n {b['n']}, OOS median {b['median_oos']:+.3f}, {100 * b['pos_frac']:.1f}% positive")
    A("")
    A("## What the reader would actually have picked")
    A("")
    A("Best-by-IS config per class, then the same config with the class winner deleted:")
    A("")
    A("| class | config | IS | OOS | OOS without winner | delta |")
    A("|---|---|---|---|---|---|")
    for sym, det in out.get("detail", {}).items():
        pk = det["pick"]
        A(f"| {DROPS.get(sym, '')} | {pk.get('family', '')} {json.dumps(pk.get('params', {}), sort_keys=True)} | "
          f"{pk['is']:+.3f} | {pk['oos_base']:+.3f} | {pk['oos_without']:+.3f} (no {sym}) | {pk['delta']:+.3f} |")
    A("")
    A("## What this does and does not settle")
    A("")
    A("- Does settle: whether the roster's out-of-sample median Sharpe, or the best-by-IS pick, "
      "depends on any single symbol. The per-class deltas above are the worst-case single-name hits.")
    A("- Does not settle: the universe is still 25 names chosen in 2026. No delisted names, no S&P/ETF "
      "membership history. A point-in-time universe remains the open HIGH item and the condition for "
      "unfreezing QUEUE 1–12 (`research/pit-feasibility.md`).")
    A("")
    A("Artifacts: `survivor_refresh.py`, `survivor.py`, `research/survivorship.json`, "
      "`research/survivorship.md`, `series_all_ex*.npz`, `arena_ex*.json`.")
    A("")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
