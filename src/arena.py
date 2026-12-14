"""A paper-money arena: thousands of parameterised portfolios, one common daily bar set."""
import json, math, itertools, os, datetime as dt
import numpy as np, pandas as pd
import collections
import engine as E

COST=0.0005; START=100_000.0
SERIES_KEEP=40; LIVE_TOPN=20
# Leave-one-out hook (survivorship test): GM_EXCLUDE=NVDA rebuilds the roster with
# that symbol deleted from its class; GM_SUFFIX=_exNVDA writes arena_exNVDA.json /
# series_all_exNVDA.npz so the baseline artifacts are never overwritten.
EXCLUDE={x.strip() for x in os.environ.get("GM_EXCLUDE","").split(",") if x.strip()}
SUFFIX=os.environ.get("GM_SUFFIX","")

def load():
    """Daily bars, CLOSED only.

    HARD RULE: a daily bar dated D is closed once its UTC day has ended (00:00Z on D+1).
    That is the convention simple.py and live_book.py already use. The vendor returns the
    current day's row as a partial candle (crypto 24/7; FX and futures from 22:00Z/23:00Z
    Sunday; equities from the 13:30Z open). Before 2026-12-14 this function kept it, so a
    build run during the session scored the forming bar: arena.json ended CRYPTO / FOREX /
    COMMODITY on 2026-12-14 at 13:13Z and every metric drifted with the time of day.
    """
    data={}
    today=dt.datetime.now(dt.UTC).date()
    for cls,syms in E.UNIVERSE.items():
        for s in syms:
            if s in EXCLUDE: print("excluded",cls,s); continue
            try: df=E.yahoo(s)
            except Exception as e: print("skip",s,e); continue
            n0=len(df); df=df[df.index.date < today]
            if len(df) < n0:
                print("drop forming bar",cls,s,"%d row(s); last closed %s"%(n0-len(df),df.index[-1].date()))
            if len(df)==0: print("skip",s,"no closed bars"); continue
            data[(cls,s)]=df
    return data

def class_frames(data, cls):
    syms=[s for s in E.UNIVERSE[cls] if (cls,s) in data]
    idx=None
    for s in syms:
        i=data[(cls,s)].index
        idx=i if idx is None else idx.union(i)
    idx=idx[idx>=max(data[(cls,s)].index.min() for s in syms)]
    px={s:data[(cls,s)].reindex(idx).ffill() for s in syms}
    return syms,px

def rsi(s,n):
    d=s.diff(); up=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); dn=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean()
    return 100-100/(1+up/dn.replace(0,np.nan))

def sig_trend(df,fast,slow):
    return (df["close"].rolling(fast).mean()>df["close"].rolling(slow).mean()).astype(float).shift(1).fillna(0)

def sig_break(df,entry,exit_):
    hi=df["high"].rolling(entry).max().shift(1).values; lo=df["low"].rolling(exit_).min().shift(1).values
    c=df["close"].values; pos=np.zeros(len(c)); on=0
    for i in range(len(c)):
        if np.isnan(hi[i]): continue
        if on==0 and c[i]>hi[i]: on=1
        elif on==1 and c[i]<lo[i]: on=0
        pos[i]=on
    return pd.Series(pos,index=df.index).shift(1).fillna(0)

def sig_mr(df,n,buy,exit_,hold):
    R=rsi(df["close"],n).values; c=df["close"].values; pos=np.zeros(len(c)); on=0; h=0
    for i in range(len(c)):
        if np.isnan(R[i]): continue
        if on==0 and R[i]<buy: on=1; h=0
        elif on==1:
            h+=1
            if R[i]>exit_ or h>=hold: on=0
        pos[i]=on
    return pd.Series(pos,index=df.index).shift(1).fillna(0)


def sig_macd(df, f, s, g):
    c = df["close"]; ef = c.ewm(span=f, adjust=False).mean(); es = c.ewm(span=s, adjust=False).mean()
    macd = ef - es; sg = macd.ewm(span=g, adjust=False).mean()
    return (macd > sg).astype(float).shift(1).fillna(0)

