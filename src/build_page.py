import json, collections, html

arena=json.load(open("arena.json")); eng=json.load(open("results.json"))
crawl=json.load(open("crawl2.json")); livef=json.load(open("live.json"))
cohorts=json.load(open("cohorts.json"))
P=arena["portfolios"]; P.sort(key=lambda r:r["score"],reverse=True)
counts=arena["counts"]; classes=sorted(arena["classes"])
f=lambda x,d=1: "—" if x is None else f"{x*100:.{d}f}%"

best_cagr=max(P,key=lambda r:r["cagr"]); best_sh=max(P,key=lambda r:r["sharpe"])
gold={}
for c in classes:
    cand=[r for r in P if r["class"]==c and r["sharpe"]>0.5 and r["max_dd"]>-0.25]
    if cand: gold[c]=max(cand,key=lambda r:r["score"])
dist=collections.defaultdict(list)
for r in P: dist[r["family"]].append(round(r["sharpe"],2))
dist={k:sorted(v) for k,v in dist.items()}
ngold=sum(1 for r in P if r["sharpe"]>=1.0 and r["max_dd"]>=-0.20)
live=livef.get("live") or []
# fleet = top-80 scored portfolios actually holding on the last bar (positions non-empty)
_top80=sorted(P,key=lambda r:r["score"],reverse=True)[:80]
nlive=sum(1 for r in _top80 if r.get("positions"))
bad=[b for b in crawl["bad"] if b["url"].startswith("https://findtorontoevents.ca/")]
grp=collections.Counter()
for b in bad:
    p=b["url"].replace("https://findtorontoevents.ca","").split("?")[0]
    grp[("/".join(p.strip('/').split('/')[:2]) or '/',b["status"])]+=1
