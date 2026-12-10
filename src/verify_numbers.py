"""Audit every number the pages publish. Nothing ships if a check fails.

Each check recomputes a published figure from its raw source file
(live.json / simple.json / arena.json / data/*.csv) and compares.
Exit code 1 = do not publish.
"""
import json, csv, math, os, re, sys, datetime

FAILS, CHECKS = [], []

def ok(name, cond, detail=""):
    CHECKS.append((name, bool(cond), detail))
    if not cond:
        FAILS.append(name + " :: " + detail)

def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))

def load_csv(path):
    rows = {}
    with open(path) as f:
        rd = csv.DictReader(f)
        dk = "date" if "date" in (rd.fieldnames or []) else rd.fieldnames[0]
        for r in rd:
            try:
                rows[str(r[dk])[:10]] = (float(r["open"]), float(r["high"]),
                                         float(r["low"]), float(r["close"]),
                                         float(r.get("adjclose") or r["close"]) or float(r["close"]))
            except Exception:
                pass
    return rows

# ---------- 1. paper book live.json ----------
if os.path.exists("live.json"):
    L = json.load(open("live.json"))
    P, C = L.get("positions", []), L.get("closed", [])
    c = L.get("counts", {})
    today = "2026-12-10"

    ok("paper: opened_total = open + closed",
       c.get("opened_total", -1) == len(P) + len(C),
       f"{c.get('opened_total')} vs {len(P)}+{len(C)}")
    ok("paper: open count matches rows", c.get("open", -1) == len(P), f"{c.get('open')} vs {len(P)}")
    ok("paper: closed count matches rows", c.get("closed", -1) == len(C), f"{c.get('closed')} vs {len(C)}")

    realized = round(sum(x.get("realized", 0) for x in C), 2)
    ok("paper: realized = sum(closed.realized)", close(c.get("realized", 0), realized, 1e-9),
       f"{c.get('realized')} vs {realized}")

    for p in P:
        ok(f"paper {p['id']}: qty x entry_px = notional",
           close(p["qty"] * p["entry_px"], p["notional"], 1e-6),
           f"{p['qty']*p['entry_px']:.4f} vs {p['notional']}")
        exp_upnl = (p["px_now"] - p["entry_px"]) * p["qty"] - p["notional"] * 0.0005
        ok(f"paper {p['id']}: upnl formula",
           abs(p["upnl"] - exp_upnl) <= 0.02,
           f"{p['upnl']} vs {exp_upnl:.4f}")
        ok(f"paper {p['id']}: entry dated today or later",
           p["entry_utc"][:10] >= today, p["entry_utc"])
        ok(f"paper {p['id']}: entry_px > 0", p["entry_px"] > 0, str(p["entry_px"]))

# ---------- 2. portfolio 001 simple.json ----------
if os.path.exists("simple.json"):
    S = json.load(open("simple.json"))
    lv, bt = S["live"], S["backtest"]

    ok("001: starts with $500 cash", lv["cash"] == 500.0, str(lv["cash"]))
    ok("001: no live trades yet", len(lv["trades"]) == 0, str(len(lv["trades"])))
    ok("001: realized = 0", lv["realized"] == 0.0, str(lv["realized"]))
    ok("001: equity = cash + unrealized",
       close(lv["equity"], lv["cash"] + lv["unrealized"], 1e-9),
       f"{lv['equity']} vs {lv['cash']}+{lv['unrealized']}")

    # recompute compounded return from the published trade list
    eq = 500.0
    for t in bt["trades"]:
        eq *= (1 + t["ret_pct"] / 100.0)
    ok("001 backtest: compounded trades reproduce published return",
       abs((eq / 500.0 - 1) * 100 - bt["return_pct"]) <= 0.6,
       f"{(eq/500.0-1)*100:.2f}% vs published {bt['return_pct']}%")

    wins = sum(1 for t in bt["trades"] if t["ret_pct"] > 0)
    ok("001 backtest: wins count", wins == bt["wins"], f"{wins} vs {bt['wins']}")
    ok("001 backtest: hit rate = wins/n",
       abs(bt["wins"] / bt["n"] * 100 - bt["hit"]) <= 0.15,
       f"{bt['wins']/bt['n']*100:.2f}% vs {bt['hit']}%")
    ok("001 backtest: n matches trade rows", bt["n"] == len(bt["trades"]),
       f"{bt['n']} vs {len(bt['trades'])}")

    # every published backtest price must exist in the raw bar file
    d = load_csv("data/BTC-USD.csv")
    bad = 0
    for t in bt["trades"]:
        row = d.get(t["date"])
        if not row:
            bad += 1; continue
        if abs(row[0] - t["px"]) / max(row[0], 1) > 0.002:
            bad += 1
    ok("001 backtest: every entry px exists in BTC-USD.csv", bad == 0, f"{bad} mismatched rows")

    # buy & hold recomputed from the same file
    if d:
        keys = sorted(k for k in d if bt["start"] <= k <= bt["end"])
        if keys:
            bh = (d[keys[-1]][4] / d[keys[0]][4] - 1) * 100
            ok("001 backtest: buy&hold recomputed", abs(bh - bt["buy_hold_pct"]) <= 1.5,
               f"{bh:.2f}% vs published {bt['buy_hold_pct']}%")

