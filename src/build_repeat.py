"""build_repeat.py - rebuild repeat.html from arena.json + series_all.npz + data/*.csv.

The repeat-winners page was generated on 2026-12-11 from the retired 4,330-config
roster (573 repeat winners, ids that no longer exist or now mean different
parameters) and had no generator in the repo. This script recomputes every number
it embeds from the current artifacts the refresh already produces:

  arena.json      - id, class, family, params, total, cagr, sharpe, max_dd
  series_all.npz  - per-class gross daily returns, turnover, positions, dates
  data/<SYM>.csv  - class equal-weight buy-and-hold benchmark

Rule (same as the page's own footnote):
  repeat winner = positive in BOTH halves of the window
                    AND positive in at least (n_years - 1) calendar years
                    AND at least 20 picks (round trips)
                    AND profitable on at least half the symbols in its class

Writes repeat.html (the HTML/CSS/JS template is kept verbatim from the
2026-12-11 page; only the embedded `const D = {...}` data line is replaced, plus
the hard-coded family name in the verdict sentence is taken from the data).
"""
import datetime as dt
import json
import math

import numpy as np
import pandas as pd

import engine as E

COST = 0.0005


def _json(x):
    return json.dumps(x, separators=(", ", ": "), default=float)


def main():
    A = json.load(open("arena.json"))
    z = np.load("series_all.npz", allow_pickle=False)
    P = A["portfolios"]
    by_id = {p["id"]: p for p in P}
    counts = A["counts"]
    n_total = counts["total"]

    per = {}   # id -> dict of repeat metrics
    for cls in E.UNIVERSE:
        if cls + "__gross" not in z.files:
            continue
        dates = [str(d) for d in z[cls + "__dates"]]
        idx = pd.to_datetime(dates)
        meta = [json.loads(m) for m in z[cls + "__meta"]]
        G = z[cls + "__gross"].astype("float64")
        TU = z[cls + "__turn"].astype("float64")
        POS = z[cls + "__pos"].astype("float64")
        n_sym = len(E.UNIVERSE[cls])
        R = G - TU * COST

        # class equal-weight buy-and-hold benchmark (costless, daily rebalanced)
        closes = []
        for s in E.UNIVERSE[cls]:
            df = pd.read_csv("data/" + s.replace("=", "_") + ".csv", index_col=0,
                              parse_dates=True).reindex(idx).ffill()
            closes.append(df["close"].astype(float))
        cl = pd.concat(closes, axis=1)
        bh_ret = cl.pct_change().mean(axis=1).fillna(0.0)
        bh_eq = (1 + bh_ret).cumprod()
        yrs = (idx[-1] - idx[0]).days / 365.25
        bh_cagr = float(bh_eq.iloc[-1] ** (1 / yrs) - 1)
        bh_sh = float(bh_ret.mean() * 252 / (bh_ret.std() * math.sqrt(252))) if bh_ret.std() > 0 else 0.0
        bh_dd = float((bh_eq / bh_eq.cummax() - 1).min())
        bh_calmar = bh_cagr / abs(bh_dd) if bh_dd else 0.0

        mid = len(dates) // 2
        for j, m in enumerate(meta):
            pid = m["id"]
            p = by_id[pid]
            r = R[:, j]
            eq = np.cumprod(1 + r)
            total = float(eq[-1] - 1)
            h1 = float(eq[mid - 1] - 1)
            h2 = float(eq[-1] / eq[mid] - 1)
            years = sorted({d[:4] for d in dates})
            pos_years = 0
            for y in years:
                mask = np.array([d[:4] == y for d in dates])
                if float(np.prod(1 + r[mask]) - 1) > 0:
                    pos_years += 1
            w = POS[:, j * n_sym:(j + 1) * n_sym]
            sym_win = 0
            trades = 0
            for si in range(n_sym):
                col = w[:, si]
                on = col > 0
                d = np.diff(np.concatenate(([0], on.astype(int), [0])))
                trades += int((d == 1).sum())
            per[pid] = {"h1": h1, "h2": h2, "total": total, "pos_years": pos_years,
                         "n_years": len(years), "trades": trades}
        # per-symbol profitability: recompute by symbol using class returns
        # (a run counts as winning when open[entry] < open/close path - use close at exit)
        for j, m in enumerate(meta):
            pid = m["id"]
            w = POS[:, j * n_sym:(j + 1) * n_sym]
            wins = 0
            for si in range(n_sym):
                col = w[:, si]
                on = col > 0
                if not on.any():
                    continue
                rr = col * cl.iloc[:, si].pct_change().fillna(0.0).values
                d_turn = np.abs(np.diff(col, prepend=0.0))
                eqs = np.cumprod(1 + rr - d_turn * COST)
                if eqs[-1] > 1.0:
                    wins += 1
            per[pid]["sym_win"] = wins
            per[pid]["n_syms"] = n_sym
            per[pid]["cls"] = cls
            per[pid]["bh_cagr"] = bh_cagr
            per[pid]["bh_sharpe"] = bh_sh
            per[pid]["bh_dd"] = bh_dd
            per[pid]["bh_calmar"] = bh_calmar

    rows = []
    for p in P:
        pid = p["id"]
        x = per[pid]
        if (x["h1"] > 0 and x["h2"] > 0 and x["pos_years"] >= x["n_years"] - 1
                and x["trades"] >= 20 and x["sym_win"] >= x["n_syms"] / 2.0):
            rows.append({
                "id": pid, "class": p["class"], "family": p["family"],
                "trades": x["trades"], "total": round(p["total"], 4),
                "cagr": round(p["cagr"], 4), "h1": round(x["h1"], 4), "h2": round(x["h2"], 4),
                "pos_years": x["pos_years"], "n_years": x["n_years"],
                "sym_win": x["sym_win"], "n_syms": x["n_syms"],
                "sharpe": round(p["sharpe"], 3), "max_dd": round(p["max_dd"], 4),
                "calmar": round(p["calmar"], 4),
            })
    rows.sort(key=lambda r: (-r["total"], r["id"]))

    med = lambda a: float(np.median(a)) if len(a) else 0.0
    classes = sorted({p["class"] for p in P})
    by_class = []
    for c in classes:
        rr = [r for r in rows if r["class"] == c]
        x = per[next(p["id"] for p in P if p["class"] == c)]
        if rr:
            by_class.append({
                "class": c, "n": len(rr),
                "cagr": round(med([r["cagr"] for r in rr]), 4),
                "bh_cagr": round(x["bh_cagr"], 4),
                "excess": round(med([r["cagr"] for r in rr]) - x["bh_cagr"], 4),
                "sharpe": round(med([r["sharpe"] for r in rr]), 3),
                "bh_sharpe": round(x["bh_sharpe"], 3),
                "max_dd": round(med([r["max_dd"] for r in rr]), 4),
                "bh_dd": round(x["bh_dd"], 4),
                "calmar": round(med([r["calmar"] for r in rr]), 3),
                "bh_calmar": round(x["bh_calmar"], 3),
                "trades": int(round(med([r["trades"] for r in rr]))),
            })
    fams = sorted({p["family"] for p in P})
    by_family = []
    for f in fams:
        allf = [p for p in P if p["family"] == f]
        rf = [r for r in rows if r["family"] == f]
        by_family.append({
            "family": f, "n": len(allf), "repeat": len(rf),
            "pct": round(len(rf) / len(allf), 4) if allf else 0.0,
            "trades": int(round(med([per[p["id"]]["trades"] for p in allf]))),
            "total": round(med([p["total"] for p in allf]), 4),
        })

    hs = [(per[p["id"]]["h1"], per[p["id"]]["h2"]) for p in P]
    h1 = np.array([a for a, _ in hs])
    h2 = np.array([b for _, b in hs])
    split = {
        "base": round(float((h2 > 0).mean()), 4),
        "p_win_given_win": round(float((h2[h1 > 0] > 0).mean()), 4) if (h1 > 0).any() else 0.0,
        "p_win_given_loss": round(float((h2[h1 <= 0] > 0).mean()), 4) if (h1 <= 0).any() else 0.0,
        "corr": round(float(np.corrcoef(h1, h2)[0, 1]), 4),
    }
    top_rep_fam = max(by_family, key=lambda f: f["repeat"])["family"] if rows else ""

    D = {
        "generated_utc": A["generated_utc"].replace("+00:00", "Z"),
        "n_total": n_total, "n_rep": len(rows), "split": split,
        "by_class": by_class, "by_family": by_family, "rows": rows,
    }

    h = open("repeat.html", encoding="utf-8").read()
    i = h.find("const D = ")
    j = h.find(";\n", i)
    if i < 0 or j < 0:
        raise SystemExit("repeat.html: could not find the embedded const D line")
    pre, post = h[:i], h[j:]
    new = pre + "const D = " + _json(D) + post
    open("repeat.html", "w", encoding="utf-8").write(new)
    print("wrote repeat.html: %d portfolios, %d repeat winners, split corr %.4f, top repeat family %s (%d)"
          % (n_total, len(rows), split["corr"], top_rep_fam, max(f["repeat"] for f in by_family)))


if __name__ == "__main__":
    main()