brokenrows="".join(f"<tr><td><code>{html.escape('/'+k[0])}</code></td><td class='neg'>{k[1]}</td><td>{v}</td></tr>" for k,v in grp.most_common(14))
bh={c:eng["classes"][c]["buy_hold"].get("total",eng["classes"][c]["buy_hold"].get("total_return",0)) for c in eng["classes"]}
nbyc={c:sum(1 for r in P if r["class"]==c) for c in classes}
beat={c:sum(1 for r in P if r["class"]==c and r["total"]>bh[c]) for c in classes}
fammid={k:sorted(v)[len(v)//2] for k,v in dist.items()}
bestfam=max(fammid,key=fammid.get)
ins=[f"<p><b>{bestfam}</b> has the highest median Sharpe ({fammid[bestfam]:.2f}) — " + ", ".join(f"{k} {v:.2f}" for k,v in sorted(fammid.items(),key=lambda t:-t[1])) + ".</p>"]
for c in classes:
    b=max([r for r in P if r["class"]==c],key=lambda r:r["score"])
    ins.append(f"<p><b>{c}</b> — best portfolio <code>{b['id']}</code> ({b['family']} {json.dumps(b['params'])}): CAGR {f(b['cagr'])}, Sharpe {b['sharpe']:.2f}, max DD {f(b['max_dd'])}. {beat[c]}/{nbyc[c]} beat buy-and-hold ({f(bh[c],0)}).</p>")
ins.append("<p><b>Selection artefact warning</b>: with ~1,900 configurations the leaderboard top is expected to look good. What matters is the 63-day column, the cohort medians (a whole family doing well, not one lucky row), and whether it survives the next forward window.</p>")

qtm="""<p class="sub">26 files fetched (README, 10 level pages, 14 <code>qtmath</code> modules, SKILL.md) · MIT · numpy+scipy only.</p>
<ul class="tight">
<li><b>It is a maths library, not a strategy repo.</b> 50 formulas across 10 levels (probability → statistics → linear algebra → optimisation → time series → stochastic calculus → derivatives → portfolio/risk → microstructure → research/ML), 148 functions, plus an MCP server exposing them as tools.</li>
<li><b>Profitable?</b> Nothing in it places a trade: no signals, no positions, no returns. There is no claim to test, so the honest answer is "no strategy ships here".</li>
<li><b>What is useful</b>: level 2 (Sharpe t-stat, regression, multiple-testing haircuts), level 8 (Kelly, VaR, drawdown, risk parity) and level 10 (overfitting, purged CV, regimes) — exactly the tools this arena needs to keep 1,900 backtests honest.</li>
<li><b>Quality</b>: 209 tests, CI badge, every formula a small function with a one-line meaning — checkable rather than trust-me.</li>
<li><b>Verdict</b>: <span class="pill">reference, not alpha</span>.</li>
</ul>"""

tpl = open("template.html").read()
data={"generated":arena["generated_utc"],"counts":counts,"classes":arena["classes"],
      "portfolios":[{k:v for k,v in r.items() if k not in ("series","positions")} for r in P],
      "series":json.load(open("series.json")),"top_ids":list(json.load(open("series.json"))),
      "dist":dist,"cohorts":cohorts,"live":live,"ledger":json.load(open("ledger.json")),
      "gold":[{"class":c,"id":gold[c]["id"],"family":gold[c]["family"],"params":gold[c]["params"],"cagr":gold[c]["cagr"],
               "sharpe":gold[c]["sharpe"],"max_dd":gold[c]["max_dd"],"calmar":gold[c]["calmar"],"pf":gold[c]["pf"],
               "tail63":gold[c]["tail63"]} for c in classes if c in gold],
      "insights":""}
data["insights"]="".join(ins)
data["paper"]=livef.get("positions",[]) if "positions" in livef else []
data["papercounts"]=livef.get("counts",{})
data["papergen"]=livef.get("generated_utc","")
rep={"__SUBTITLE__":f"Paper-money arena · {counts['total']:,} portfolios · {arena['classes'][classes[0]]['start']} → {arena['classes'][classes[0]]['end']}",
     "__NPORT__":f"{counts['total']:,}","__GEN__":arena["generated_utc"].replace("T"," ").replace("+00:00"," UTC"),
     "__BESTCAGR__":f(best_cagr["cagr"]),"__BESTCAGRID__":best_cagr["id"],"__BESTSH__":f"{best_sh['sharpe']:.2f}",
     "__BESTSHID__":best_sh["id"],"__NGOLD__":str(ngold),"__NLIVE__":str(nlive),"__NBROKEN__":str(len(bad)),
     "__NPAGES__":str(len(crawl["pages"])),"__BROKENROWS__":brokenrows,
     "__CLASSOPS__":"".join(f"<option>{c}</option>" for c in classes),
     "__FAMOPS__":"".join(f"<option>{k}</option>" for k in dist),
     "__ASOF__":arena["classes"][classes[0]]["end"],
     "__NSYM__":str(sum(len(v) for v in eng["universes"].values())),
     "__QTM__":qtm,"__TEAM__":"<p class='sub'>Teammate briefs dispatched; sections land here when they reply.</p>",
     "__DATA__":json.dumps(data,default=str)}
out=tpl
for k,v in rep.items(): out=out.replace(k,v)
if 'class="honest"' not in out: out=out.replace('<body><div class="wrap">', '<body><div class="wrap">'+'<div class="honest" style="border:1px solid #7f1d1d;background:#1c0f0f;color:#fca5a5;padding:10px 14px;border-radius:10px;margin:0 0 16px;font-size:13px;line-height:1.45"><b>Read this before the numbers.</b> Every figure below is <b>in-sample backtest</b> on daily bars. The live production ledger (55,510 resolved trades) shows <b>no asset class with a statistically significant positive edge</b> — 11.1% win rate, −3.56% average return per trade, Sharpe ≈ −2.34 — and every one of 23 production algorithms is negative. So treat these rankings as <b>hypotheses</b>, not edges: they have passed no DSR/PBO gate and have zero forward record.</div>',1)
open("index.html","w").write(out); json.dump(data,open("data.json","w"),default=str)
print("index.html",len(out),"portfolios",counts["total"],"live",nlive,"cohorts",len(cohorts))
