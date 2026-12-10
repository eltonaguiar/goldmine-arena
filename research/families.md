# 12 new strategy families for the arena

**Blocker first.** `engine.yahoo()` writes `adjclose` into `close` for EQUITY/ETF but leaves `open/high/low` raw: 1,097 of SPY's 1,254 bars have `close < low` (AAPL 645). Range-based families are garbage there until the fetch keeps both columns (`close` raw, `adjclose` for returns). Close-only families are unaffected. The fix is 3 lines; range-based numbers below were measured on CRYPTO/FOREX/COMMODITY only.

Wrapper, as in `arena.py`: `cfgs.append(("Keltner",{...},lambda df,a=n,b=m: sig_keltner(df,a,b)))`. Per-symbol signals return a Series, already `.shift(1)`, averaged across the class; class-level families return a weight DataFrame, like MomentumRotation.

## 1. The twelve

| # | Family | Entry (exact) | Exit | Params / grid | Data | Turnover | Why 5 bps survives |
|---|---|---|---|---|---|---|---|
| 1 | AbsMom | At rebalance rank by `lb`-day return; hold top-`top` that also have ret>0 **and** close>SMA(`sma`) | Next rebalance, when a name fails a gate | lb 42/63/126/189/252, top 1/2, sma 100/150/200, rb W/M | close | 15–30/yr | Flat while the market is under its 200d; 5 bps <5% of the monthly edge |
| 2 | Keltner | close > EMA(n) + k·ATR(m) | close < EMA(n) − xk·ATR(m) | n 10/14/20/30/40, m 10/14/20, k 1.5/2/2.5, xk 0/.5 | OHLC | 15–30/yr | Bands scale with vol, so no churn in quiet tape; wide stops, few round trips |
| 3 | High52 | close ≥ (1−p)·max(close,L) **and** close>SMA(fast) | close<SMA(fast), or close<peak·(1−s) | L 126/252, p 0/2/5/8, fast 20/50/100, s 5/8/12 | close | 10–20/yr | Multi-month holds; 5 bps is ~1% of a 40% winner |
| 4 | IBS | (close−low)/(high−low) < t | IBS > e, or h bars | t .10/.15/.20/.25, e .6/.7/.8, h 2/3/5/10 | OHLC | 30–50/yr | 10 bps round trip vs a 40–80 bps 3-day bounce in commodities |
| 5 | TSMOM | sign of `lb`-day return; weight min(1, target/RV(`rv`)) | Sign flips → 0 | lb 21/63/126/252, target .10/.15/.20, rv 10/20/60, smooth 1/5 | close | 4–10/yr | Fractional weights, months between changes |
| 6 | Pullback | close>SMA(trend) **and** close ≤ min(low,dip) **and** RSI(2)<b | close > max(high,exit_n), or h bars | trend 100/150/200, dip 3/5/8, b 20/30/40, exit_n 10/20, h 5/10/20 | OHLC | 20–40/yr | One 5 bps charge per 5–10 day hold |
| 7 | GapFade | open ≤ prev close·(1−g) → long at open | Same-day close, or h bars | g .5/1/1.5/2, h 1/2/3 | open+close | 40–90/yr | Only if the fill edge >10 bps; measure per class first |
| 8 | Chandelier | close > max(high,entry_n) | close < peak − m·ATR(atr_n) | entry_n 20/50/100, m 2/3/4, atr_n 10/14/20 | OHLC | 8–15/yr | Long holds, trailing stop does the work |
| 9 | StochRev | %K crosses above %D while %K<ob | %K below %D, %K>80, or h bars | n 5/9/14/21, d 3/5, ob 15/20/25, h 5/10 | OHLC | 25–45/yr | 5–10 day holds; marginal at 20 bps/trade |
| 10 | PairsZ | z of log(a/b) over n bars < −z → long the weak leg | \|z\|<z_exit, h bars, or \|z\|>4 | n 20/60/120, z 1.5/2/2.5, z_exit 0/.5, h 10/20/40 | close, 2 names | 6–15/yr | Low turnover, market-neutral legs |
| 11 | VolRegime | RV(n) below its 252d `lo` percentile → long | RV above `hi` percentile | n 10/20/60, lo 30/40/50, hi 70/80/90 | close | 4–8/yr | A risk switch, near-zero cost drag |
| 12 | InvVol | Always long, weight ∝ 1/σ(n), weekly rebalance | — | σ 10/20/60, rb W/M, cap .25/.5/1, trend 0/200 | close | 15–30/yr | Rebalancing premium survives 5 bps; the arena's control |

## 2. Pseudocode (`on` is 0/1; every return is `.shift(1).fillna(0)`)

