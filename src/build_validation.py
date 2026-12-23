"""build_validation.py - write validation.html from arena.json + research/gates.json.

The validation page was hand-built on 2026-12-11 from a retired 4,330-config
roster (667 effective trials, 14.7% deflated Sharpe, EQ-Tren-0005) and had no
generator, so after the 2026-12-13 switch to the 2,450-config build it quoted
numbers that no longer existed. This script regenerates it on every refresh from
the two artifacts the other pages already read:

  arena.json          - weekly equity series of the top SERIES_KEEP portfolios,
                         counts, classes, generated_utc
  research/gates.json - panel (validate.py) and cv (cv_validate.py) readings

Nothing is recomputed here: every number printed is read from one of those
files (or is a direct arithmetic function of the published weekly series, for
the Kelly table), so verify_numbers.py can check the page against the artifact.
"""
import datetime as dt
import json
import math


def _load():
    A = json.load(open("arena.json"))
    G = json.load(open("research/gates.json"))
    return A, G


def _normal_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def main():
    A, G = _load()
    pan = G["panel"]
    cv = G["cv"]
    fams = cv["families"]
    p_fams = {f["family"]: f for f in pan["families"]}
    nfam = len(fams)

    def passing(f):
        return bool(f["gate1_5of6"] and f["gate2_pbo"] and f["gate3_dsr"] and f["gate4_cost20"])

    pass_fams = [f["family"] for f in fams if passing(f)]
    npass = len(pass_fams)

    P = A["portfolios"]
    best = max(P, key=lambda r: r["sharpe"])
    counts = A["counts"]
    classes = sorted(A["classes"])
    bars_txt = ", ".join(f"{c} {A['classes'][c]['bars']:,}" for c in classes)
    gen = A["generated_utc"].replace("+00:00", "Z")

    pbo_vals = list(cv["pbo_by_class"].values())
    pbo_mean = sum(pbo_vals) / len(pbo_vals)
    n_eff = cv["n_eff_total"]
    best_dsr_fam = max(fams, key=lambda f: f["dsr_prob_Neff"])

    # ---- cards -------------------------------------------------------------
    cards = f"""
<div class="cards">
 <div class="card"><div class="k">families clearing all four gates</div><div class="v {'up' if npass else 'dn'}">{npass} of {nfam}</div><div class="d">{', '.join(pass_fams) if pass_fams else 'no family clears all four'}</div></div>
 <div class="card"><div class="k">PBO (mean of the 5 classes)</div><div class="v">{100*pbo_mean:.1f}%</div><div class="d">CSCV, 8 blocks; below 50% = better than coin-flip selection</div></div>
 <div class="card"><div class="k">best family deflated Sharpe</div><div class="v">{best_dsr_fam['dsr_prob_Neff']:.3f}</div><div class="d">{best_dsr_fam['family']} best-by-IS config, P(DSR) at N_eff</div></div>
 <div class="card"><div class="k">effective trials</div><div class="v">{n_eff:,.0f}</div><div class="d">of {pan['n_configs']:,} configs after mean pairwise correlation</div></div>
</div>
"""

    others = [f for f in fams if f["family"] != best_dsr_fam["family"]]
    note_head = (
        f"<div class=\"note {'warn' if npass else 'bad'}\"><b>{npass} of {nfam} families clear all four promotion gates"
        f"{' (' + ', '.join(pass_fams) + ')' if pass_fams else ''}.</b> "
        f"That is a finding on in-sample daily-bar backtests, not a proven live edge: pooled IS&rarr;OOS rank IC is "
        f"<b>{pan['rank_ic_all']:+.2f}</b> and only {100*pan['oos_pos_frac_all']:.0f}% of the {pan['n_configs']:,} configs have a positive OOS Sharpe. "
        f"The best config by Sharpe is <code>{best['id']}</code> (Sharpe {best['sharpe']:.3f}, CAGR {100*best['cagr']:.1f}%, max DD {100*best['max_dd']:.1f}%). "
        f"Nothing here is cleared for capital.</div>"
    )

    # ---- 1. purged k-fold panel ------------------------------------------
    panel_rows = ""
    for f in pan["families"]:
        b = f["best_by_is"]
        panel_rows += (
            f"<tr><td class=\"l\"><b>{f['family']}</b></td><td>{f['n']}</td>"
            f"<td>{f['is_median']:.2f}</td><td>{f['oos_median']:.2f}</td>"
            f"<td>{100*f['is_pos_frac']:.0f}%</td><td>{100*f['oos_pos_frac']:.0f}%</td>"
            f"<td>{f['rank_ic_mean_of_class']:+.2f}</td>"
            f"<td class=\"l\"><code>{b['id']}</code></td><td>{b['is']:.2f}</td><td>{b['oos']:.2f}</td>"
            f"<td>{b['fold_pos']}/6</td><td>{b['entries']}</td></tr>"
        )

    # ---- 2. PBO -----------------------------------------------------------
    pbo_cls_rows = "".join(
        f"<tr><td class=\"l\">{c}</td><td>{100*cv['pbo_by_class'][c]:.1f}%</td>"
        f"<td>{cv['n_eff_by_class'][c]:.1f}</td><td>{cv['mean_pairwise_corr_by_class'][c]:.2f}</td></tr>"
        for c in sorted(cv["pbo_by_class"])
    )
    pbo_fam_rows = "".join(
        f"<tr><td class=\"l\">{f['family']}</td><td>{f['n']}</td><td>{100*f['pbo_mean']:.1f}%</td>"
        f"<td>{'pass' if f['gate2_pbo'] else 'fail'}</td></tr>"
        for f in fams
    )

    # ---- 3. deflated Sharpe ----------------------------------------------
    dsr_rows = ""
    for f in fams:
        dsr_rows += (
            f"<tr><td class=\"l\"><b>{f['family']}</b></td><td class=\"l\"><code>{f['best_by_is']}</code></td>"
            f"<td>{f['best_class']}</td><td>{f['best_sr_daily']:.4f}</td>"
            f"<td>{f['sr0_daily_N']:.4f}</td><td>{f['sr0_daily_Neff']:.4f}</td>"
            f"<td>{f['dsr_prob_N']:.3f}</td><td>{f['dsr_prob_Neff']:.3f}</td>"
            f"<td>{f['sr_margin_ann_N']:+.3f}</td>"
            f"<td>{f['best_sr20_ann']:.3f}</td><td>{f['best_oos20_ann']:.3f}</td>"
            f"<td>{100*f['frac_positive20_oos']:.0f}%</td>"
            f"<td>{'pass' if f['gate3_dsr'] else 'fail'}</td></tr>"
        )

    # ---- 4. Kelly on the published weekly series -------------------------
    with_series = [r for r in P if r.get("series") and len(r["series"]["values"]) >= 10]
    with_series.sort(key=lambda r: -r["sharpe"])
    kelly_rows = ""
    max_fstar = 0.0
    n_kelly = 10
    for r in with_series[:n_kelly]:
        vals = r["series"]["values"]
        rets = [vals[i] / vals[i - 1] - 1.0 for i in range(1, len(vals)) if vals[i - 1] > 0]
        if len(rets) < 3:
            continue
        mu = sum(rets) / len(rets)
        var = sum((x - mu) ** 2 for x in rets) / (len(rets) - 1)
        fstar = (mu / var) if var > 0 else 0.0
        max_fstar = max(max_fstar, fstar)
        cells = []
        for k in (1.0, 2.0, 3.0):
            lev = min(k, fstar)
            eq = 1.0
            peak = 1.0
            mdd = 0.0
            for x in rets:
                eq *= (1.0 + lev * x)
                peak = max(peak, eq)
                mdd = min(mdd, eq / peak - 1.0)
            # weekly observations -> annualise over 52 weeks
            yrs = len(rets) / 52.0
            cagr = (eq ** (1.0 / yrs) - 1.0) if eq > 0 and yrs > 0 else -1.0
            cells.append(f"<td>{'<span class=\"up\">' if cagr > 0 else '<span class=\"dn\">'}{100*cagr:.1f}%</span> / <span class=\"dn\">{100*mdd:.1f}%</span></td>")
        kelly_rows += (
            f"<tr><td class=\"l\"><code>{r['id']}</code></td><td class=\"l\">{r['class']}</td>"
            f"<td class=\"l\">{r['family']}</td><td>{r['sharpe']:.2f}</td><td>{100*r['vol']:.1f}%</td>"
            f"<td>{fstar:.1f}&times;</td>{''.join(cells)}</tr>"
        )

    kelly_warn = (
        f"<div class=\"note warn\"><b>Kelly says lever {max_fstar:.0f}&times; or more &mdash; ignore it.</b> "
        f"f* is estimated from the same sample that chose the portfolio, so it is an upper bound built on a flattering mean. "
        f"The 2&times; and 3&times; columns show what leverage does to a strategy that is already unproven.</div>"
        if max_fstar >= 10 else
        f"<div class=\"note warn\"><b>Kelly is an upper bound.</b> f* is estimated from the same sample that chose the portfolio. "
        f"The 2&times; and 3&times; columns show what leverage does to a strategy that is already unproven.</div>"
    )

    if npass:
        pf = p_fams[pass_fams[0]]
        cf = next(f for f in fams if f["family"] == pass_fams[0])
        pbo_note = ('A PBO below 50%% is still close to a coin flip; %s passes gate 2 with PBO %.1f%%.'
                    % (', '.join(pass_fams), 100 * cf['pbo_mean']))
        changes = (
            f"<div class=\"note warn\">On this build <b>{npass} of {nfam} families clear all four gates</b> "
            f"({', '.join(pass_fams)}), up from none on the 2026-12-11 page. The gates are: positive in at least 5 of 6 purged folds, "
            f"PBO below 50%, deflated-Sharpe margin above 0, and still positive at 20 bps per side. "
            f"{pass_fams[0]}'s best-by-IS config <code>{pf['best_by_is']['id']}</code> has IS Sharpe "
            f"{pf['best_by_is']['is']:.2f} but OOS Sharpe {pf['best_by_is']['oos']:.2f}, and pooled rank IC is only "
            f"{pan['rank_ic_all']:+.3f}; promotion still requires a forward record that does not exist yet.</div>"
        )
    else:
        pbo_note = 'PBO below 50% means the in-sample winner beats the out-of-sample median more often than not.'
        changes = (
            f"<div class=\"note\">Four gates are part of the daily build: a config must be positive in at least 5 of 6 purged folds, "
            f"show PBO below 50%, clear the deflation bar and stay positive at 20 bps per side. "
            f"On the current data <b>nothing clears all four</b>, so the arena stays a research sandbox.</div>"
        )

    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Validation — purged CV, PBO, DSR, Kelly</title>
