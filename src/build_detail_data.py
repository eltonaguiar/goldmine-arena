"""build_detail_data.py - rebuild data/index.json and data/dNNN.json from the current arena.

The per-portfolio detail pages (portfolio.html?id=..., portfolios.html) read
data/index.json (meta for every id, calendar per class, id -> chunk map) and
data/dNNN.json (per-symbol trade lists for 60 portfolios each). Those files were
written on 2026-12-11 for the retired 4,330-config / 3,880-id roster: ids pointed
at different parameter sets, 2,197 of the current 2,450 ids were missing and
3,627 stale ids remained.

Everything here comes from artifacts the refresh already produces:

  arena.json        - portfolio list (id, class, family, params, total, cagr,
                       sharpe, max_dd), classes, counts, generated_utc
  series_all.npz   - per-class meta (same order as arena.py's grids), position
                       matrices (T x n_configs*n_symbols; weights in [0, 1]) and
                       dates
  data/<SYM>.csv    - the same daily bars arena.py reads (open, close)

Trade convention (same as the pages promise): a signal read on a closed bar is
held from the next bar's open; a "round trip" is one consecutive run of
position > 0 for one symbol; entry price = open of the first bar held, exit
price = open of the first bar no longer held (open trades: close of the last
bar held).  ``w`` is the mean position weight over the run.
"""
import datetime as dt
import json
import math
import os

import numpy as np
import pandas as pd

import engine as E

CHUNK = 60
COST = 0.0005


def _load_npz(path="series_all.npz"):
    z = np.load(path, allow_pickle=False)
    out = {}
    for cls in E.UNIVERSE:
        key = cls + "__dates"
        if key not in z.files:
            continue
        out[cls] = {
            "dates": [str(d) for d in z[cls + "__dates"]],
            "meta": [json.loads(m) for m in z[cls + "__meta"]],
            "pos": z[cls + "__pos"].astype("float64"),
        }
    return out


def _prices(cls, dates):
    """Open and last close per symbol aligned to the arena's date list."""
    opens, closes = {}, {}
    for s in E.UNIVERSE[cls]:
        p = os.path.join("data", s.replace("=", "_") + ".csv")
        if not os.path.exists(p):
            raise FileNotFoundError("price cache missing: %s" % p)
        df = pd.read_csv(p, index_col=0, parse_dates=True).reindex(pd.to_datetime(dates))
        df = df.ffill()
        opens[s] = df["open"].astype(float).values
        closes[s] = df["close"].astype(float).values
    return opens, closes


def _runs(col):
    """[(start, end)] inclusive index ranges where col > 0."""
    on = col > 0
    if not on.any():
        return []
    d = np.diff(np.concatenate(([0], on.astype(int), [0])))
    starts = np.where(d == 1)[0]
    ends = np.where(d == -1)[0] - 1
    return list(zip(starts.tolist(), ends.tolist()))


def _trades_for(cfg_pos, syms, opens, closes):
    """Per-symbol trade list and open-position list for one config's weight block.

    cfg_pos: T x n_syms array of weights in [0, 1] (the arena's position matrix).
    The arena book is the mean across the class's symbols, so a symbol's share of
    the book is weight / n_syms; that is the weight stored, so a reader sees a
    100% binary position as 1/n_syms (16.7% for a 6-symbol class).
    Returns (trades, positions) in the shape portfolio.html reads:
      trades   [si, entry_bar, exit_bar, entry_px, exit_px, is_open, weight]
               (exit_bar = -1 for an open trade; entry at open of first held bar,
               exit at open of the first bar no longer held)
      positions[si, weight, entry_date, entry_px, last_px, unrealised_net_pct]
    """
    T = cfg_pos.shape[0]
    n_sym = len(syms)
    trades, positions = [], []
    for si, s in enumerate(syms):
        w = cfg_pos[:, si]
        for a, b in _runs(w):
            ep = float(opens[s][a])
            if ep <= 0:
                continue
            wbar = float(w[a:b + 1].mean()) / n_sym
            is_open = (b == T - 1)
            if is_open:
                last = float(closes[s][b])
                trades.append([si, a, -1, round(ep, 4), round(last, 4), 1, round(wbar, 4)])
                positions.append([si, round(wbar, 4), a, round(ep, 4), round(last, 4),
                                  round(last / ep - 1.0 - 2 * COST, 4)])
            else:
                xp = float(opens[s][b + 1])
                trades.append([si, a, b + 1, round(ep, 4), round(xp, 4), 0, round(wbar, 4)])
    return trades, positions


def main():
    A = json.load(open("arena.json"))
    Z = _load_npz()
    portfolios = A["portfolios"]
    by_id = {p["id"]: p for p in portfolios}

    cal = {}
    meta = {}
    chunk_of = {}
    pdata = {}
    for cls in sorted(Z):
        zp = Z[cls]
        dates = zp["dates"]
        cal[cls] = dates
        opens, closes = _prices(cls, dates)
        n_cfg = len(zp["meta"])
        n_sym = len(E.UNIVERSE[cls])
        if zp["pos"].shape != (len(dates), n_cfg * n_sym):
            raise SystemExit("pos matrix shape %s does not match %dx%dx%d"
                             % (zp["pos"].shape, len(dates), n_cfg, n_sym))
        for j, m in enumerate(zp["meta"]):
            pid = m["id"]
            if pid not in by_id:
                raise SystemExit("npz config %s not in arena.json" % pid)
            p = by_id[pid]
            cfg_pos = zp["pos"][:, j * n_sym:(j + 1) * n_sym]
            trades, positions = _trades_for(cfg_pos, E.UNIVERSE[cls], opens, closes)
            # entry date of each open position = date of the first held bar
            for q in positions:
                q[2] = dates[q[2]]
            pdata[pid] = {"s": list(E.UNIVERSE[cls]), "t": trades,
                           "pos": positions, "tot": round(p["total"], 4)}
            meta[pid] = {"c": p["class"], "f": p["family"], "pr": p["params"],
                          "tot": round(p["total"], 4), "cagr": round(p["cagr"], 4),
                          "sh": round(p["sharpe"], 3), "dd": round(p["max_dd"], 4)}

    # chunk in arena.json order (score desc), CHUNK per file; remove stale chunks
    ids = [p["id"] for p in portfolios]
    for i in range(0, len(ids), CHUNK):
        name = "d%03d" % (i // CHUNK)
        block = ids[i:i + CHUNK]
        for pid in block:
            chunk_of[pid] = name
        doc = {"p": {pid: pdata[pid] for pid in block}}
        with open(os.path.join("data", name + ".json"), "w", encoding="utf-8") as f:
            json.dump(doc, f, separators=(",", ":"))
    keep = {"d%03d" % (i // CHUNK) for i in range(0, len(ids), CHUNK)}
    for fn in sorted(os.listdir("data")):
        if fn.startswith("d") and fn.endswith(".json") and fn[:-5] not in keep:
            os.remove(os.path.join("data", fn))

    idx = {
        "generated_utc": A["generated_utc"].replace("+00:00", "Z"),
        "cost_bps": round(COST * 1e4, 4),
        "cal": cal,
        "chunk_of": chunk_of,
        "n": len(ids),
        "meta": meta,
    }
    with open("data/index.json", "w", encoding="utf-8") as f:
        json.dump(idx, f, separators=(",", ":"))
    n_tr = sum(len(v["t"]) for v in pdata.values())
    print("wrote data/index.json (%d ids, %d chunks) and %d trades"
          % (len(ids), len(keep), n_tr))


if __name__ == "__main__":
    main()