def sig_boll_break(df, n, k):
    c = df["close"]; m = c.rolling(n).mean(); sd = c.rolling(n).std()
    up = (m + k * sd).shift(1).values; lo = (m - k * sd).shift(1).values; cv = c.values
    pos = np.zeros(len(cv)); on = 0
    for i in range(len(cv)):
        if np.isnan(up[i]): continue
        if on == 0 and cv[i] > up[i]: on = 1
        elif on == 1 and cv[i] < lo[i]: on = 0
        pos[i] = on
    return pd.Series(pos, index=df.index).shift(1).fillna(0)

def sig_boll_rev(df, n, k, hold):
    c = df["close"]; m = c.rolling(n).mean(); sd = c.rolling(n).std()
    lo = (m - k * sd).shift(1).values; mid = m.shift(1).values; cv = c.values
    pos = np.zeros(len(cv)); on = 0; h = 0
    for i in range(len(cv)):
        if np.isnan(lo[i]): continue
        if on == 0 and cv[i] < lo[i]: on = 1; h = 0
        elif on == 1:
            h += 1
            if cv[i] > mid[i] or h >= hold: on = 0
        pos[i] = on
    return pd.Series(pos, index=df.index).shift(1).fillna(0)

def sig_voltarget(df, fast, slow, target):
    """Trend filter, position sized to a vol target (fractional signal, not 0/1)."""
    c = df["close"]; r = c.pct_change()
    rv = (r.rolling(20).std() * math.sqrt(252)).replace(0, np.nan)
    trend = (c.rolling(fast).mean() > c.rolling(slow).mean()).astype(float)
    g = (target / rv).clip(upper=1.0) * trend
    return g.shift(1).fillna(0)

def metrics(eq):
    r=eq.pct_change().dropna()
    if len(r)<60: return None
    yrs=(eq.index[-1]-eq.index[0]).days/365.25
    tot=eq.iloc[-1]/eq.iloc[0]-1; cagr=(eq.iloc[-1]/eq.iloc[0])**(1/yrs)-1
    vol=r.std()*math.sqrt(252); sharpe=(r.mean()*252)/vol if vol else 0
    dn=r[r<0].std()*math.sqrt(252); sortino=(r.mean()*252)/dn if dn else 0
    dd=(eq/eq.cummax()-1); mdd=dd.min()
    under=(dd<0).mean()
    pos=r[r>0].sum(); neg=abs(r[r<0].sum())
    pf=pos/neg if neg else float('inf')
    return {"total":tot,"cagr":cagr,"sharpe":sharpe,"sortino":sortino,"vol":vol,"max_dd":mdd,
            "calmar":(cagr/abs(mdd) if mdd else 0),"pf":pf,"under_water":under,
            "tail63":eq.iloc[-1]/eq.iloc[-64]-1 if len(eq)>64 else None,
            "sharpe63":(r.tail(63).mean()*252)/(r.tail(63).std()*math.sqrt(252)) if r.tail(63).std() else None}

