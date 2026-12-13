"""Gate harness for the frozen arena roster.

Reads series_all.npz (written by arena.py): per-config GROSS daily returns, daily
turnover and position weights, per asset class. From those it can recompute every
number the four promotion gates need without re-running the strategies:

  gate 1  purged 6-fold: is the config positive in >=5 of 6 contiguous folds?
  gate 2  CSCV PBO (Bailey/Lopez de Prado): does the in-sample winner fall below
          the out-of-sample median more than half the time?
  gate 3  deflated Sharpe (non-normality corrected, src/dsr.py): SR above the
          expected maximum of N null trials?
  gate 4  cost sensitivity: does it stay positive at 20 bps per side?

Conventions (unchanged, audit-enforced): signals from closed bars only, fills at
the next bar's open (arena.py earns the overnight gap on yesterday's position and
the intraday move on today's), 5 bps per side at the published setting, and
out-of-sample = bars after 2024-12-31. Sharpe is annualised per class
(365 crypto, 260 FX, 252 otherwise) - audit.md MED finding, applied HERE only;
arena.json still uses sqrt(252) for every class, so its Sharpes are not identical
to these by construction (crypto x1.203, FX x1.016).
"""
import json, math, itertools, sys
import numpy as np

PPY = {"CRYPTO": 365.0, "FOREX": 260.0}
IS_END = "2024-12-31"
PURGE = 5          # bars dropped at every fold boundary
FOLDS = 6
COST_PUB = 0.0005  # 5 bps per side, the published setting
COST_WIDE = 0.0020 # 20 bps per side, gate 4

def ppy(cls): return PPY.get(cls, 252.0)

def load(path="series_all.npz"):
    z = np.load(path, allow_pickle=False)
    classes = sorted(k.split("__")[0] for k in z.files if k.endswith("__gross"))
    out = {}
    for cls in classes:
        out[cls] = dict(
            dates=[str(d) for d in z[cls + "__dates"]],
            meta=[json.loads(m) for m in z[cls + "__meta"]],
            gross=z[cls + "__gross"].astype("float64"),
            turn=z[cls + "__turn"].astype("float64"),
            pos=z[cls + "__pos"].astype("float64"),
        )
    return out

def sr(r, cls):
    r = np.asarray(r, float); r = r[np.isfinite(r)]
    if len(r) < 20: return float("nan")
    s = r.std(ddof=1)
    if not np.isfinite(s) or s == 0: return float("nan")
    return float(r.mean() / s * math.sqrt(ppy(cls)))

def folds(T, n=FOLDS, purge=PURGE):
    """Contiguous index blocks over the whole sample, `purge` bars dropped at
    each boundary so no observation is shared between neighbouring folds."""
    edges = np.linspace(0, T, n + 1).astype(int)
    out = []
    for i in range(n):
        lo, hi = int(edges[i]), int(edges[i + 1])
        if i: lo += purge
        if i < n - 1: hi -= purge
        out.append(np.arange(lo, hi))
    return out

def pbo_cscv(R, S=8):
    """CSCV PBO on a T x N matrix of per-config returns (columns = trials)."""
    T = len(R); blocks = np.array_split(np.arange(T), S); hits = []
    for comb in itertools.combinations(range(S), S // 2):
        is_i = np.concatenate([blocks[i] for i in comb])
        oo_i = np.concatenate([blocks[i] for i in range(S) if i not in comb])
        def sh(idx):
            X = R[idx]; m = X.mean(0); s = X.std(0, ddof=1)
            return np.where((s == 0) | ~np.isfinite(s), np.nan, m / s)
        a, b = sh(is_i), sh(oo_i)
        if not np.isfinite(a).any(): continue
        j = int(np.nanargmax(a))
        fin = np.isfinite(b)
        if not fin[j] or fin.sum() == 0: continue
        rank = (b[fin] > b[j]).sum() + 1
        hits.append(rank / fin.sum() > 0.5)
    return float(np.mean(hits)) if hits else float("nan")

def spearman(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 10: return float("nan")
    rx = np.argsort(np.argsort(x[m])); ry = np.argsort(np.argsort(y[m]))
    return float(np.corrcoef(rx, ry)[0, 1])

def net(A, cost):
    return A["gross"] - cost * A["turn"]

def panel(A, cost=COST_PUB):
    """Per-config readings for one class."""
    R = net(A, cost)
    idx = np.array(A["dates"])
    is_m = idx <= IS_END
    oo_m = ~is_m
    fl = folds(len(idx))
    P = A["pos"]
    prev = np.vstack([np.zeros((1, P.shape[1])), P[:-1]])
    entries = ((P > 0) & (prev <= 0)).sum(0)
    rows = []
    for j, meta in enumerate(A["meta"]):
        r = R[:, j]
        f = [sr(r[ix], A["meta"][j]["class"]) for ix in fl]
        rows.append({
            "id": meta["id"], "class": meta["class"], "family": meta["family"],
            "params": meta["params"],
            "is": sr(r[is_m], meta["class"]), "oos": sr(r[oo_m], meta["class"]),
            "folds": f, "fold_pos": int(sum(1 for x in f if np.isfinite(x) and x > 0)),
            "entries": int(entries[j]), "turnover": float(A["turn"][:, j].sum()),
            "is_bars": int(is_m.sum()), "oos_bars": int(oo_m.sum()),
        })
    return rows, R, is_m, oo_m, fl

def dsr_for(r, sr_ann, cls):
    """Deflated Sharpe for one config's daily returns, src/dsr.py formula."""
    sys.path.insert(0, "src")
    import dsr as D
    r = np.asarray(r, float); r = r[np.isfinite(r)]
    T = len(r); sd = r.std(ddof=1)
    if T < 30 or sd == 0: return float("nan"), float("nan")
    return float(r.mean() / sd), T   # daily Sharpe, obs count
