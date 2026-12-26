"""Paper-money strategy lab: fetch daily bars, run 4 strategy families per asset class, emit results.json."""
import json, os, time, math, datetime as dt
import requests, pandas as pd, numpy as np

H={"User-Agent":"Mozilla/5.0"}
CACHE="data"; os.makedirs(CACHE,exist_ok=True)
START_EQUITY=100_000.0
COST=0.0005  # 5 bps round-trip per unit turnover

UNIVERSE={
 "EQUITY":   ["AAPL","MSFT","NVDA","AMZN","JPM","XOM"],
 "ETF":      ["SPY","QQQ","IWM","TLT","GLD","EEM"],
 "CRYPTO":   ["BTC-USD","ETH-USD","SOL-USD","ADA-USD"],
 "FOREX":    ["EURUSD=X","GBPUSD=X","USDJPY=X","AUDUSD=X"],
 "COMMODITY":["GC=F","CL=F","NG=F","ZC=F","SI=F"],
}

def bar_dates(ts, meta=None):
    """Calendar date of each daily bar in the exchange's own timezone.

    Yahoo returns daily bars stamped at the exchange-local midnight (expressed in UTC):
    US equities 14:30Z, ^VIX 08:00Z, CME futures 05:00Z/14:00Z, and FX 00:00Z in winter
    but 23:00Z of the PREVIOUS UTC day in British Summer Time (exchangeTimezoneName
    Europe/London).  Taking the naive UTC date put every BST FX bar one day early, so
    EURUSD/GBPUSD/USDJPY/AUDUSD showed Sunday rows and lost Fridays (measured 2026-12-23 on
    the live 5y endpoint: 1,305 rows = 261 weeks; old labelling gave 152 Sunday rows and
    109 Fridays, exchange-local dates give 261 of each weekday and 0 Sunday rows).
    Convert the epoch to the exchange timezone first, then take the date.
    """
    ts = pd.to_datetime(ts, unit="s", utc=True)
    tz = (meta or {}).get("exchangeTimezoneName")
    if tz:
        try:
            ts = ts.tz_convert(tz)
        except Exception:
            pass
    return ts.tz_localize(None).normalize()


def yahoo(sym, rng="5y"):
    p=os.path.join(CACHE, sym.replace("=","_")+".csv")
    if os.path.exists(p) and time.time()-os.path.getmtime(p) < 6*3600:
        return pd.read_csv(p, index_col=0, parse_dates=True)
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
    r=requests.get(u, params={"range":rng,"interval":"1d"}, headers=H, timeout=30)
    r.raise_for_status()
    j=r.json()["chart"]["result"][0]
    ts=j["timestamp"]; q=j["indicators"]["quote"][0]
    idx=bar_dates(ts, j.get("meta"))
    df=pd.DataFrame({"open":q["open"],"high":q["high"],"low":q["low"],"close":q["close"],"volume":q["volume"]}, index=idx)
    df=df[~df.index.duplicated(keep="last")].sort_index()
    adj=j["indicators"].get("adjclose")
    # keep raw OHLC internally consistent: scale O/H/L by the same factor as C
    df["raw_close"]=df["close"]
    df["adjclose"]=pd.Series(adj[0]["adjclose"],index=df.index) if adj else df["close"]
    f=(df["adjclose"]/df["raw_close"]).replace([float("inf"),float("-inf")],1.0).fillna(1.0)
    for c_ in ("open","high","low"): df[c_]=df[c_]*f
    df["close"]=df["adjclose"]
    df=df.drop(columns=["raw_close"])
    df=df.dropna(subset=["close"]).loc[lambda d: d.index >= (dt.datetime.utcnow()-pd.Timedelta(days=365*5))]
    df.to_csv(p); return pd.read_csv(p, index_col=0, parse_dates=True)

