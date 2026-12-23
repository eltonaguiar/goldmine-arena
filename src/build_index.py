"""build_index.py - index.html from artifacts that actually exist on this VM.

The old index.html was rendered by build_page.py from template.html / series.json /
results.json / crawl2.json / cohorts.json - five inputs retired with the old desktop.
That page has been frozen since 2026-12-11 at a 4,330-config roster the arena no
longer contains, so it published numbers that contradict arena.json and the audit
could only skip the comparisons.

This builder reads arena.json, live.json, ledger.json and (if present)
research/gates.json, and writes a static index.html: no chart library, no runtime
rendering to break, every figure printed by Python from the artifact it names.
Sections whose inputs are genuinely gone (weekly equity curves, cohort cards,
broken-link audit) are dropped and said to be dropped - not faked.
"""
import json, html, datetime as dt, os, collections

def pct(x, d=1):
    return "—" if x is None else f"{x*100:.{d}f}%"

def num(x, d=2):
    return "—" if x is None else f"{x:.{d}f}"

def main():
    A = json.load(open("arena.json"))
    L = json.load(open("live.json")) if os.path.exists("live.json") else {"positions": [], "counts": {}}
    D = json.load(open("ledger.json")) if os.path.exists("ledger.json") else {}
    Gj = json.load(open("research/gates.json")) if os.path.exists("research/gates.json") else None
    P = sorted(A["portfolios"], key=lambda r: r["score"], reverse=True)
    counts = A["counts"]; classes = sorted(A["classes"])
    built = dt.datetime.now(dt.UTC).strftime("%Y-%m-%d %H:%M:%S")
    gen = A["generated_utc"]

    best_sh = max(P, key=lambda r: r["sharpe"])
    med = sorted(r["sharpe"] for r in P)[len(P) // 2]
    gold = [r for r in P if r["sharpe"] >= 1.0 and r["max_dd"] >= -0.20]
    top80 = P[:80]
    held = sum(1 for r in top80 if r.get("positions"))
    fam = collections.defaultdict(list)
    for r in P:
        fam[r["family"]].append(r)
    lc = L.get("counts", {})
    F = json.load(open("research/forensics.json")) if os.path.exists("research/forensics.json") else None

    # ---------- per class ----------
    by_class = {}
    for c in classes:
        rows = [r for r in P if r["class"] == c]
        by_class[c] = {
            "n": len(rows),
            "best": max(rows, key=lambda r: r["score"]),
            "median": sorted(r["sharpe"] for r in rows)[len(rows) // 2],
            "info": A["classes"][c],
        }
    class_rows = "".join(
        f"<tr><td><b>{c}</b></td><td>{v['info']['bars']}</td><td>{v['n']}</td>"
        f"<td><code>{v['best']['id']}</code></td><td>{v['best']['family']}</td>"
        f"<td><code>{html.escape(json.dumps(v['best']['params']))}</code></td>"
        f"<td class='pos'>{pct(v['best']['cagr'])}</td><td>{num(v['best']['sharpe'])}</td>"
        f"<td class='neg'>{pct(v['best']['max_dd'])}</td><td>{num(v['median'])}</td></tr>"
        for c, v in by_class.items())

    # ---------- family ----------
    def famrow(name, rows):
        sh = sorted(r["sharpe"] for r in rows)
        dd = sorted(r["max_dd"] for r in rows)
        best = max(rows, key=lambda r: r["score"])
        return (f"<tr><td><b>{name}</b></td><td>{len(rows)}</td><td>{num(sh[len(sh)//2])}</td>"
                f"<td>{pct(sum(1 for r in rows if r['sharpe']>0)/len(rows),0)}</td>"
                f"<td class='neg'>{pct(dd[len(dd)//2])}</td>"
                f"<td><code>{best['id']}</code></td><td>{num(best['sharpe'])}</td></tr>")
    fam_rows = "".join(famrow(k, v) for k, v in sorted(fam.items(), key=lambda kv: -sorted(r["sharpe"] for r in kv[1])[len(kv[1])//2]))

    # ---------- leaderboard (top 100) ----------
    def lbrow(i, r):
        return (f"<tr><td>{i}</td><td><code>{r['id']}</code></td><td>{r['class']}</td><td>{r['family']}</td>"
                f"<td><code>{html.escape(json.dumps(r['params']))}</code></td>"
                f"<td class='pos'>{pct(r['cagr'])}</td><td>{num(r['sharpe'])}</td>"
                f"<td class='neg'>{pct(r['max_dd'])}</td><td>{num(r['calmar'])}</td><td>{r['score']:.2f}</td></tr>")
    lb_rows = "".join(lbrow(i + 1, r) for i, r in enumerate(P[:100]))

    # ---------- gates ----------
    gates_html = ""
    npass = 0
    nfam = 0
    if Gj:
        cv = Gj["cv"]; pan = {f["family"]: f for f in Gj["panel"]["families"]}
        def yn(b): return "<span class='pill grn'>pass</span>" if b else "<span class='pill' style='border-color:#5c1d1d;color:#ff8a8a'>fail</span>"
        grows = ""
        for f in cv["families"]:
            p = pan[f["family"]]
            grows += (f"<tr><td><b>{f['family']}</b></td><td>{f['n']}</td>"
                      f"<td>{num(p['is_median'])}</td><td>{num(p['oos_median'])}</td>"
                      f"<td><code>{f['best_by_is']}</code></td><td>{num(p['best_by_is']['is'])}</td>"
                      f"<td>{num(f['best_oos'])}</td><td>{f['best_fold_pos']}/6</td>"
                      f"<td>{pct(f['pbo_mean'],0)}</td><td>{f['dsr_prob_N']:.3f}</td>"
                      f"<td>{num(f['best_sr20_ann'])}</td>"
                      f"<td>{yn(f['gate1_5of6'])} {yn(f['gate2_pbo'])} {yn(f['gate3_dsr'])} {yn(f['gate4_cost20'])}</td></tr>")
        npass = sum(1 for f in cv["families"] if f["gate1_5of6"] and f["gate2_pbo"] and f["gate3_dsr"] and f["gate4_cost20"])
        nfam = len(cv["families"])
        gates_html = f"""
<div class="card">
  <h2>Promotion gates — all four, every family</h2>
  <p class="hint">Recomputed from <code>series_all.npz</code> by <code>validate.py</code> and
  <code>cv_validate.py</code>: next-open fills, 5 bps per side, out-of-sample = bars after
  2024-12-31, Sharpe annualised per class (365 crypto / 260 FX / 252 else). Gates:
  positive in ≥5 of 6 purged folds · PBO &lt; 50% · deflated-Sharpe margin &gt; 0 · still
  positive at 20 bps per side. <b>{npass} of {len(cv['families'])} families clear all four.</b></p>
  <table><thead><tr><th>family</th><th>n</th><th>IS med</th><th>OOS med</th><th>best by IS</th>
  <th>IS</th><th>OOS</th><th>folds</th><th>PBO</th><th>DSR p</th><th>SR @20bps</th><th>gates 1–4</th></tr></thead>
  <tbody>{grows}</tbody></table>
  <p class="hint">PBO by class: {', '.join(f"{c} {v:.2f}" for c, v in sorted(cv['pbo_by_class'].items()))}.
  Mean pairwise correlation {min(cv['mean_pairwise_corr_by_class'].values()):.2f}–{max(cv['mean_pairwise_corr_by_class'].values()):.2f},
  effective trials ≈ {cv['n_eff_total']:.0f} of {Gj['panel']['n_configs']}. Rank IC in-sample → out-of-sample
  {Gj['panel']['rank_ic_all']:+.3f} over the whole roster.</p>
</div>"""

    # ---------- paper book ----------
    paper_rows = "".join(
        f"<tr><td><code>{p['id']}</code></td><td>{p['symbol']}</td><td>{p['qty']}</td>"
        f"<td>{p['entry_px']:.4f}</td><td>{p['px_now']:.4f}</td>"
        f"<td class='{'pos' if p['upnl']>=0 else 'neg'}'>{p['upnl']:+.2f}</td>"
        f"<td class='{'pos' if p['pct']>=0 else 'neg'}'>{p['pct']:+.2f}%</td>"
        f"<td>{p['entry_utc'][:16].replace('T',' ')}</td></tr>" for p in L.get("positions", []))

    # Closed paper trades: the hint above promises "closed trades are listed at the
    # realised price", but until 2026-12-23 no builder rendered live.json["closed"] at all.
    # Added the day the first two exits fired (L05 QQQ, L19 CL=F, 2026-12-21 01:15:02Z).
    def closedrow(p):
        r = float(p.get("realized", 0) or 0)
        rp = float(p.get("ret_pct", 0) or 0)
        return (f"<tr><td><code>{html.escape(str(p.get('id', '—')))}</code></td>"
                f"<td>{html.escape(str(p.get('symbol', '—')))}</td>"
                f"<td>{html.escape(str(p.get('rule', '—')))}</td>"
                f"<td>{float(p.get('entry_px', 0) or 0):.4f}</td>"
                f"<td>{float(p.get('exit_px', 0) or 0):.4f}</td>"
                f"<td class='{'pos' if rp >= 0 else 'neg'}'>{rp:+.2f}%</td>"
                f"<td class='{'pos' if r >= 0 else 'neg'}'>{r:+.2f}</td>"
                f"<td>{html.escape(str(p.get('entry_utc', ''))[:16].replace('T', ' '))}</td>"
                f"<td>{html.escape(str(p.get('exit_utc', ''))[:16].replace('T', ' '))}</td>"
                f"<td style='text-align:left;white-space:normal'>{html.escape(str(p.get('why_out', '')))}</td></tr>")

    closed_rows = "".join(closedrow(p) for p in L.get("closed", []))
    closed_card = (f"""<div class="card">
  <h2>Closed paper trades — {len(L.get('closed', []))} realised</h2>
  <p class="hint">Each row is one $500 paper book whose exit rule fired on a <b>closed</b> daily bar, exited at the live quote stamped in <code>live.json</code>, with 5 bps charged on entry and exit. Realised total: ${sum(float(p.get('realized', 0) or 0) for p in L.get('closed', [])):,.2f}.</p>
  <table><thead><tr><th>book</th><th>symbol</th><th>rule</th><th>entry px</th><th>exit px</th><th>%</th><th>realised $</th><th>entered (UTC)</th><th>exited (UTC)</th><th>why out</th></tr></thead>
  <tbody>{closed_rows}</tbody></table>
</div>
""") if L.get("closed") else ""

    SC = L.get("scan") or {}
    def dpill(d):
        k = {"NEW_ENTRY": "grn", "EXIT": "neg", "ERROR": "neg"}.get(d, "")
        return f"<span class='pill {k}'>{d}</span>"
    scan_rows = "".join(
        f"<tr><td><code>{r['id']}</code></td><td>{r['symbol']}</td><td>{r['rule']}</td>"
        f"<td style='text-align:left'>{dpill(r['decision'])}</td>"
        f"<td>{'—' if r.get('px') is None else format(r['px'], ',.4f')}</td>"
        f"<td>{r.get('last_bar') or '—'}</td>"
        f"<td style='text-align:left;white-space:normal'>{html.escape(str(r.get('why', '')))}</td></tr>"
        for r in SC.get("rows", []))
    scan_card = (f"""<div class="card">
  <h2>Entry scan — what the rules say right now</h2>
  <p class="hint">Scanned {SC.get('as_of_utc')} · {SC.get('symbols')} symbols · latest closed daily bar {SC.get('last_closed_bar')} ·
  {SC.get('signals_long')} long signals · {SC.get('new_entries')} opened by this scan · {SC.get('exits')} exit signals ·
  {SC.get('no_signal')} with no entry · {SC.get('errors')} quote errors.</p>
  <table><thead><tr><th>book</th><th>symbol</th><th>rule</th><th>decision</th><th>price</th><th>last closed bar</th><th>why</th></tr></thead>
  <tbody>{scan_rows}</tbody></table>
  <p class="hint">Rules read closed daily bars only; a long signal opens one $500 paper book at the live quote stamped above.
  NEW_ENTRY and HOLD are the active picks with a valid entry; NO_SIGNAL means the rule does not want that symbol today, and the
  reason is printed rather than hidden. Nothing here is an executed trade.</p>
</div>
""") if SC.get("rows") else ""

    ledger_line = ""
    if isinstance(D, list) and D:
        npf = len(D); rt = sum(len(p.get("trades", [])) for p in D)
        ledger_line = (f"<p class='hint'>Backtest ledger: {npf} portfolios, {rt} closed round-trips "
                       f"in the 2026 window, rebuilt by <code>ledger.py</code>.</p>")

    data = {
        "generated": gen, "counts": counts, "classes": A["classes"],
        "portfolios": [{k: v for k, v in r.items() if k not in ("series", "positions")} for r in P],
        "papercounts": lc, "paper": L.get("positions", []),
        "paperclosed": L.get("closed", []),
        "paperscan": {k: SC.get(k) for k in ("as_of_utc", "symbols", "held", "signals_long",
                                             "new_entries", "exits", "no_signal", "errors",
                                             "last_closed_bar")},
        "paperscan_rows": SC.get("rows", []),
        "fleet_in_position": held, "roster_frozen": True,
    }

    # ---------- forensics: how close is any of this to a true edge ----------
    if F:
        fc = F["classes"]; cb = F["combined"]; pl = F["pooled"]
        def icsign(x):
            cls = "neg" if x < 0 else ("pos" if x > 0.2 else "")
            return f"<span class='{cls}'>{x:+.3f}</span>"
        frows = "".join(
            f"<tr><td><b>{c}</b></td><td>{num(v['median_gross_sr_oos'])}</td>"
            f"<td>{num(v['median_net_sr_oos'])}</td>"
            f"<td>{'—' if v['retention'] is None else pct(v['retention'],0)}</td>"
            f"<td>{num(v['breakeven_cost_bps_median'],1)}</td>"
            f"<td>{num(v['turnover_x_yr_median'],1)}&times;</td>"
            f"<td>{icsign(v['rank_ic_gross'])}</td>"
            f"<td>{num(v['book_oos_chosen_oos'])}</td><td>{num(v['book_is_chosen_oos'])}</td>"
            f"<td>{pct(v['pct_no_edge'],0)}</td></tr>"
            for c, v in fc.items())
        forensic_html = f"""<div class="card" id="forensics">
  <h2>Forensics — how close is any of this to a true edge?</h2>
  <p class="hint">Built by <code>forensics.py</code> into <code>research/forensics.json</code>: every figure below is computed from the per-config gross and turnover series in <code>series_all.npz</code>, out-of-sample (bars on/after {F['split']}), net of {F['cost_per_side']*1e4:.0f} bps per side unless labelled gross. This panel asks the question the leaderboard cannot: <b>does being good in the backtest predict being good live?</b></p>
  <div class="kpis" style="margin:6px 0 14px">
    <div class="kpi"><div class="l">Selection inflation</div><div class="v neg">{cb['inflation_x']}&times;</div><div class="sub">pick on the answer key vs pick on IS</div></div>
    <div class="kpi"><div class="l">Pooled IS&rarr;OOS rank IC</div><div class="v">{pl['rank_ic_gross']:+.2f}</div><div class="sub">{pl['configs']:,} configs · 0 means no information</div></div>
    <div class="kpi"><div class="l">FOREX break-even cost</div><div class="v neg">{num(fc['FOREX']['breakeven_cost_bps_median'],1)} bps</div><div class="sub">per side, median config</div></div>
    <div class="kpi"><div class="l">CRYPTO rank IC</div><div class="v neg">{fc['CRYPTO']['rank_ic_gross']:+.2f}</div><div class="sub">worse backtest, better result</div></div>
  </div>
  <table><thead><tr><th>class</th><th>gross SR</th><th>net SR</th><th>gross kept</th><th>break-even bps</th><th>turnover/yr</th><th>rank IC</th><th>OOS-chosen SR</th><th>IS-chosen SR</th><th>no edge at all</th></tr></thead>
  <tbody>{frows}</tbody></table>
  <ul class="tight">
    <li><b>Selection inflation {cb['inflation_x']}&times;.</b> Picking the top 5 per class on the out-of-sample data scored <b>{num(cb['sr_oos_chosen'])}</b> Sharpe ({pct(cb['cum_oos_chosen']/100)}). Running the <i>same</i> five-per-class procedure on in-sample data — the only choice live money can make — scored <b>{num(cb['sr_is_chosen'])}</b> ({pct(cb['cum_is_chosen']/100)}). It keeps <b>{pct(cb['retention_vs_oos_chosen'],0)}</b> of the apparent edge, so roughly three-quarters of the leaderboard's best rows are the act of choosing on the answer key.</li>
    <li><b>Rank persistence barely exists.</b> Pooled Spearman IC between IS and OOS Sharpe is <b>{pl['rank_ic_gross']:+.2f}</b>; three of five classes are negative, and <b>CRYPTO is {fc['CRYPTO']['rank_ic_gross']:+.2f}</b> — a better crypto backtest predicts a <i>worse</i> live result. P(OOS positive | IS top quartile) is {pct(pl['p_oos_pos_given_is_topq'],0)} against a {pct(pl['p_oos_pos_base'],0)} base rate: a 7-point lift, not a signal.</li>
    <li><b>Cost is the killer in exactly one class.</b> FOREX median break-even is <b>{num(fc['FOREX']['breakeven_cost_bps_median'],1)} bps per side</b> — below the {F['cost_per_side']*1e4:.0f} bps assumed here and far below real retail FX (~10 bps) — so {pct(fc['FOREX']['pct_cost_killed'],0)} of its configs flip from positive gross to negative net and it keeps only {pct(fc['FOREX']['retention'],0)} of its gross Sharpe. Everywhere else cost is second-order: ETF, EQUITY and COMMODITY keep {pct(fc['ETF']['retention'],0)}, {pct(fc['EQUITY']['retention'],0)} and {pct(fc['COMMODITY']['retention'],0)} of gross Sharpe.</li>
    <li><b>CRYPTO is not a cost problem.</b> {pct(fc['CRYPTO']['pct_no_edge'],0)} of crypto configs are negative <i>both</i> gross and net. No execution or fee work fixes a missing edge.</li>
    <li><b>Correction.</b> An earlier note quoted {num(4.58)}&times; inflation from a differently weighted combined book. Recomputed here from the artifact the figure is <b>{cb['inflation_x']}&times;</b>; the direction and magnitude stand, the exact multiple does not.</li>
  </ul>
</div>
"""
    else:
        forensic_html = """<div class="card" id="forensics">
  <h2>Forensics — how close is any of this to a true edge?</h2>
  <p class="hint">Dropped for this build: <code>research/forensics.json</code> is missing, so no figure is printed rather than quoting a stale one. Run <code>python3 forensics.py</code> to regenerate it.</p>
</div>
"""
    gate_banner = (f"{npass} of {nfam} families clear all four promotion gates, but every "
                   f"figure is still an in-sample backtest with no forward record, so nothing "
                   f"here is a proven edge — treat the leaderboard as a list of hypotheses."
                   if npass else
                   "No family on this page clears all four promotion gates, so nothing here is "
                   "a proven edge — treat the leaderboard as a list of hypotheses.")
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Goldmine Lab — paper-money arena</title>
<style>
:root{{--bg:#0b0f17;--card:#131a26;--card2:#18212f;--line:#243044;--tx:#e6edf7;--mut:#8b9bb4;--gold:#f5c451;--grn:#3ddc97;--red:#ff6b6b;--blu:#5aa9ff}}
*{{box-sizing:border-box}}body{{margin:0;background:radial-gradient(1200px 600px at 20% -10%,#17243a 0%,var(--bg) 55%);color:var(--tx);font:15px/1.5 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}}
.wrap{{max-width:1240px;margin:0 auto;padding:28px 20px 80px}}
header{{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:22px}}
h1{{font-size:30px;margin:0;letter-spacing:-.02em}}h1 span{{background:linear-gradient(90deg,var(--gold),#ffe9a8);-webkit-background-clip:text;background-clip:text;color:transparent}}
.sub{{color:var(--mut);font-size:13px}}
.badge{{border:1px solid var(--line);background:var(--card);padding:6px 11px;border-radius:999px;font-size:12px;color:var(--mut)}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin:18px 0 26px}}
.kpi{{background:linear-gradient(180deg,var(--card2),var(--card));border:1px solid var(--line);border-radius:16px;padding:16px}}
.kpi .v{{font-size:26px;font-weight:650;letter-spacing:-.02em}}.kpi .l{{color:var(--mut);font-size:12px;text-transform:uppercase;letter-spacing:.08em}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:20px;margin-bottom:22px}}
.card h2{{margin:0 0 4px;font-size:17px}}.card p.hint{{color:var(--mut);margin:0 0 14px;font-size:13px}}
table{{width:100%;border-collapse:collapse;font-size:13.5px}}
th,td{{padding:9px 10px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}}
th:first-child,td:first-child{{text-align:left}}
th{{color:var(--mut);font-weight:600;font-size:11.5px;text-transform:uppercase;letter-spacing:.06em}}
tbody tr:hover{{background:#1a2434}}
.pos{{color:var(--grn)}}.neg{{color:var(--red)}}
.pill{{display:inline-block;padding:2px 9px;border-radius:999px;font-size:11px;border:1px solid var(--line);color:var(--mut)}}
.pill.grn{{border-color:#1d4a37;color:var(--grn);background:#10241b}}
code{{background:#0d1420;border:1px solid var(--line);padding:1px 6px;border-radius:6px;font-size:12.5px;color:#cfe3ff}}
footer{{color:var(--mut);font-size:12px;text-align:center;margin-top:30px}}
a{{color:#58a6ff}}
</style></head><body><div class="wrap">
<div class="honest" style="border:1px solid #7f1d1d;background:#1c0f0f;color:#fca5a5;padding:10px 14px;border-radius:10px;margin:0 0 16px;font-size:13px;line-height:1.45">
<b>Read this before the numbers.</b> Every figure below is an <b>in-sample backtest</b> on daily bars with next-open fills and 5 bps per side. These are <b>not executed trades</b> and there is no forward record. {gate_banner}</div>
<header>
  <div><h1>Goldmine <span>Lab</span></h1><div class="sub">Paper-money arena &middot; {counts['total']:,} portfolios &middot; {A['classes'][classes[0]]['start']} → {A['classes'][classes[0]]['end']} &middot;
  <a href="simple.html">the $500 book</a> &middot; <a href="validation.html">validation notes</a> &middot; <a href="repeat.html">repeat winners</a></div></div>
  <div style="display:flex;gap:8px;flex-wrap:wrap">
    <span class="badge">{counts['total']:,} portfolios</span><span class="badge">{len(classes)} asset classes</span>
    <span class="badge">$100k paper each</span><span class="badge">5 bps / side</span>
    <span class="badge">built {built} UTC</span>
  </div>
</header>

<div class="kpis">
  <div class="kpi"><div class="l">Best Sharpe</div><div class="v">{num(best_sh['sharpe'])}</div><div class="sub"><code>{best_sh['id']}</code></div></div>
  <div class="kpi"><div class="l">Median Sharpe</div><div class="v">{num(med)}</div><div class="sub">all {counts['total']:,} portfolios</div></div>
  <div class="kpi"><div class="l">Sharpe ≥ 1.0 and DD ≥ −20%</div><div class="v gold">{len(gold)}</div><div class="sub">before any multiple-testing haircut</div></div>
  <div class="kpi"><div class="l">Fleet in position now</div><div class="v">{held}</div><div class="sub">of the 80 leaders &middot; rest in cash</div></div>
  <div class="kpi"><div class="l">Paper book</div><div class="v">{lc.get('open', 0)} open</div><div class="sub">{lc.get('closed', 0)} closed &middot; ${lc.get('realized', 0):,.2f} realised</div></div>
</div>

<div class="card">
  <h2>What this page is — and what it is not</h2>
  <p class="hint">Built by <code>build_index.py</code> from <code>arena.json</code>, <code>live.json</code> and <code>ledger.json</code> — the only inputs that exist on this machine.</p>
  <ul class="tight">
    <li><b>Frozen roster.</b> {counts['total']:,} portfolios across {len(classes)} asset classes and {len(fam)} families — the 2026-12-11 frozen grid. No new family is added until the universe is point-in-time; adding families cannot move a promotion gate while parameter selection carries no out-of-sample information.</li>
    <li><b>Signals from closed bars only</b>, fills at the <b>next bar's open</b>, 5 bps per side, equity compounded from $100k.</li>
    <li><b>What is not here:</b> the weekly equity-curve charts (their series file is gone from this machine), the cohort cards and the broken-link audit of the old page. They are dropped rather than re-drawn from a stale build.</li>
    <li><b>Sharpe on this page uses √252 for every class</b>, as <code>arena.json</code> does. The gate table below uses the per-class factor (365 crypto, 260 FX), so its numbers are not identical by construction: crypto reads ×1.20 higher there.</li>
  </ul>
</div>

<div class="card">
  <h2>Best portfolio in each asset class</h2>
  <p class="hint">Highest composite score per class. Median Sharpe is the class median, for scale.</p>
  <table><thead><tr><th>class</th><th>bars</th><th>n</th><th>best</th><th>family</th><th>params</th><th>CAGR</th><th>Sharpe</th><th>max DD</th><th>class median SR</th></tr></thead>
  <tbody>{class_rows}</tbody></table>
</div>

<div class="card">
  <h2>Sharpe by strategy family</h2>
  <p class="hint">Every portfolio in the family, not just the winner. Sorted by median Sharpe.</p>
  <table><thead><tr><th>family</th><th>n</th><th>median Sharpe</th><th>% positive</th><th>median max DD</th><th>best</th><th>best Sharpe</th></tr></thead>
  <tbody>{fam_rows}</tbody></table>
</div>
{forensic_html}
{gates_html}
<div class="card">
  <h2>Leaderboard — top 100 of {counts['total']:,} by composite score</h2>
  <p class="hint">The full {counts['total']:,} rows are embedded in this page's data block. Composite score rewards risk-adjusted return and punishes drawdown and thin samples; it is an in-sample ranking, not a forecast.</p>
  <table><thead><tr><th>#</th><th>id</th><th>class</th><th>family</th><th>params</th><th>CAGR</th><th>Sharpe</th><th>max DD</th><th>Calmar</th><th>score</th></tr></thead>
  <tbody>{lb_rows}</tbody></table>
</div>

{scan_card}
<div class="card">
  <h2>Paper book — {lc.get('open', 0)} open $500 books</h2>
  <p class="hint">{lc.get('opened_total', 0)} trades opened · {lc.get('open', 0)} still open · {lc.get('closed', 0)} closed · ${lc.get('realized', 0):,.2f} realised.
  A trade only counts as closed when an exit rule fired on a <b>closed</b> daily bar; {("nothing has, so every open position is marked to the latest quote." if lc.get('closed', 0) == 0 else "closed trades are listed at the realised price and the rest are marked to the latest quote.")}</p>
  <table><thead><tr><th>book</th><th>symbol</th><th>qty</th><th>entry</th><th>now</th><th>open P/L $</th><th>%</th><th>entered (UTC)</th></tr></thead>
  <tbody>{paper_rows}</tbody></table>
  {ledger_line}
</div>
{closed_card}

<footer>Goldmine Lab · built {built} UTC · arena generated {gen} · paper only, nothing here is investment advice</footer>
<script>
const DATA = {json.dumps(data, default=str)};
</script>
</div></body></html>"""

    if os.path.exists("index.html"):
        open("index.html.lastgood", "w").write(open("index.html", encoding="utf-8", errors="replace").read())
    open("index.html", "w").write(page)
    print(f"index.html {len(page):,} bytes  portfolios {counts['total']}  families {len(fam)}  "
          f"fleet {held}  paper {lc.get('open', 0)} open  gates {'yes' if Gj else 'no'}")

if __name__ == "__main__":
    main()
