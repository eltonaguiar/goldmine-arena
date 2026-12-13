"""forensics.py - how close is any of this to a true edge?

Reads series_all.npz (per-config gross daily returns, turnover, positions) and
answers four questions the arena page cannot:

  1. SELECTION INFLATION - choose the top-5 per class on OOS, then run the SAME
     procedure on IS and score both books on OOS. Live money can only use the
     IS choice, so the gap between the two is the size of the illusion.
  2. RANK PERSISTENCE - Spearman IC between IS Sharpe and OOS Sharpe across
     every config in a class. If a better backtest does not predict a better
     live result, the ranking carries no information.
  3. BREAK-EVEN COST - per config, sum(gross)/sum(turnover) per side, then the
     class median: the cost at which that config nets exactly zero.
  4. GROSS->NET RETENTION - fraction of gross Sharpe surviving 5 bps/side.

Writes research/forensics.json. Measurement only; nothing is promoted.
Annualisation is sqrt(252) for every class, matching arena.json (the gates use
per-class factors, so crypto reads x1.20 higher there). Spearman IC within a
class is unaffected by the factor, being a monotone rescaling.
"""
import json, numpy as np

COST = 5e-4                      # 5 bps per side, the arena's assumption
SPLIT = "2025-01-01"             # OOS = on/after this date
CLASSES = ["EQUITY", "ETF", "CRYPTO", "FOREX", "COMMODITY"]

def sr(x):
    x = np.asarray(x, dtype=float); x = x[np.isfinite(x)]
    if x.size < 30: return float("nan")
    s = x.std(ddof=1)
    return float("nan") if s == 0 else float(x.mean() / s * np.sqrt(252))

def spearman(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b); a, b = a[ok], b[ok]
    if a.size < 10: return float("nan")
    def rank(v):
        vals, inv, cnt = np.unique(v, return_inverse=True, return_counts=True)
        order = v.argsort(); r = np.empty(v.size); r[order] = np.arange(v.size, dtype=float)
        sums = np.zeros(vals.size); np.add.at(sums, inv, r)
        return (sums / cnt)[inv]
    return float(np.corrcoef(rank(a), rank(b))[0, 1])

z = np.load("series_all.npz", allow_pickle=True)
out = {"cost_per_side": COST, "split": SPLIT, "annualisation": 252,
       "classes": {}, "pooled": {}, "combined": {}}
all_is, all_oos = [], []
book_oos_ooschosen, book_oos_ischosen = [], []

for c in CLASSES:
    dates = np.asarray(z[c + "__dates"])
    gross = np.asarray(z[c + "__gross"], dtype=float)
    turn  = np.asarray(z[c + "__turn"],  dtype=float)
    meta  = [json.loads(m) for m in z[c + "__meta"]]
    T, N = gross.shape
    is_mask, oos_mask = dates < SPLIT, dates >= SPLIT
    net = gross - turn * COST

    is_sr  = np.array([sr(gross[is_mask, j]) for j in range(N)])
    is_net = np.array([sr(net[is_mask,   j]) for j in range(N)])
    oos_sr = np.array([sr(net[oos_mask,  j]) for j in range(N)])
    oos_gr = np.array([sr(gross[oos_mask, j]) for j in range(N)])
    all_is.append(is_sr); all_oos.append(oos_sr)

    # per-config break-even and annual turnover; class medians (NOT summed over configs)
    be = np.array([ (np.nansum(gross[:, j]) / np.nansum(turn[:, j]))
                    if np.nansum(turn[:, j]) > 0 else np.nan for j in range(N) ])
    ty = np.array([ np.nanmean(turn[:, j]) * 252 for j in range(N) ])
    be_med, be_p90 = float(np.nanmedian(be)), float(np.nanpercentile(be, 90))

    k = 5
    top_oos = np.argsort(-np.nan_to_num(oos_sr, nan=-9))[:k]
    top_is  = np.argsort(-np.nan_to_num(is_net,  nan=-9))[:k]
    oos_book_oos = sr(net[oos_mask][:, top_oos].mean(axis=1))
    oos_book_is  = sr(net[oos_mask][:, top_is ].mean(axis=1))
    book_oos_ooschosen.append(net[oos_mask][:, top_oos].mean(axis=1))
    book_oos_ischosen.append(net[oos_mask][:, top_is ].mean(axis=1))

    med_g, med_n = float(np.nanmedian(oos_gr)), float(np.nanmedian(oos_sr))
    out["classes"][c] = {
        "configs": N, "bars": int(T), "is_bars": int(is_mask.sum()), "oos_bars": int(oos_mask.sum()),
        "median_gross_sr_oos": round(med_g, 3),
        "median_net_sr_oos": round(med_n, 3),
        "median_net_sr_is": round(float(np.nanmedian(is_net)), 3),
        "retention": round(med_n / med_g, 3) if med_g > 0 else None,
        "breakeven_cost_bps_median": round(be_med * 1e4, 2),
        "breakeven_cost_bps_p90": round(be_p90 * 1e4, 2),
        "turnover_x_yr_median": round(float(np.nanmedian(ty)), 1),
        "rank_ic_gross": round(spearman(is_sr, oos_sr), 3),
        "rank_ic_net":   round(spearman(is_net, oos_sr), 3),
        "book_oos_chosen_oos": round(oos_book_oos, 3),
        "book_is_chosen_oos":  round(oos_book_is, 3),
        "selection_gap": round(oos_book_oos - oos_book_is, 3),
        "pct_cost_killed": round(float(np.mean((oos_gr > 0) & (oos_sr < 0))), 3),
        "pct_no_edge": round(float(np.mean((oos_gr <= 0) & (oos_sr <= 0))), 3),
        "top5_oos": [meta[i]["id"] for i in top_oos],
        "top5_is":  [meta[i]["id"] for i in top_is],
    }