def run():
    data=load(); out={"generated_utc":dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
                      "start_equity":START,"cost_bps":COST*1e4,"portfolios":[],"classes":{},"live":[]}
    all_rows=[]; SER={}
    for cls in E.UNIVERSE:
        syms,px=class_frames(data,cls)
        rets={s:px[s]["close"].pct_change().fillna(0) for s in syms}
        n=len(px[syms[0]])
        G=[]; TU=[]; PS=[]; META=[]
        out["classes"][cls]={"symbols":syms,"start":str(px[syms[0]].index[0].date()),"end":str(px[syms[0]].index[-1].date()),"bars":n}
        cfgs=[]
        for fast,slow in itertools.product([10,15,20,30,40,50,75,100],[60,90,120,150,200,250]):
            if fast<slow: cfgs.append(("Trend",{"fast":fast,"slow":slow},lambda df,f=fast,s=slow: sig_trend(df,f,s)))
        for e_,x_ in itertools.product([10,15,20,30,40,55,80],[5,10,15,20,30]):
            cfgs.append(("Breakout",{"entry":e_,"exit":x_},lambda df,a=e_,b=x_: sig_break(df,a,b)))
        for nn,buy,ex,hd in itertools.product([2,3,4,5],[5,10,15,20,25,30],[50,60,70,80],[3,5,10]):
            cfgs.append(("MeanReversion",{"rsi":nn,"buy":buy,"exit":ex,"hold":hd},lambda df,a=nn,b=buy,c=ex,d=hd: sig_mr(df,a,b,c,d)))
        # momentum rotation
        for lb,top in itertools.product([21,42,63,126,252],[1,2,3]):
            cfgs.append(("MomentumRotation",{"lookback":lb,"top":top},None))
        # --- v2 families: MACD, Bollinger breakout, Bollinger reversion, vol-targeted trend ---
        for f_, s_, g_ in itertools.product([8,12,16,20],[21,26,34,50],[5,9,12]):
            if f_ < s_: cfgs.append(("MACD",{"fast":f_,"slow":s_,"signal":g_},lambda df,a=f_,b=s_,c=g_: sig_macd(df,a,b,c)))
        for n_, k_ in itertools.product([10,20,30,50],[1.5,2.0,2.5,3.0]):
            cfgs.append(("BollBreak",{"n":n_,"k":k_},lambda df,a=n_,b=k_: sig_boll_break(df,a,b)))
        for n_, k_, h_ in itertools.product([10,20,30],[1.5,2.0,2.5],[3,5,10]):
            cfgs.append(("BollRev",{"n":n_,"k":k_,"hold":h_},lambda df,a=n_,b=k_,c=h_: sig_boll_rev(df,a,b,c)))
        for f_, s_, tv in itertools.product([20,50],[100,200],[0.10,0.15,0.20,0.25]):
            if f_ < s_: cfgs.append(("VolTarget",{"fast":f_,"slow":s_,"target":tv},lambda df,a=f_,b=s_,c=tv: sig_voltarget(df,a,b,c)))
        for fam,params,fn in cfgs:
            if fn is None:
                lb,top=params["lookback"],params["top"]
                mom=pd.concat([px[s]["close"].pct_change(lb) for s in syms],axis=1); mom.columns=syms
                mret=pd.concat([rets[s] for s in syms],axis=1); mret.columns=syms
                month=mom.index.to_period("M"); W=np.zeros((len(mom),len(syms))); cur=np.zeros(len(syms))
                for i in range(len(mom)):
                    if i==0 or month[i]!=month[i-1]:
                        row=mom.iloc[i].values; new=np.zeros(len(syms))
                        ok=[j for j in range(len(syms)) if not np.isnan(row[j])]
                        if ok:
                            for j in sorted(ok,key=lambda j:row[j],reverse=True)[:top]: new[j]=1.0/max(top,1)
                        cur=new
                    W[i]=cur
                w=pd.DataFrame(W,index=mom.index,columns=syms).shift(1).fillna(0)
                port=(w*mret).sum(axis=1)-w.diff().abs().sum(axis=1).fillna(0)*COST
                sigs=w
                gross=(w*mret).sum(axis=1).fillna(0); turn=w.diff().abs().sum(axis=1).fillna(0)
            else:
                rs=[]; sg={}; gs=[]; ts=[]
                for s in syms:
                    g=fn(px[s]); sg[s]=g
                    ds=g.diff().abs().fillna(g.abs())
                    rs.append(g*rets[s]-ds*COST); gs.append(g*rets[s]); ts.append(ds)
                port=pd.concat(rs,axis=1).mean(axis=1).fillna(0); sigs=pd.DataFrame(sg).reindex(port.index).fillna(0)
                gross=pd.concat(gs,axis=1).mean(axis=1).fillna(0)
                turn=pd.concat(ts,axis=1).mean(axis=1).fillna(0)
            eq=(1+port).cumprod()*START
            m=metrics(eq)
            if not m: continue
            row={"id":f"{cls[:2]}-{fam[:4]}-{len(all_rows):04d}","class":cls,"family":fam,"params":params,**m}
            # composite: reward risk-adjusted return, punish drawdown & low sample
            row["score"]=round((m["sharpe"]*0.6+m["calmar"]*0.3+m["tail63"]*2 if m["tail63"] is not None else 0)-abs(m["max_dd"])*1.5,3)
            all_rows.append((row,eq,sigs))
            G.append(gross.reindex(port.index).fillna(0).values.astype("float32"))
            PS.append(sigs.reindex(port.index).fillna(0).values.astype("float32"))
            TU.append(turn.reindex(port.index).fillna(0).values.astype("float32"))
            META.append({"id":row["id"],"class":cls,"family":fam,"params":params})
        SER[cls]={"dates":[d.strftime("%Y-%m-%d") for d in px[syms[0]].index],
                  "gross":np.column_stack(G) if G else np.zeros((n,0),"float32"),
                  "turn":np.column_stack(TU) if TU else np.zeros((n,0),"float32"),
                  "pos":np.column_stack(PS) if PS else np.zeros((n,0),"float32"),
                  "meta":META}
        print(cls,"configs",sum(1 for r in all_rows if r[0]["class"]==cls))
    all_rows.sort(key=lambda t:t[0]["score"],reverse=True)
    kept=[]
    for i,(row,eq,sigs) in enumerate(all_rows):
        if i<SERIES_KEEP:
            e=eq.resample("W").last().dropna()
            row["series"]={"dates":[d.strftime("%Y-%m-%d") for d in e.index],"values":[round(float(v),1) for v in e.values]}
        if i<LIVE_TOPN:
            cls=row["class"]; syms,px=class_frames(data,cls); last=px[syms[0]].index[-1]
            pos=[]
            if row["family"]=="MomentumRotation":
                w=sigs.iloc[-1]
                for s in w[w>0].index: pos.append({"symbol":s,"weight":float(w[s]),"entry":str(last.date()),"price":round(float(px[s]["close"].iloc[-1]),4)})
            else:
                for s in sigs.columns:
                    ser=sigs[s]; on=ser.iloc[-1]>0
                    if not on: continue
                    # last flip to on
                    flips=ser.diff().fillna(0)
                    idxs=np.where(flips.values>0)[0]
                    j=idxs[-1] if len(idxs) else max(0,len(ser)-1)
                    e_date=ser.index[j]
                    p0=float(px[s]["close"].iloc[j]); p1=float(px[s]["close"].iloc[-1])
                    pos.append({"symbol":s,"weight":round(1/len(syms),3),"entry":str(e_date.date()),"price":round(p1,4),
                                "entry_price":round(p0,4),"pnl_pct":round((p1/p0-1)*100,2)})
            row["positions"]=pos
            row["cash_weight"]=round(1-sum(p["weight"] for p in pos),3)
        kept.append(row)
    out["portfolios"]=kept
    out["counts"]={"total":len(kept),"by_class":{c:sum(1 for r in kept if r["class"]==c) for c in E.UNIVERSE},
                   "by_family":dict(sorted(collections.Counter(r["family"] for r in kept).items()))}
    json.dump(out,open("arena%s.json"%SUFFIX,"w"),default=str)
    # Gate harness input: per-config GROSS daily returns and per-day turnover, so
    # folds / PBO / DSR / cost sensitivity are computable for every config, not
    # just the 40 that keep a published weekly series (research/dsr.md open item).
    arrs={}
    for cls,s in SER.items():
        arrs[cls+"__dates"]=np.array(s["dates"])
        arrs[cls+"__meta"]=np.array([json.dumps(m,default=str) for m in s["meta"]])
        arrs[cls+"__gross"]=s["gross"]; arrs[cls+"__turn"]=s["turn"]; arrs[cls+"__pos"]=s["pos"]
    np.savez_compressed("series_all%s.npz"%SUFFIX,**arrs)
    print("series_all.npz", sum(len(s["meta"]) for s in SER.values()), "configs", os.path.getsize("series_all.npz")//1024, "KB")
    print("total",len(kept))
    for r in kept[:12]: print(r["id"],r["class"],r["family"],r["params"],"cagr %.1f%% sh %.2f dd %.0f%% score %.2f"%(r["cagr"]*100,r["sharpe"],r["max_dd"]*100,r["score"]))

if __name__=="__main__": run()
