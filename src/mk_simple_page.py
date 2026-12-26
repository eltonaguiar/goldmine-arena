import json, math
d = json.load(open("simple.json"))
L, B, M, N = d["live"], d["backtest"], d["market"], d["now_signal"]
ch = d["chart"]
try:
    _counts = json.load(open("live.json")).get("counts", {})
except (OSError, ValueError):
    _counts = {}
COUNTS = (f"{_counts['opened_total']} trades opened · {_counts['open']} open · {_counts['closed']} closed"
          if {"opened_total", "open", "closed"} <= set(_counts) else "")

# ---------- candlestick SVG ----------
W, H, PADL, PADR, PADT, PADB = 980, 340, 64, 12, 14, 30
n = len(ch["dates"])
lo = min(ch["l"]); hi = max(ch["h"])
rng = (hi - lo) or 1
def X(i): return PADL + (W - PADL - PADR) * (i + .5) / n
def Y(p): return PADT + (H - PADT - PADB) * (1 - (p - lo) / rng)
step = (W - PADL - PADR) / n
bw = max(1.6, step * 0.62)
parts = []
for k in range(5):
    p = lo + rng * k / 4
    parts.append(f'<line x1="{PADL}" x2="{W-PADR}" y1="{Y(p):.1f}" y2="{Y(p):.1f}" stroke="#1f2937" stroke-width="1"/>')
    parts.append(f'<text x="{PADL-8}" y="{Y(p)+4:.1f}" fill="#64748b" font-size="11" text-anchor="end">{p:,.0f}</text>')
for i in range(n):
    up = ch["c"][i] >= ch["o"][i]
    col = "#22c55e" if up else "#ef4444"
    parts.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{Y(ch["h"][i]):.1f}" y2="{Y(ch["l"][i]):.1f}" stroke="{col}" stroke-width="1"/>')
    y1, y2 = Y(max(ch["o"][i], ch["c"][i])), Y(min(ch["o"][i], ch["c"][i]))
    parts.append(f'<rect x="{X(i)-bw/2:.1f}" y="{y1:.1f}" width="{bw:.1f}" height="{max(1,y2-y1):.1f}" fill="{col}"/>')
for key, col, dash in (("sma20", "#38bdf8", ""), ("sma10", "#f59e0b", ' stroke-dasharray="4 3"')):
    pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(ch[key]) if v is not None)
    parts.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.6"{dash}/>')