all_is = np.concatenate(all_is); all_oos = np.concatenate(all_oos)
ok = np.isfinite(all_is) & np.isfinite(all_oos)
q = np.nanquantile(all_is[ok], 0.75)
out["pooled"] = {
    "configs": int(all_is.size),
    "rank_ic_gross": round(spearman(all_is, all_oos), 3),
    "pct_oos_positive": round(float(np.mean(all_oos[ok] > 0)), 3),
    "p_oos_pos_given_is_topq": round(float(np.mean(all_oos[ok][all_is[ok] >= q] > 0)), 3),
    "p_oos_pos_base": round(float(np.mean(all_oos[ok] > 0)), 3),
}
# 25-leg combined book (5 per class): OOS-chosen vs IS-chosen, scored on OOS
n = min(len(b) for b in book_oos_ooschosen)
comb_oos = np.mean([b[:n] for b in book_oos_ooschosen], axis=0)
comb_is  = np.mean([b[:n] for b in book_oos_ischosen],  axis=0)
out["combined"] = {
    "legs_oos_chosen": int(sum(len(v["top5_oos"]) for v in out["classes"].values())),
    "legs_is_chosen":  int(sum(len(v["top5_is"])  for v in out["classes"].values())),
    "sr_oos_chosen": round(sr(comb_oos), 3),
    "sr_is_chosen":  round(sr(comb_is), 3),
    "inflation_x": round(sr(comb_oos) / sr(comb_is), 2) if sr(comb_is) > 0 else None,
    "cum_oos_chosen": round(float((np.prod(1 + comb_oos) - 1) * 100), 2),
    "cum_is_chosen":  round(float((np.prod(1 + comb_is)  - 1) * 100), 2),
    "retention_vs_oos_chosen": round(sr(comb_is) / sr(comb_oos), 3) if sr(comb_oos) > 0 else None,
}

json.dump(out, open("research/forensics.json", "w"), indent=1)

print(f"{'class':10} {'grossSR':>8} {'netSR':>7} {'retain':>7} {'BEbps':>7} {'turn/yr':>8} {'ICgr':>6} {'ICnet':>6} {'OOSch':>7} {'ISch':>7}")
for c, v in out["classes"].items():
    print(f"{c:10} {v['median_gross_sr_oos']:>8.3f} {v['median_net_sr_oos']:>7.3f} "
          f"{(v['retention'] or 0):>7.2f} {v['breakeven_cost_bps_median']:>7.2f} "
          f"{v['turnover_x_yr_median']:>8.1f} {v['rank_ic_gross']:>6.3f} {v['rank_ic_net']:>6.3f} "
          f"{v['book_oos_chosen_oos']:>7.2f} {v['book_is_chosen_oos']:>7.2f}")
print("pooled:", out["pooled"])
print("combined:", out["combined"])