def rsi(s, n=2):
    d=s.diff(); up=d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    dn=(-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100/(1+up/dn.replace(0,np.nan))

def sig_trend(df):
    f=df["close"].rolling(50).mean(); s=df["close"].rolling(200).mean()
    return (f>s).astype(float).shift(1).fillna(0)

def sig_breakout(df, entry=20, exit_=10):
    hi=df["high"].rolling(entry).max().shift(1); lo=df["low"].rolling(exit_).min().shift(1)
    pos=np.zeros(len(df)); on=0
    c=df["close"].values; H_=hi.values; L_=lo.values
    for i in range(len(df)):
        if np.isnan(H_[i]): continue
        if on==0 and c[i]>H_[i]: on=1
        elif on==1 and c[i]<L_[i]: on=0
        pos[i]=on
    return pd.Series(pos, index=df.index).shift(1).fillna(0)

def sig_meanrev(df):
    r=rsi(df["close"],2); pos=np.zeros(len(df)); on=0; hold=0
    c=df["close"].values; R=r.values
    for i in range(len(df)):
        if np.isnan(R[i]): continue
        if on==0 and R[i]<10: on=1; hold=0
        elif on==1:
            hold+=1
            if R[i]>60 or hold>=5: on=0
        pos[i]=on
    return pd.Series(pos, index=df.index).shift(1).fillna(0)

def backtest_symbol(df, sig, cost=COST):
    """sig is already shifted(1): a decision made on bar t-1's close.
    Execution therefore happens at bar t's OPEN, the first price a human could
    have traded after seeing that close. Returns are split into the overnight
    gap (earned by yesterday's position) and the intraday move (earned by
    today's position) so no return is credited to a position not yet held."""
    pos=sig.clip(0,1).fillna(0)
    prev=pos.shift(1).fillna(0)
    gap=(df["open"]/df["close"].shift(1)-1).fillna(0)
    intra=(df["close"]/df["open"]-1).fillna(0)
    turn=(pos-prev).abs()
    r=prev*gap + pos*intra - turn*cost
    return r, pos

def metrics(eq):
    r=eq.pct_change().dropna()
    if len(r)<30 or eq.iloc[-1]<=0: return {}
    yrs=(eq.index[-1]-eq.index[0]).days/365.25
    tot=eq.iloc[-1]/eq.iloc[0]-1
    cagr=(eq.iloc[-1]/eq.iloc[0])**(1/yrs)-1 if yrs>0 else 0
    vol=r.std()*math.sqrt(252); sharpe=(r.mean()*252)/vol if vol else 0
    dd=(eq/eq.cummax()-1).min()
    return {"total_return":tot,"cagr":cagr,"sharpe":sharpe,"vol":vol,"max_dd":dd,
            "calmar":(cagr/abs(dd) if dd else 0)}

def run():
    data={}
    for cls,syms in UNIVERSE.items():
        for s in syms:
            try: data[(cls,s)]=yahoo(s)
            except Exception as e: print("fetch fail",s,e)
    out={"generated_utc":dt.datetime.utcnow().isoformat(timespec="seconds")+"Z","start_equity":START_EQUITY,
         "classes":{}, "universes":UNIVERSE}
    for cls,syms in UNIVERSE.items():
        syms=[s for s in syms if (cls,s) in data]
        if not syms: continue
        idx=None
        for s in syms:
            idx=data[(cls,s)].index if idx is None else idx.union(data[(cls,s)].index)
        idx=idx[idx>=max(data[(cls,s)].index.min() for s in syms)]
        px={s:data[(cls,s)].reindex(idx).ffill() for s in syms}
        res={"strategies":{}, "buy_hold":{}}
        # buy & hold equal weight
        bh=pd.concat([px[s]["close"].pct_change() for s in syms],axis=1).mean(axis=1).fillna(0)
        eq=(1+bh).cumprod()*START_EQUITY
        res["buy_hold"]={"eq":eq, **metrics(eq)}
        for name,fn in [("Trend 50/200",sig_trend),("Donchian breakout 20/10",sig_breakout),
                        ("RSI(2) mean reversion",sig_meanrev)]:
            rets=[]
            per={}
            for s in syms:
                sig=fn(px[s]); r,sg=backtest_symbol(px[s],sig)
                rets.append(r); per[s]={"ret":(1+r).prod()-1,"exposure":float(sg.mean())}
            port=pd.concat(rets,axis=1).mean(axis=1).fillna(0)
            eq=(1+port).cumprod()*START_EQUITY
            res["strategies"][name]={**metrics(eq),"eq":eq,"per_symbol":per}
            # exposures
            res["strategies"][name]["avg_exposure"]=float(np.mean([v["exposure"] for v in per.values()]))
        # momentum rotation (top 2, monthly)
        mom=pd.concat([px[s]["close"].pct_change(63) for s in syms],axis=1); mom.columns=syms
        mret=pd.concat([px[s]["close"].pct_change() for s in syms],axis=1); mret.columns=syms
        month=mom.index.to_period("M")
        W=np.zeros((len(mom), len(syms)))
        cur=np.zeros(len(syms))
        for i in range(len(mom)):
            if i==0 or month[i]!=month[i-1]:
                row=mom.iloc[i].values
                new=np.zeros(len(syms))
                ok=[j for j in range(len(syms)) if not np.isnan(row[j])]
                if len(ok)>=2:
                    top=sorted(ok, key=lambda j: row[j], reverse=True)[:2]
                    for j in top: new[j]=0.5
                elif len(ok)==1:
                    new[ok[0]]=0.5
                cur=new
            W[i]=cur
        w=pd.DataFrame(W, index=mom.index, columns=syms)
        w=w.shift(1).fillna(0)
        port=(w*mret.fillna(0)).sum(axis=1) - w.diff().abs().sum(axis=1).fillna(0)*COST
        eq=(1+port).cumprod()*START_EQUITY
        res["strategies"]["Momentum rotation top-2"]={**metrics(eq),"eq":eq,"avg_exposure":float((w.sum(axis=1)>0).mean())}
        # downsample series to weekly for payload
        def pack(eq): 
            e=eq.resample("W").last().dropna()
            base=e.iloc[0]
            return {"dates":[d.strftime("%Y-%m-%d") for d in e.index],"values":[round(float(v),2) for v in e.values]}
        res["buy_hold"]["series"]=pack(res["buy_hold"].pop("eq"))
        for k,v in res["strategies"].items():
            v["series"]=pack(v.pop("eq"))
            v.pop("per_symbol",None)
        out["classes"][cls]={"symbols":syms,"start":str(idx[0].date()),"end":str(idx[-1].date()),**res}
    json.dump(out, open("results.json","w"), default=str)
    return out

if __name__=="__main__":
    o=run()
    for cls,v in o["classes"].items():
        print(cls, v["start"], v["end"], "buyhold %.1f%%"%(v["buy_hold"]["total_return"]*100),
              " | ".join(f"{k}: {s['cagr']*100:.1f}% CAGR sh={s['sharpe']:.2f} dd={s['max_dd']*100:.0f}%" for k,s in v["strategies"].items()))