# ---------- 3. arena ----------
if os.path.exists("arena.json"):
    A = json.load(open("arena.json"))
    P = A["portfolios"]
    ok("arena: portfolio count", len(P) == 2450, f"{len(P)}")
    sh = sorted(r["sharpe"] for r in P if r.get("sharpe") is not None)
    med = sh[len(sh) // 2]
    ok("arena: median sharpe in plausible range", -1 < med < 3, f"{med:.3f}")
    ok("arena: all cagr finite", all(math.isfinite(r["cagr"]) for r in P), "non-finite cagr found")
    ok("arena: ids unique", len({r["id"] for r in P}) == len(P), "duplicate ids")
    ok("arena: no portfolio claims >10x in 5y",
       max(r["total"] for r in P) < 1_000_000, f"max total {max(r['total'] for r in P):.0f}")
    clear = sum(1 for r in P if r["sharpe"] >= 1.77)
    ok("arena: nothing clears the noise bar", clear == 0, f"{clear} rows >= 1.77")

# ---------- 4. the HTML must embed what the JSON says ----------
if os.path.exists("index.html") and os.path.exists("arena.json"):
    h = open("index.html", encoding="utf-8").read()
    m = re.search(r"const DATA\s*=\s*(\{.*?\});\s*\n", h, re.S)
    ok("index.html: embedded DATA block present", bool(m), "no DATA block")
    if m:
        D = json.loads(m.group(1))
        ok("index.html: embedded portfolio count = arena.json",
           len(D.get("portfolios", [])) == len(A["portfolios"]),
           f"{len(D.get('portfolios', []))} vs {len(A['portfolios'])}")
        if os.path.exists("live.json"):
            L2 = json.load(open("live.json"))["counts"]
            pc = D.get("papercounts") or {}
            ok("index.html: papercounts embedded = live.json",
               pc.get("opened_total") == L2.get("opened_total")
               and pc.get("open") == L2.get("open")
               and pc.get("closed") == L2.get("closed"),
               f"{pc} vs {L2}")
            ok("index.html: embedded paper rows = open positions",
               len(D.get("paper") or []) == L2.get("open", -1),
               f"{len(D.get('paper') or [])} vs {L2.get('open')}")
            ok("index.html: no false '0 trades opened' when book is not empty",
               not (L2.get("opened_total", 0) > 0 and "0 trades opened" in h), "shows zero")
    _t80 = sorted(A["portfolios"], key=lambda r: r["score"], reverse=True)[:80]
    _held = sum(1 for r in _t80 if r.get("positions"))
    ok("index.html: fleet-in-position number = top-80 holders in arena.json",
       f'Fleet in position now</div><div class="v">{_held}</div>' in h,
       f"expected {_held}")
    ok("index.html: says 'not executed trades'", "not executed trades" in h, "label missing")
    ok("index.html: no 'Trade log' tab label", ">Trade log<" not in h, "old label still present")

if os.path.exists("simple.html"):
    h = open("simple.html", encoding="utf-8").read()
    ok("simple.html: no literal placeholders", "__TAG__" not in h and "__TRADEBREAKDOWN__" not in h, "unfilled placeholder")
    ok("simple.html: backtest labelled as not trades", "These are not trades" in h, "warning missing")
    if os.path.exists("live.json"):
        L3 = json.load(open("live.json"))["counts"]
        ok("simple.html: banner states opened / open / closed counts",
           f"{L3['opened_total']} trades opened" in h and f"{L3['closed']} closed" in h,
           "counts text missing")
        if L3.get("closed", 0) == 0:
            ok("simple.html: zero-closed warning present",
               "No completed trades yet" in h, "warning missing")

print(f"{'PASS' if not FAILS else 'FAIL'}  {len(CHECKS)-len(FAILS)}/{len(CHECKS)} checks")
for n, good, detail in CHECKS:
    if not good:
        print(f"  FAIL  {n}  ({detail})")
if FAILS:
    sys.exit(1)