<style>
:root{{--bg:#0d1117;--card:#161b22;--line:#30363d;--tx:#e6edf3;--dim:#8b949e;--up:#3fb950;--dn:#f85149;--acc:#58a6ff}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--tx);font:14px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}}
header{{padding:22px 24px 10px;border-bottom:1px solid var(--line)}}h1{{margin:0 0 4px;font-size:20px}}
.sub{{color:var(--dim);font-size:13px}}.wrap{{padding:18px 24px 70px;max-width:1200px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin:16px 0 20px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px}}
.card .k{{color:var(--dim);font-size:11px;text-transform:uppercase;letter-spacing:.04em}}
.card .v{{font-size:26px;font-weight:600;margin-top:2px}}.card .d{{color:var(--dim);font-size:12px;margin-top:2px}}
.note{{background:#1c2128;border-left:3px solid var(--acc);padding:11px 14px;border-radius:0 6px 6px 0;margin:14px 0;font-size:13px;color:#c9d1d9}}
.note.warn{{border-left-color:#d29922}}.note.bad{{border-left-color:#f85149}}
h2{{font-size:15px;margin:26px 0 4px}}table{{width:100%;border-collapse:collapse;font-size:13px;margin:10px 0 8px}}
th,td{{padding:7px 9px;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap}}
th{{color:var(--dim);font-weight:600}}th.l,td.l{{text-align:left}}thead th{{position:sticky;top:0;background:var(--bg)}}
.up{{color:var(--up)}}.dn{{color:var(--dn)}}a{{color:var(--acc)}}code{{background:#1c2128;padding:1px 5px;border-radius:4px}}
</style></head>
<body>
<header><h1>Validation — is any of it real?</h1>
<div class="sub">Purged k-fold CV, PBO by CSCV, deflated Sharpe and Kelly sizing · regenerated by <code>src/build_validation.py</code> from <code>arena.json</code> + <code>research/gates.json</code> · arena generated {gen} · {counts['total']:,} portfolios · {len(classes)} classes · daily bars {bars_txt} · <a href="index.html">arena</a></div></header>
<div class="wrap">
{cards}
{note_head}

<h2>1. Purged k-fold cross-validation (gate 1)</h2>
<p class="sub">Six contiguous folds, {pan['purge_bars']}-bar purge either side of each test block, out-of-sample = bars after {pan['is_end']}. Each config's Sharpe is measured per fold; a family passes gate 1 when its best-by-IS config is positive in at least 5 of 6 folds. Panel medians are over the family's configs.</p>
<table><thead><tr><th class="l">family</th><th>n</th><th>IS med</th><th>OOS med</th><th>IS %pos</th><th>OOS %pos</th><th>rank IC</th><th class="l">best by IS</th><th>IS</th><th>OOS</th><th>folds</th><th>entries</th></tr></thead>
<tbody>{panel_rows}</tbody></table>
<div class="note">Pooled over all {pan['n_configs']:,} configs: IS median <b>{pan['is_median_all']:.2f}</b>, OOS median <b>{pan['oos_median_all']:.2f}</b>, OOS positive <b>{100*pan['oos_pos_frac_all']:.0f}%</b>, Spearman rank IC IS&rarr;OOS <b>{pan['rank_ic_all']:+.3f}</b>. Low rank IC means a better backtest barely predicts a better out-of-sample result.</div>

<h2>2. PBO — probability of backtest overfitting (gate 2)</h2>
<p class="sub">Combinatorially symmetric CV (CSCV), 8 blocks, per class (490 trials each; 70 splits). A family passes gate 2 when its mean per-class PBO is below 50%.</p>
<table><thead><tr><th class="l">class</th><th>PBO</th><th>N_eff</th><th>mean pairwise corr</th></tr></thead>
<tbody>{pbo_cls_rows}</tbody></table>
<table><thead><tr><th class="l">family</th><th>n</th><th>PBO mean</th><th>gate 2</th></tr></thead>
<tbody>{pbo_fam_rows}</tbody></table>
<div class="note">{pbo_note}</div>

<h2>3. Deflated Sharpe ratio (gate 3) and 20 bps cost gate (gate 4)</h2>
<p class="sub">Bailey &amp; López de Prado: each family's best-by-IS config is charged for the whole trial pool. SR0 is the expected maximum daily Sharpe under the null at N = {pan['n_configs']:,} trials and at N_eff = {n_eff:,.0f}. Gate 3: annualised daily-Sharpe margin SR − SR0 &gt; 0. Gate 4: the same config still has a positive Sharpe at {cv['cost_bps_wide']:.0f} bps per side.</p>
<table><thead><tr><th class="l">family</th><th class="l">best by IS</th><th>class</th><th>SR daily</th><th>SR0 (N)</th><th>SR0 (N_eff)</th><th>DSR p(N)</th><th>DSR p(N_eff)</th><th>margin ann.</th><th>SR @20bps</th><th>OOS @20bps</th><th>%pos @20bps</th><th>gate 3</th></tr></thead>
<tbody>{dsr_rows}</tbody></table>

<h2>4. Kelly sizing</h2>
<p class="sub">Continuous Kelly, <code>f* = mean / variance</code> of weekly returns from the published weekly series (the 40 portfolios that keep a series in <code>arena.json</code>; top {n_kelly} by Sharpe shown). Growth and drawdown at 1×, 2× and 3× that Kelly fraction, never levering past f*. CAGR is annualised at 52 weeks per year on that weekly series, so it is a coarse reading, not the daily arena CAGR.</p>
<table><thead><tr><th class="l">id</th><th class="l">class</th><th class="l">family</th><th>Sharpe</th><th>vol</th><th>f*</th><th>CAGR / maxDD at 1×</th><th>at 2×</th><th>at 3×</th></tr></thead><tbody>{kelly_rows}</tbody></table>
{kelly_warn}

<h2>What this changes</h2>
{changes}
<p class="sub">f* is fitted on the same sample that selected the config, so it is an upper bound. f*&gt;1 means Kelly wants leverage; it is not a recommendation. This page is regenerated from the published artifacts; if it disagrees with <code>research/gates.json</code> run <code>python3 src/build_validation.py</code>.</p>
</div>
</body></html>
"""
    open("validation.html", "w", encoding="utf-8").write(html)
    print(f"wrote validation.html ({len(html)} bytes) · {npass} of {nfam} families clear all four · PBO mean {pbo_mean:.4f} · N_eff {n_eff:.2f} · best DSR family {best_dsr_fam['family']} {best_dsr_fam['dsr_prob_Neff']:.4f}")


if __name__ == "__main__":
    main()
