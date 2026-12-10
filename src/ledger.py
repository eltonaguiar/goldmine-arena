"""Rebuild the 'backtest round-trips' ledger from the engine itself.

Rows are simulated trades on historical bars, derived from the same signal
functions the arena uses. Nothing here is an executed trade.
"""
import json, pandas as pd, numpy as np
import arena as A

def fn_for(fam, p):
    if fam == "Trend":      return lambda df: A.sig_trend(df, p["fast"], p["slow"])
    if fam == "Breakout":   return lambda df: A.sig_break(df, p["entry"], p["exit"])
    if fam == "MeanReversion": return lambda df: A.sig_mr(df, p["rsi"], p["buy"], p["exit"], p["hold"])
    if fam == "MACD":       return lambda df: A.sig_macd(df, p["fast"], p["slow"], p["signal"])
    if fam == "BollBreak":  return lambda df: A.sig_boll_break(df, p["n"], p["k"])
    if fam == "BollRev":    return lambda df: A.sig_boll_rev(df, p["n"], p["k"], p["hold"])
    if fam == "VolTarget":  return lambda df: A.sig_voltarget(df, p["fast"], p["slow"], p["target"])
    return None

def round_trips(df, pos, sym, limit=8):
    out, in_i = [], None
    v = pos.values
    idx = pos.index
    for i in range(len(v)):
        if in_i is None and v[i] > 0:
            in_i = i
        elif in_i is not None and v[i] <= 0:
            e_i, x_i = in_i, i
            epx = float(df["open"].iloc[e_i]); xpx = float(df["open"].iloc[x_i])
            out.append({"symbol": sym,
                        "entry": str(idx[e_i].date()), "exit": str(idx[x_i].date()),
                        "entry_px": round(epx, 4), "exit_px": round(xpx, 4),
                        "ret": round((xpx / epx - 1) * 100, 2),
                        "days": int((idx[x_i] - idx[e_i]).days)})
            in_i = None
    return out[-limit:]

def main():
    data = A.load()
    arena = json.load(open("arena.json"))
    P = sorted(arena["portfolios"], key=lambda r: r["score"], reverse=True)
    # top 12 distinct configs, preferring one per class for variety
    picks, seen = [], set()
    for r in P:
        key = (r["class"], r["family"])
        if key in seen: continue
        if r["family"] == "MomentumRotation": continue
        seen.add(key); picks.append(r)
        if len(picks) >= 12: break
    ledger = []
    cache = {}
    for r in picks:
        cls = r["class"]
        if cls not in cache:
            cache[cls] = A.class_frames(data, cls)
        syms, px = cache[cls]
        f = fn_for(r["family"], r["params"])
        if f is None: continue
        trades = []
        for s in syms:
            df = px[s]
            sig = f(df)
            # fill at next bar's open: shift the signal one bar from the close it used
            pos = sig.shift(1).fillna(0)
            trades += round_trips(df, pos, s, limit=4)
        trades = sorted(trades, key=lambda t: t["entry"], reverse=True)[:15]
        ledger.append({"id": r["id"], "class": cls, "family": r["family"],
                       "params": r["params"], "trades": trades})
    json.dump(ledger, open("ledger.json", "w"), indent=1)
    print("ledger.json", len(ledger), "portfolios,", sum(len(l["trades"]) for l in ledger), "round-trips")

if __name__ == "__main__":
    main()