for i, lab in ((0, ch["dates"][0]), (n//2, ch["dates"][n//2]), (n-1, ch["dates"][-1])):
    parts.append(f'<text x="{X(i):.1f}" y="{H-10}" fill="#64748b" font-size="11" text-anchor="middle">{lab}</text>')
svg = f'<svg viewBox="0 0 {W} {H}" width="100%" preserveAspectRatio="xMidYMid meet">{"".join(parts)}</svg>'

# ---------- bars audit table ----------
rows = "".join(
    f'<tr><td>{b["date"]}</td><td>{b["o"]:,.2f}</td><td>{b["h"]:,.2f}</td><td>{b["l"]:,.2f}</td>'
    f'<td class="strong">{b["c"]:,.2f}</td><td>{("%.2f" % b["sma20"]) if b["sma20"] else "—"}</td></tr>'
    for b in d["audit_bars"])

# ---------- backtest trades ----------
tr = B["trades"][-14:]
trows = "".join(
    f'<tr><td>{t["date"]}</td><td>{t["px"]:,.2f}</td><td>{t["exit_date"]}</td><td>{t["exit_px"]:,.2f}</td>'
    f'<td class="mut">{t["why"]}</td><td class="{"pos" if t["pnl"]>0 else "neg"}">${t["pnl"]:+,.2f}</td>'
    f'<td class="{"pos" if t["ret_pct"]>0 else "neg"}">{t["ret_pct"]:+.2f}%</td></tr>'
    for t in tr)

chg = M.get("chg24")
chg_txt = f'{chg:+.2f}% today' if chg is not None else "live spot"
chg_cls = "pos" if (chg or 0) >= 0 else "neg"
setup = "yes" if N["setup_today"] else "no"

TPL = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Portfolio 001 - $500 paper account</title>
<style>
:root{color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:#080b12;color:#e5e7eb;font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
.wrap{max-width:1060px;margin:0 auto;padding:28px 20px 60px}
.top{display:flex;justify-content:space-between;align-items:flex-start;gap:16px;flex-wrap:wrap;border-bottom:1px solid #1e293b;padding-bottom:18px;margin-bottom:22px}
h1{font-size:26px;margin:0 0 4px;letter-spacing:-.02em}
.sub{color:#94a3b8;font-size:13.5px}
.tag{display:inline-block;padding:3px 9px;border-radius:999px;font-size:11.5px;font-weight:600;letter-spacing:.03em;text-transform:uppercase}
.tag.flat{background:#1e293b;color:#cbd5e1}
.tag.live{background:#052e1b;color:#4ade80;border:1px solid #14532d}
h2{font-size:16px;margin:30px 0 12px;letter-spacing:.01em}
h2 .n{color:#38bdf8;font-weight:700;margin-right:8px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.card{background:#0d1320;border:1px solid #1e293b;border-radius:12px;padding:14px 16px}
.card .k{color:#8b98ab;font-size:11.5px;text-transform:uppercase;letter-spacing:.06em}
.card .v{font-size:22px;font-weight:650;margin-top:4px;font-variant-numeric:tabular-nums}
.card .h{color:#64748b;font-size:12px;margin-top:2px}
.pos{color:#4ade80}.neg{color:#f87171}.mut{color:#7c8899}
.strong{font-weight:650}
.note{background:#0b1424;border:1px solid #1e3a5f;border-left:3px solid #38bdf8;border-radius:8px;padding:12px 15px;margin:14px 0;font-size:13.5px;color:#c3d3e7}
.warn{background:#180f0f;border:1px solid #4c1d1d;border-left:3px solid #ef4444;border-radius:8px;padding:12px 15px;font-size:13.5px;color:#f0c4c4}
table{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}
th{text-align:right;color:#8b98ab;font-weight:600;font-size:11.5px;text-transform:uppercase;letter-spacing:.05em;padding:8px 8px;border-bottom:1px solid #1e293b}
th:first-child,td:first-child{text-align:left}
td{padding:7px 8px;text-align:right;border-bottom:1px solid #131c2b}
tr:hover td{background:#0f172a}
.empty{padding:26px;text-align:center;color:#7c8899;border:1px dashed #243247;border-radius:10px;font-size:13.5px}
.legend{display:flex;gap:18px;font-size:12px;color:#94a3b8;margin:8px 0 0;flex-wrap:wrap}
.sw{display:inline-block;width:14px;height:3px;border-radius:2px;vertical-align:middle;margin-right:6px}
.big{font-size:34px;font-weight:700;letter-spacing:-.02em}
.row2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media(max-width:760px){.row2{grid-template-columns:1fr}}
footer{margin-top:36px;padding-top:16px;border-top:1px solid #1e293b;color:#5f6b7d;font-size:12px;line-height:1.7}
a{color:#7dd3fc}
</style></head><body><div class="wrap">
<div class="top">
 <div>
  <h1>Portfolio 001 <span class="tag live">paper</span></h1>
  <div class="sub">BTC-USD · opened 2026-12-10 · $500 pretend money · candlestick reversal rule</div>
  <div class="sub">__COUNTS__</div>
 </div>
 <div style="text-align:right">
  <div class="tag __TAGCLS__">__TAG__</div>
  <div class="sub" style="margin-top:6px">built __GEN__</div>
 </div>
</div>

<div class="note"><b>What this page is.</b> A forward paper account that started today with $500. It has <b>__NTRADES__ trades</b> because it has not seen a closed bar with a valid setup yet — it cannot buy yesterday's move. Signals come only from <b>closed</b> daily bars (a UTC day that has ended), and every fill is at the <b>next bar's open</b>: the first price a human could have traded after seeing that close. Anything from before 2026-12-10 is shown below as a <b>backtest</b>, never as this account's record.</div>

__LIVEBOOK__

<h2><span class="n">1</span>Account</h2>
<div class="grid">
 <div class="card"><div class="k">Cash</div><div class="v">$__CASH__</div><div class="h">settled, uninvested</div></div>
 <div class="card"><div class="k">Equity</div><div class="v">$__EQ__</div><div class="h">cash + position at last close</div></div>
 <div class="card"><div class="k">Realized P&amp;L</div><div class="v">$__REAL__</div><div class="h">closed trades only</div></div>
 <div class="card"><div class="k">Unrealized P&amp;L</div><div class="v">$__UNREAL__</div><div class="h">open position only</div></div>
 <div class="card"><div class="k">Trades</div><div class="v">__NTRADES__</div><div class="h">__TRADEBREAKDOWN__</div></div>
 <div class="card"><div class="k">Position</div><div class="v">__POS__</div><div class="h">__QTY__ BTC</div></div>
</div>

<h2><span class="n">2</span>Market right now — real prices</h2>
<div class="row2">
 <div class="card">
  <div class="k">BTC-USD spot</div>
  <div class="big">$__PX__</div>
  <div class="h"><span class="__CHGCLS__">__CHG__</span> · 24h range $__LO24__ – $__HI24__</div>
  <div class="h" style="margin-top:6px">__SRC__ · __ASOF__</div>
 </div>
 <div class="card">
  <div class="k">Last closed daily bar</div>
  <div class="big">$__LASTC__</div>
  <div class="h">__LASTD__ · the last bar this rule is allowed to read</div>
  <div class="h" style="margin-top:6px">SMA10 $__SMA10__ · SMA20 $__SMA20__ · setup on that bar: <b>__SETUP__</b></div>
 </div>
</div>
<div class="note" style="border-left-color:#f59e0b;background:#151004;border-color:#4a3410"><b>Why the two prices differ.</b> The $__PX__ is the live spot tick; the $__LASTC__ is the close of a bar that finished at 00:00 UTC. Today's bar is still forming, so it is <b>excluded from signals</b> — using a half-finished candle is exactly how backtests invent edges.</div>

<h2><span class="n">3</span>Chart — 140 closed daily bars</h2>
<div class="card">__SVG__
 <div class="legend"><span><span class="sw" style="background:#38bdf8"></span>SMA20</span><span><span class="sw" style="background:#f59e0b"></span>SMA10</span><span><span class="sw" style="background:#22c55e"></span>up bar</span><span><span class="sw" style="background:#ef4444"></span>down bar</span><span class="mut">today's forming bar is not shown</span></div>
</div>

<h2><span class="n">4</span>Paper book — trades stamped 2026-12-10 onward</h2>
<div class="note"><b>This section is the only forward-tested record on the page.</b> Every row here carries a real entry timestamp from today or later, at a quote the market was actually showing. It starts empty, and stays empty until a rule fires.</div>
__LIVELOG__

<h2><span class="n">5</span>Backtest — historical bars, never executed</h2>
<div class="warn"><b>&#9888;&#65039; These are not trades.</b> Everything below is a simulation replayed over past daily bars (__BTSTART__ → __BTEND__), 5 bps cost per side, fills at the next bar's open. The dates are historical bars, not days anything was bought or sold. They are here as a reference point, not as a track record. Single asset, single 5-year window, chosen after the fact — none of it is out-of-sample.</div>
<div class="grid" style="margin:14px 0">
 <div class="card"><div class="k">Backtest return</div><div class="v __BTCLS__">__BTRET__</div><div class="h">$500 → $__BTEQ__</div></div>
 <div class="card"><div class="k">Buy &amp; hold</div><div class="v">__BHB__</div><div class="h">same window, no rules</div></div>
 <div class="card"><div class="k">Trades</div><div class="v">__BTN__</div><div class="h">__BTHIT__% winners</div></div>
 <div class="card"><div class="k">Max drawdown</div><div class="v neg">__BTDD__</div><div class="h">peak-to-trough</div></div>
</div>
<table><thead><tr><th>Simulated entry</th><th>Entry px</th><th>Simulated exit</th><th>Exit px</th><th>Why out</th><th>P&amp;L</th><th>Return</th></tr></thead><tbody>__TROWS__</tbody></table>
<div class="sub" style="margin-top:8px">Last 14 of __BTN__ simulated round-trips shown — none of them were executed.</div>

<h2><span class="n">6</span>Audit trail — the raw bars this page read</h2>
<div class="card" style="padding:6px 10px">
<table><thead><tr><th>Date (UTC)</th><th>Open</th><th>High</th><th>Low</th><th>Close</th><th>SMA20</th></tr></thead><tbody>__ROWS__</tbody></table>
</div>
<div class="sub" style="margin-top:8px">Yahoo BTC-USD daily bars. Cross-check any row against Binance's own daily klines for the same date.</div>

<footer>
Generated __GEN__ · bars: Yahoo Finance daily (BTC-USD) · live spot: Binance public API (keyless) · rebuilt every 2 hours.<br>
Rule: enter long when a closed bar is a bullish engulfing candle closing above SMA20; exit on a bearish engulfing candle, a close below SMA10, or a −4% stop from entry. Long only, all-in, 5 bps per side, no leverage, no shorting.<br>
This is a simulation. It is not investment advice and no real money is involved.
</footer>
</div></body></html>"""

def money(x, sign=False):
    return f"{x:+,.2f}" if sign else f"{x:,.2f}"

live_log = ('<div class="empty">No live trades yet — and that is the correct state.<br>'
            'The account opened today, flat, in cash. The 2026-12-10 bar closes at 00:00 UTC on 2026-12-11;<br>'
            'if that closed bar is a bullish engulfing above SMA20, the first entry fills at the next open. '
            'Until then, equity is exactly $500.00.</div>')

from live_section import build_livebook
livebook = build_livebook(d)
html = (TPL.replace("__GEN__", d["generated_utc"])
          .replace("__NTRADES__", str(len(L["trades"])))
          .replace("__COUNTS__", COUNTS)
          .replace("__CASH__", money(L["cash"]))
          .replace("__EQ__", money(L["equity"]))
          .replace("__REAL__", money(L["realized"], True))
          .replace("__UNREAL__", money(L["unrealized"], True))
          .replace("__POS__", "long" if L["in_position"] else "flat")
          .replace("__QTY__", f'{L["qty"]:.6f}')
          .replace("__PX__", f'{M["price"]:,.2f}')
          .replace("__CHG__", chg_txt).replace("__CHGCLS__", chg_cls)
          .replace("__LO24__", f'{M.get("low24", M["price"]):,.2f}')
          .replace("__HI24__", f'{M.get("high24", M["price"]):,.2f}')
          .replace("__SRC__", M["source"]).replace("__ASOF__", M["as_of"])
          .replace("__LASTC__", f'{N["close"]:,.2f}').replace("__LASTD__", N["bar"])
          .replace("__SMA10__", f'{N["sma10"]:,.2f}' if N["sma10"] else "—")
          .replace("__SMA20__", f'{N["sma20"]:,.2f}' if N["sma20"] else "—")
          .replace("__SETUP__", setup)
          .replace("__SVG__", svg).replace("__LIVELOG__", live_log)
          .replace("__LIVEBOOK__", livebook)
          .replace("__BTSTART__", B["start"]).replace("__BTEND__", B["end"])
          .replace("__BTRET__", f'{B["return_pct"]:+.2f}%')
          .replace("__BTCLS__", "pos" if B["return_pct"] > 0 else "neg")
          .replace("__BTEQ__", money(B["equity_end"]))
          .replace("__BHB__", f'{B["buy_hold_pct"]:+.2f}%')
          .replace("__BTN__", str(B["n"])).replace("__BTHIT__", f'{B["hit"]:.1f}')
          .replace("__BTDD__", f'{B["max_dd_pct"]:.2f}%')
          .replace("__TROWS__", trows).replace("__ROWS__", rows)
          .replace("__TAGCLS__", "pos" if L["in_position"] else "flat")
          .replace("__TAG__", ("in position" if L["in_position"] else "flat") + " · " + str(len(L["trades"])) + " closed trade" + ("" if len(L["trades"]) == 1 else "s"))
          .replace("__TRADEBREAKDOWN__", str(len(L["trades"])) + " closed · " + ("1 open" if L["in_position"] else "0 open")))
open("simple.html", "w", encoding="utf-8").write(html)
print("wrote simple.html", len(html), "bytes")
