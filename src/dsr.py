"""Deflated Sharpe Ratio - non-normality corrected.

DSR = Phi( (SR_hat - SR0) * sqrt(T-1) / sqrt(1 - g3*SR_hat + ((g4-1)/4)*SR_hat^2) )

SR_hat : observed Sharpe, SAME frequency as T
SR0    : expected maximum Sharpe under the null across N trials, same frequency
g3     : skewness of returns
g4     : RAW/Pearson kurtosis (3 for a normal distribution; not excess)
T      : number of return observations
"""
import math, json
from statistics import NormalDist

PHI = NormalDist().cdf
INV = NormalDist().inv_cdf
EULER = 0.5772156649015329

def expected_max_sr(sr_variance, n):
    """Bailey & Lopez de Prado expected maximum Sharpe across n trials."""
    if n < 2 or sr_variance <= 0: return 0.0
    return math.sqrt(sr_variance) * ((1-EULER)*INV(1-1.0/n) + EULER*INV(1-1.0/(n*math.e)))

def deflated_sharpe(sr, T, skew, kurt_raw, sr0):
    """Returns (DSR probability, z). Non-normality corrected exactly as above."""
    var = 1.0 - skew*sr + ((kurt_raw-1.0)/4.0)*sr*sr
    if var <= 0: return float("nan"), float("nan")
    z = (sr - sr0)*math.sqrt(max(T-1,1))/math.sqrt(var)
    return PHI(z), z

def gaussian(sr, T, sr0):
    """Same formula with skew=0, kurt=3 - the version previously reported."""
    return deflated_sharpe(sr, T, 0.0, 3.0, sr0)

if __name__ == "__main__":
    import numpy as np
    A = 52.0   # series are weekly
    d = json.load(open("arena.json")); rows = d["portfolios"]
    # SR0 from the dispersion of all trials, at weekly frequency
    ann = np.array([r["sharpe"] for r in rows], float)
    wk = ann/math.sqrt(A)
    var_wk = float(np.var(wk, ddof=1))
    print(f"trials: {len(rows)}  weekly SR variance: {var_wk:.6f}")
    sr0 = {n: expected_max_sr(var_wk, n) for n in (2450, 594)}
    for n,v in sr0.items():
        print(f"  SR0 (N={n:4d}) weekly {v:.4f}  annual {v*math.sqrt(A):.4f}")

    withser = [r for r in rows if r.get("series")]
    out = []
    for r in withser:
        vals = np.array(r["series"]["values"], float)
        ret = np.diff(vals)/vals[:-1]
        T = len(ret)
        sd = ret.std(ddof=1)
        if sd == 0: continue
        sr_wk = ret.mean()/sd
        skew = float(((ret-ret.mean())**3).mean()/sd**3)
        kurt_raw = float(((ret-ret.mean())**4).mean()/sd**4)   # Pearson: 3 = normal
        d_n, z_n = deflated_sharpe(sr_wk, T, skew, kurt_raw, sr0[2450])
        d_e, _  = deflated_sharpe(sr_wk, T, skew, kurt_raw, sr0[594])
        g_n, _  = gaussian(sr_wk, T, sr0[2450])
        out.append(dict(id=r["id"], cls=r["class"], fam=r["family"],
                        sr_ann=r["sharpe"], T=T, skew=skew, kurt=kurt_raw,
                        dsr=float(d_n), dsr_neff=float(d_e), dsr_gauss=float(g_n)))
    out.sort(key=lambda x: -x["dsr"])
    print(f"\nseries rows analysed: {len(out)}   (T = {out[0]['T']} weekly observations)")
    print(f"{'id':16s}{'SR_ann':>7s}{'skew':>7s}{'kurt':>7s}{'DSR_N':>8s}{'DSR_Neff':>9s}{'DSR_gauss':>10s}")
    for o in out[:12]:
        print(f"{o['id']:16s}{o['sr_ann']:7.3f}{o['skew']:7.2f}{o['kurt']:7.1f}{o['dsr']:8.3f}{o['dsr_neff']:9.3f}{o['dsr_gauss']:10.3f}")
    n95 = sum(1 for o in out if o["dsr"] >= 0.95)
    n50 = sum(1 for o in out if o["dsr"] >= 0.50)
    print(f"\nrows with DSR>=0.95 (N=2450): {n95}   DSR>=0.50: {n50}   of {len(out)}")
    print(f"best non-normal DSR {max(o['dsr'] for o in out):.3f} vs best Gaussian {max(o['dsr_gauss'] for o in out):.3f}")
    json.dump(out, open("dsr_results.json","w"), indent=1)