```python
def sig_keltner(df,n,m,k,xk):
    e=ema(df.close,n); a=atr(df,m)                       # atr = EWM of true range
    for i: if on==0 and c[i]>e[i]+k*a[i]: on=1
           elif on==1 and c[i]<e[i]-xk*a[i]: on=0

def sig_ibs(df,t,e,h):
    ibs=(df.close-df.low)/(df.high-df.low)
    for i: if on==0 and ibs[i]<t: on=1; hh=0
           elif on==1: hh+=1; on = 0 if (ibs[i]>e or hh>=h) else 1

def sig_high52(df,L,p,fast,s):
    hh=close.rolling(L).max().shift(1); sm=close.rolling(fast).mean().shift(1)
    for i: if on==0 and c[i]>=hh[i]*(1-p/100) and c[i]>sm[i]: on=1; peak=c[i]
           else: peak=max(peak,c[i]); on = 0 if (c[i]<sm[i] or c[i]<peak*(1-s/100)) else 1

def sig_tsmom(df,lb,target,rv,smooth):                   # fractional weights
    w=np.sign(close.pct_change(lb))*(target/(close.pct_change().rolling(rv).std()*sqrt(252))).clip(upper=1)
    return w.ewm(span=smooth).mean().shift(1).fillna(0)

def sig_pullback(df,trend,dip,b,exit_n,h):
    up=close>close.rolling(trend).mean(); lo=low.rolling(dip).min(); R=rsi(close,2)
    for i: if on==0 and up[i] and c[i]<=lo[i] and R[i]<b: on=1; hh=0
           elif on==1: hh+=1; on = 0 if (c[i]>hi[i] or hh>=h) else 1    # hi = prior max(high,exit_n)

def sig_gapfade(df,g,h):
    gap=open/close.shift(1)-1
    for i: if on==0 and gap[i]<=-g/100: on=1; hh=0
           elif on==1: hh+=1; on = 0 if hh>=h else 1

def sig_chandelier(df,entry_n,m,atr_n):
    for i: if on==0 and c[i]>hi[i]: on=1; peak=c[i]
           elif on==1: peak=max(peak,c[i]); on = 0 if c[i]<peak-m*atr[i] else 1

def sig_stoch(df,n,d,ob,hold):
    k=100*(close-low.rolling(n).min())/(high.rolling(n).max()-low.rolling(n).min()); kd=k.rolling(d).mean()
    for i: if on==0 and k[i]>kd[i] and k[i-1]<=kd[i-1] and k[i]<ob: on=1; hh=0
           elif on==1: hh+=1; on = 0 if (k[i]<kd[i] or k[i]>80 or hh>=hold) else 1

def sig_pairs(px,a,b,n,z,zx,h):                          # class-level → weight DataFrame
    s=np.log(px[a].close/px[b].close); zz=(s-s.rolling(n).mean())/s.rolling(n).std()
    w[a]=0.5 if zz[i]<-z; w[b]=0.0; flat when abs(zz)<zx or held>=h

def sig_volregime(df,n,lo,hi):
    pct=close.pct_change().rolling(n).std().rolling(252).rank(pct=True)
    for i: if on==0 and pct[i]<lo/100: on=1
           elif on==1 and pct[i]>hi/100: on=0

def sig_invvol(px,syms,n,rb,cap):                        # class-level
    inv=1/px[s].close.pct_change().rolling(n).std()
    w=inv.div(inv.sum(axis=1),axis=0).clip(upper=cap); w=w.where(rebalance_days).ffill().shift(1)
```

## 3. Add these three first (measured on the cached bars)

| First | Grid | Portfolios | Runtime | Median Sharpe | % positive | Median DD |
|---|---|---|---|---|---|---|
| **AbsMom** | 5 lb × 2 top × 3 sma × 2 rb | 300 | 2.1 s | 0.44 (p25 0.22, p75 0.79) | 84% | −34% |
| **High52** | 2 L × 4 p × 3 fast × 3 s | 360 | 2.8 s | 0.44 (p25 0.07) | 78% | −12% |
| **Keltner** | 5 n × 3 m × 3 k × 2 xk | 450 | 7.0 s | 0.57 CRYPTO / 0.15 CMDTY / −0.20 FX | 82% | −10% |

AbsMom first: close-only, valid today, 300 portfolios, 84% above zero, and the arena's first absolute-momentum family. High52 second: same guarantee, lowest drawdowns, and the 126/252-day horizon the Donchian grid stops short of (max 80). Keltner third and highest structural value, **only after the adjclose fix**, else its EQUITY/ETF rows are fiction. All three together: ~12 s for 1,110 portfolios — compute is not the constraint, multiple testing is.

## 4. Known to be fragile

- **IBS on FOREX.** Measured Sharpe 8.7 at 3.0% vol, −1% DD, 34 trades/yr/symbol: Yahoo FX high/low is a sampling window around a reference rate, not a traded range. Reject Sharpe>4 on FX outright.
- **Range families on EQUITY/ETF as cached.** 50–90% of bars read as "oversold" when `close` is adjusted and high/low are not.
- **High52 on this universe.** The 6 equity names are the 2026 winners chosen ex post; this is survivorship plus trend.
- **Momentum rotation's scanned lookback.** 21..252 over ~60 monthly rebalances: the winning lookback is noise.
- **Gap fade on single names.** Dominated by a few earnings days, and the gap mixes raw open with adjusted close.
- **Volume-confirmed breakouts.** FOREX volume is 0.0 every bar; crypto venue volume is not comparable across five years.
- **Vol targeting on 4–6 names.** Vol spikes coincide with reversals, so sizing borrows from the sample; no financing or borrow cost modelled.
- **Three-day-hold MR with hand-picked thresholds** (Stoch, RSI variants): one regime, ~30 parameters, the grid maximum is a multiple-testing artefact.
