"""Audit every number the pages publish. Nothing ships if a check fails.

Each check recomputes a published figure from its raw source file
(live.json / simple.json / arena.json / data/*.csv) and compares.
Exit code 1 = do not publish.
"""
import json, csv, math, os, re, sys, datetime, collections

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

# ---------- 1b. entry scan (live.json scan block) ----------
if os.path.exists("live.json"):
    L = json.load(open("live.json"))
    P, SY = L.get("positions", []), L.get("scan") or {}
    R = SY.get("rows") or []
    ALLOWED = {"NEW_ENTRY", "HOLD", "NO_SIGNAL", "EXIT", "ERROR"}
    ok("scan: block present with one row per symbol", bool(R) and len(R) == SY.get("symbols"),
       f"{len(R)} rows vs symbols {SY.get('symbols')}")
    if R:
        bad = sorted({r.get("decision") for r in R} - ALLOWED)
        ok("scan: every decision is a known state", not bad, f"unknown {bad}")
        dec = collections.Counter(r.get("decision") for r in R)
        ok("scan: decisions partition the rows", sum(dec.values()) == len(R), str(dict(dec)))
        ok("scan: held = open positions", SY.get("held") == len(P),
           f"{SY.get('held')} vs {len(P)}")
        ok("scan: new entries <= long signals", SY.get("new_entries", 99) <= SY.get("signals_long", -1),
           f"{SY.get('new_entries')} vs {SY.get('signals_long')}")
        ok("scan: no_signal count = rows", SY.get("no_signal") == dec.get("NO_SIGNAL", 0),
           f"{SY.get('no_signal')} vs {dec.get('NO_SIGNAL', 0)}")
        ok("scan: error count = rows", SY.get("errors") == dec.get("ERROR", 0),
           f"{SY.get('errors')} vs {dec.get('ERROR', 0)}")
        ids_open = {p["id"] for p in P}
        active = {r["id"] for r in R if r.get("decision") in ("HOLD", "NEW_ENTRY")}
        ok("scan: active rows are exactly the open positions", active == ids_open,
           f"rows {sorted(active)} vs positions {sorted(ids_open)}")
        ok("scan: exits reported as EXIT rows", dec.get("EXIT", 0) == SY.get("exits", 0),
           f"{SY.get('exits')} vs {dec.get('EXIT', 0)}")
        ok("scan: every row has a reason", all(str(r.get("why", "")).strip() for r in R),
           "blank why")
        ok("scan: rows name the last closed bar they read", all(r.get("last_bar") for r in R),
           "missing last_bar")
        ok("scan: as-of stamp = live.json generated_utc", SY.get("as_of_utc") == L.get("generated_utc"),
           f"{SY.get('as_of_utc')} vs {L.get('generated_utc')}")
    H = L.get("scan_history") or []
    ok("scan: run history persisted, last entry is this run",
       bool(H) and H[-1].get("as_of_utc") == L.get("generated_utc"), f"{len(H)} entries")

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

    # Rebuild the equity curve from the published trade list.  Each closed trade deploys the
    # whole book at the next open for 5 bps and repays 5 bps on the exit, so the equity
    # multiplier is (1-C)^2 * exit/entry, NOT 1+ret_pct.  If the window ends while a position
    # is still open, that position is marked to the last close, so it must be added too.
    C = 0.0005
    eq = 500.0
    for t in bt["trades"]:
        eq *= (C * C) + ((1 - C) ** 2) * (t["exit_px"] / t["px"])
    op = bt.get("open_position")
    if op:
        eq *= (C * C) + (1 - C) * (op["mark_px"] / op["px"])
    ok("001 backtest: rebuilt equity reproduces published return",
       abs((eq / 500.0 - 1) * 100 - bt["return_pct"]) <= 0.6,
       f"{(eq/500.0-1)*100:.2f}% vs published {bt['return_pct']}%")

    # the closed-trades-only compounding must still agree when the book ends flat
    if not op:
        eq2 = 500.0
        for t in bt["trades"]:
            eq2 *= (1 + t["ret_pct"] / 100.0)
        ok("001 backtest: compounded trades reproduce published return (flat book)",
           abs((eq2 / 500.0 - 1) * 100 - bt["return_pct"]) <= 0.6,
           f"{(eq2/500.0-1)*100:.2f}% vs published {bt['return_pct']}%")
    else:
        ok("001 backtest: open position published with entry, qty and mark",
           bool(op.get("date")) and bool(op.get("px")) and bool(op.get("mark_px")) and "qty" in op,
           json.dumps(op)[:120])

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
    # HARD RULE: signals from closed bars only. A daily bar dated D is closed once its UTC
    # day has ended (00:00Z on D+1); today's row is a forming candle and must never be scored.
    # Added 2026-12-14 after the 13:13Z build ended CRYPTO/FOREX/COMMODITY on 2026-12-14.
    today_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    ends = {c: v.get("end") for c, v in A.get("classes", {}).items()}
    ok("arena: every class ends on a CLOSED bar (end < today UTC)",
       bool(ends) and all(str(e)[:10] < today_utc for e in ends.values()),
       f"{ends} vs today {today_utc}")

# ---------- 4. the HTML must embed what the JSON says ----------
# index.html used to be rendered by build_page.py from template.html / series.json /
# results.json / crawl2.json / cohorts.json - all retired with the old desktop. It is
# now rendered by build_index.py from arena.json + live.json + ledger.json, which do
# exist here, so the page can be rebuilt on every refresh and its embedded numbers
# must equal the artifacts. The equality assertions are skipped only when the builder
# itself is missing (and the skip says so, loudly).
# In the repo the builders live under src/; in the VM working copy they sit at the
# repo root. Accept either so a clean checkout runs the same checks as the VM.
_BUILD_INDEX = next((p for p in ("build_index.py", "src/build_index.py") if os.path.exists(p)), None)
INDEX_STALE = not (_BUILD_INDEX and os.path.exists("arena.json"))
if os.path.exists("index.html") and os.path.exists("arena.json"):
    h = open("index.html", encoding="utf-8").read()
    m = re.search(r"const DATA\s*=\s*(\{.*?\});\s*\n", h, re.S)
    ok("index.html: embedded DATA block present", bool(m), "no DATA block")
    if m and INDEX_STALE:
        _idx = len(json.loads(m.group(1)).get("portfolios", []))
        print(f"SKIP index.html number checks: no builder on this VM "
              f"(build_index.py or arena.json absent); page holds "
              f"{_idx} portfolios, arena.json holds "
              f"{len(A['portfolios'])}. Page is not publishable from here.")
    elif m:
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
            _SC = (json.load(open("live.json")).get("scan") or {})
            ps = D.get("paperscan") or {}
            ok("index.html: embedded scan summary = live.json",
               ps.get("as_of_utc") == _SC.get("as_of_utc")
               and ps.get("symbols") == _SC.get("symbols")
               and ps.get("signals_long") == _SC.get("signals_long")
               and len(D.get("paperscan_rows") or []) == len(_SC.get("rows") or []),
               f"{ps} vs scan {_SC.get('as_of_utc')}/{_SC.get('symbols')}")
            ok("index.html: scan table printed for every symbol",
               len(D.get("paperscan_rows") or []) == len(_SC.get("rows") or []) > 0,
               f"{len(D.get('paperscan_rows') or [])} rows")
            ok("index.html: embedded paper rows = open positions",
               len(D.get("paper") or []) == L2.get("open", -1),
               f"{len(D.get('paper') or [])} vs {L2.get('open')}")
            ok("index.html: no false '0 trades opened' when book is not empty",
               not (L2.get("opened_total", 0) > 0 and re.search(r"(?<!\d)0 trades opened ·", h)), "shows zero")
    if not INDEX_STALE:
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

# ---------- 5. research/QUEUE.md paper-book line must agree with live.json ----------
# The queue header carries a human-readable mirror of the paper book counts. It went
# stale when the first exit fired (said "0 (opened 8, open 8)" while live.json had
# 2 closed / 10 opened / 8 open / $53.51 realised). sync_queue_book.py rewrites it from
# live.json on every refresh; this check fails the audit if the two ever disagree.
if os.path.exists("research/QUEUE.md") and os.path.exists("live.json"):
    _L = json.load(open("live.json"))
    _c = _L.get("counts", {})
    _q = open("research/QUEUE.md", encoding="utf-8").read()
    _m = re.search(r"^- closed trades at last review:(.*)$", _q, re.M)
    _want = (f"**{_c.get('closed')}** (opened {_c.get('opened_total')}, open {_c.get('open')}, "
             f"closed {_c.get('closed')}, realized ${float(_c.get('realized', 0)):.2f})")
    ok("research/QUEUE.md: closed-trades line = live.json counts",
       bool(_m) and _m.group(1).strip() == _want,
       f"{( _m.group(1).strip() if _m else 'line missing')} vs {_want}")

# ---------- 6. samples/gates_summary.json must agree with research/gates.json ----------
# refresh.sh ran validate.py and cv_validate.py but never rebuilt samples/, so the
# published gate summary sat at 2026-12-12 while research/gates.json moved on
# (samples showed 0 of 8 families passing while gates.json had Trend passing all four).
if os.path.exists("research/gates.json") and os.path.exists("samples/gates_summary.json"):
    _G = json.load(open("research/gates.json"))
    _S = json.load(open("samples/gates_summary.json"))
    _cv = _G["cv"]
    _npass = sum(1 for f in _cv["families"] if f["gate1_5of6"] and f["gate2_pbo"]
                  and f["gate3_dsr"] and f["gate4_cost20"])
    ok("samples/gates_summary.json: families_passing_all_four = research/gates.json",
       _S.get("families_passing_all_four") == _npass,
       f"{_S.get('families_passing_all_four')} vs {_npass}")
    ok("samples/gates_summary.json: pbo_by_class = research/gates.json",
       _S.get("pbo_by_class") == _cv.get("pbo_by_class"),
       f"{_S.get('pbo_by_class')} vs {_cv.get('pbo_by_class')}")
    _sf = {f["family"]: f for f in _S.get("families", [])}
    _bad = [f["family"] for f in _cv["families"]
            if f["family"] not in _sf
            or (_sf[f["family"]].get("gate1_5of6"), _sf[f["family"]].get("gate2_pbo"),
                _sf[f["family"]].get("gate3_dsr"), _sf[f["family"]].get("gate4_cost20"))
            != (f["gate1_5of6"], f["gate2_pbo"], f["gate3_dsr"], f["gate4_cost20"])]
    ok("samples/gates_summary.json: per-family gate flags = research/gates.json",
       not _bad, f"mismatch {_bad}")

# ---------- 7. validation.html must agree with arena.json + research/gates.json ----------
# The page was a hand build from the retired 4,330-config roster (667 effective trials,
# 14.7% deflated Sharpe, EQ-Tren-0005) and had no generator. src/build_validation.py now
# rebuilds it from arena.json + research/gates.json; this check fails if it drifts.
if os.path.exists("validation.html") and os.path.exists("arena.json") and os.path.exists("research/gates.json"):
    _V = open("validation.html", encoding="utf-8").read()
    _A = json.load(open("arena.json"))
    _G = json.load(open("research/gates.json"))
    _pan, _cv = _G["panel"], _G["cv"]
    _gen = _A["generated_utc"].replace("+00:00", "Z")
    ok("validation.html: arena generated timestamp = arena.json",
       ("arena generated %s" % _gen) in _V, _gen)
    _npass = sum(1 for f in _cv["families"] if f["gate1_5of6"] and f["gate2_pbo"]
                  and f["gate3_dsr"] and f["gate4_cost20"])
    ok("validation.html: families clearing all four = research/gates.json",
       ("%d of %d families clear all four" % (_npass, len(_cv["families"]))) in _V,
       "%d of %d" % (_npass, len(_cv["families"])))
    _missing = [f["family"] for f in _cv["families"]
                 if not re.search(r"<td class=\"l\">%s</td><td>%d</td><td>%.1f%%</td>"
                                   % (re.escape(f["family"]), f["n"], 100 * f["pbo_mean"]), _V)]
    ok("validation.html: per-family PBO mean = research/gates.json", not _missing,
       "missing %s" % _missing)
    _missing = [f["family"] for f in _cv["families"]
                 if ("<td>%.3f</td>" % f["dsr_prob_Neff"]) not in _V]
    ok("validation.html: per-family DSR p(N_eff) = research/gates.json", not _missing,
       "missing %s" % _missing)
    _missing = [c for c, v in sorted(_cv["pbo_by_class"].items())
                 if not re.search(r"<td class=\"l\">%s</td><td>%.1f%%</td>" % (re.escape(c), 100 * v), _V)]
    ok("validation.html: PBO by class = research/gates.json", not _missing,
       "missing %s" % _missing)
    ok("validation.html: N_eff and config count = research/gates.json",
       ("%s</div><div class=\"d\">of %s configs" % (format(_cv["n_eff_total"], ",.0f"),
                                                      format(_pan["n_configs"], ","))) in _V,
       "%.2f / %d" % (_cv["n_eff_total"], _pan["n_configs"]))
    _best = max(_A["portfolios"], key=lambda r: r["sharpe"])
    ok("validation.html: best-by-Sharpe config and Sharpe = arena.json",
       ("<code>%s</code> (Sharpe %.3f" % (_best["id"], _best["sharpe"])) in _V,
       "%s %.3f" % (_best["id"], _best["sharpe"]))
    _retired = [x for x in ("4,330 portfolios", "667 effective trials", "EQ-Tren-0005") if x in _V]
    ok("validation.html: no retired 4,330-config roster figures", not _retired,
       "found %s" % _retired)

# ---------- 8. detail data, portfolio pages and repeat.html must match arena.json ----------
# data/index.json + data/dNNN.json were written 2026-12-11 for the retired 4,330-config /
# 3,880-id roster (2,197 current ids missing, 3,627 stale ids, ids mapped to different
# parameters) and repeat.html embedded the same retired roster. src/build_detail_data.py
# and src/build_repeat.py now rebuild them from arena.json + series_all.npz + data/*.csv.
if os.path.exists("arena.json") and os.path.exists("data/index.json"):
    _A2 = json.load(open("arena.json"))
    _I = json.load(open("data/index.json"))
    _ids = {p["id"] for p in _A2["portfolios"]}
    _gen2 = _A2["generated_utc"].replace("+00:00", "Z")
    ok("data/index.json: generated_utc = arena.json",
       _I.get("generated_utc") == _gen2, f"{_I.get('generated_utc')} vs {_gen2}")
    ok("data/index.json: ids exactly the arena.json roster",
       set(_I.get("meta", {})) == _ids and set(_I.get("chunk_of", {})) == _ids
       and _I.get("n") == len(_ids),
       f"meta {len(_I.get('meta', {}))} chunk_of {len(_I.get('chunk_of', {}))} n {_I.get('n')} vs arena {len(_ids)}")
    _class_len = {c: v["bars"] for c, v in _A2["classes"].items()}
    ok("data/index.json: calendar length per class = arena.json bars",
       all(len(_I.get("cal", {}).get(c, [])) == n for c, n in _class_len.items()),
       str({c: len(_I.get("cal", {}).get(c, [])) for c in _class_len}))
    _pmap = {p["id"]: p for p in _A2["portfolios"]}
    _mism = [pid for pid, m in _I.get("meta", {}).items()
              if pid not in _pmap
              or m.get("c") != _pmap[pid]["class"] or m.get("f") != _pmap[pid]["family"]
              or abs(m.get("tot", 0) - round(_pmap[pid]["total"], 4)) > 1e-6
              or abs(m.get("sh", 0) - round(_pmap[pid]["sharpe"], 3)) > 1e-6
              or abs(m.get("cagr", 0) - round(_pmap[pid]["cagr"], 4)) > 1e-6
              or abs(m.get("dd", 0) - round(_pmap[pid]["max_dd"], 4)) > 1e-6]
    ok("data/index.json: meta class/family/total/cagr/sharpe/dd = arena.json", not _mism,
       f"mismatch {_mism[:5]}")
    _chunks = sorted(set(_I.get("chunk_of", {}).values()))
    _missing_files = [c for c in _chunks if not os.path.exists(os.path.join("data", c + ".json"))]
    ok("data/index.json: every chunk file exists", not _missing_files, str(_missing_files[:5]))
    _on_disk = sorted(f[:-5] for f in os.listdir("data")
                       if f.startswith("d") and f.endswith(".json"))
    ok("data/index.json: no stale chunk files on disk", _on_disk == _chunks,
       f"disk {len(_on_disk)} vs index {len(_chunks)}")
    _bad = []
    _seen = set()
    _trades = 0
    for c in _chunks:
        fp = os.path.join("data", c + ".json")
        if not os.path.exists(fp):
            continue
        _doc = json.load(open(fp)).get("p", {})
        for pid, v in _doc.items():
            _seen.add(pid)
            _trades += len(v.get("t", []))
            if _I["chunk_of"].get(pid) != c:
                _bad.append((pid, c))
            if not v.get("s") or any(len(t) != 7 for t in v.get("t", [])):
                _bad.append((pid, "shape"))
    ok("data/dNNN.json: every chunk id maps back and has 7-field trades",
       not _bad and _seen == _ids, f"bad {_bad[:5]} seen {len(_seen)} of {len(_ids)}")
if os.path.exists("repeat.html") and os.path.exists("arena.json") and os.path.exists("data/index.json"):
    _R = open("repeat.html", encoding="utf-8").read()
    _m = re.search(r"const D = (\{.*?\});\n", _R, re.S)
    ok("repeat.html: embedded const D present", bool(_m), "missing")
    if _m:
        _RD = json.loads(_m.group(1))
        _ids2 = {p["id"] for p in _A2["portfolios"]}
        _gen3 = _A2["generated_utc"].replace("+00:00", "Z")
        ok("repeat.html: generated_utc = arena.json",
           _RD.get("generated_utc") == _gen3, f"{_RD.get('generated_utc')} vs {_gen3}")
        ok("repeat.html: n_total = arena.json portfolio count",
           _RD.get("n_total") == len(_ids2), f"{_RD.get('n_total')} vs {len(_ids2)}")
        _stale = [r["id"] for r in _RD.get("rows", []) if r["id"] not in _ids2]
        ok("repeat.html: every repeat row id is in arena.json", not _stale, str(_stale[:5]))
        _mism2 = [r["id"] for r in _RD.get("rows", [])
                   if r["id"] in _pmap and abs(r.get("total", 0) - round(_pmap[r["id"]]["total"], 4)) > 1e-6]
        ok("repeat.html: row total = arena.json total", not _mism2, str(_mism2[:5]))
        ok("repeat.html: no retired 4,330-config roster figures",
           "4,330" not in _R and "4330" not in _R, "found 4,330")

# ---------- 9. samples/live.json, samples/ledger_sample.json and the book line in BLOCKERS/prompts ----------
# Both samples were written 2026-12-11 (8 open / 0 closed / $0 realized) and went stale when
# the first exits fired; src/samples_live.py refreshes them on every refresh.
if os.path.exists("live.json") and os.path.exists("samples/live.json"):
    _L9 = json.load(open("live.json"))
    _S9 = json.load(open("samples/live.json"))
    ok("samples/live.json: generated_utc = live.json",
       _S9.get("generated_utc") == _L9.get("generated_utc"),
       f"{_S9.get('generated_utc')} vs {_L9.get('generated_utc')}")
    ok("samples/live.json: counts = live.json",
       _S9.get("counts") == _L9.get("counts"),
       f"{_S9.get('counts')} vs {_L9.get('counts')}")
    ok("samples/live.json: open position ids = live.json",
       [x.get("id") for x in _S9.get("positions", [])] == [x.get("id") for x in _L9.get("positions", [])],
       f"{[x.get('id') for x in _S9.get('positions', [])]} vs {[x.get('id') for x in _L9.get('positions', [])]}")
    ok("samples/live.json: closed ids = live.json",
       [x.get("id") for x in _S9.get("closed", [])] == [x.get("id") for x in _L9.get("closed", [])],
       f"{[x.get('id') for x in _S9.get('closed', [])]} vs {[x.get('id') for x in _L9.get('closed', [])]}")
    _book = "(current book: %s open, %s closed, %s watching)" % (
        _L9["counts"].get("open"), _L9["counts"].get("closed"), _L9["counts"].get("watching"))
    for _fn in ("BLOCKERS.md", "prompts.html"):
        if os.path.exists(_fn):
            _txt = open(_fn, encoding="utf-8").read()
            ok(f"{_fn}: current book line = live.json counts", _book in _txt,
               f"expected {_book!r}")
if os.path.exists("ledger.json") and os.path.exists("samples/ledger_sample.json"):
    _G9 = json.load(open("ledger.json"))
    _LS = json.load(open("samples/ledger_sample.json"))
    ok("samples/ledger_sample.json: first 3 portfolios of ledger.json",
       _LS == _G9[:3], f"{[x.get('id') for x in _LS]} vs {[x.get('id') for x in _G9[:3]]}")

# ---------- 10. closed paper trades must be listed on both pages ----------
# live.json closed trades were only counted, never listed, until 2026-12-23: index.html
# said "closed trades are listed at the realised price" with no table, and simple.html
# said "No completed trades yet" for closed=0 only and showed nothing for closed>0.
if os.path.exists("live.json"):
    _LC = json.load(open("live.json")).get("closed", [])
    if os.path.exists("index.html"):
        _HI = open("index.html", encoding="utf-8").read()
        _miss_i = []
        for c in _LC:
            try:
                exit_s = f"{float(c.get('exit_px') or 0):.4f}"
                ret_s = f"{float(c.get('ret_pct') or 0):+.2f}%"
                real_s = f"{float(c.get('realized') or 0):+.2f}"
                row_s = (f"<code>{c.get('id')}</code></td><td>{c.get('symbol')}</td>"
                         f"<td>{c.get('rule')}</td>")
            except Exception:
                _miss_i.append(str(c.get("id"))); continue
            if not (row_s in _HI and f">{exit_s}<" in _HI and f">{ret_s}<" in _HI and f">{real_s}<" in _HI):
                _miss_i.append(str(c.get("id")))
        ok("index.html: every closed paper trade is listed (id, symbol, rule, exit px, %, realised)",
           not _miss_i, f"missing {_miss_i}")
        _m10 = re.search(r"const DATA\s*=\s*(\{.*?\});\s*\n", _HI, re.S)
        if _m10:
            _pc = json.loads(_m10.group(1)).get("paperclosed", [])
            ok("index.html: embedded paperclosed = live.json closed rows",
               len(_pc) == len(_LC) and [x.get("id") for x in _pc] == [x.get("id") for x in _LC],
               f"{[x.get('id') for x in _pc]} vs {[x.get('id') for x in _LC]}")
    if os.path.exists("simple.html") and _LC:
        _HS = open("simple.html", encoding="utf-8").read()
        _miss_s = []
        for c in _LC:
            try:
                exit_s = f"{float(c.get('exit_px') or 0):,.4f}"
                ret_s = f"{float(c.get('ret_pct') or 0):+.3f}%"
                real_s = f"${float(c.get('realized') or 0):+,.2f}"
            except Exception:
                _miss_s.append(str(c.get("id"))); continue
            if not (f">{exit_s}<" in _HS and f">{ret_s}<" in _HS and f">{real_s}<" in _HS):
                _miss_s.append(str(c.get("id")))
        ok("simple.html: every closed paper trade is listed (exit px, %, realised)",
           not _miss_s, f"missing {_miss_s}")

# ---------- 11. the root pipeline and the src/ mirror must be byte-identical ----------
# The pipeline exists in two layouts at once (working copy at the root, published
# repo under src/) and refresh.sh resolves each step as ROOT/<name> then
# src/<name>. If the two copies drift, a step can run one revision locally and
# ship another, and a clean checkout of the repo cannot reproduce the pages.
# sync_src.py copies root -> src/; this check fails the audit if they differ.
_PIPELINE = [
    "arena.py", "gates.py", "dsr.py", "engine.py", "live_book.py", "live_section.py",
    "ledger.py", "build_index.py", "build_page.py", "build_validation.py",
    "build_detail_data.py", "build_repeat.py", "forensics.py", "verify_numbers.py",
    "validate.py", "cv_validate.py", "survivor.py", "survivor_refresh.py", "pbo_stability.py",
    "cost_margin.py", "sync_queue_book.py", "simple.py", "mk_simple_page.py",
    "samples_live.py", "samples_top20.py", "refresh.sh",
]
if os.path.isdir("src"):
    _drift = []
    for _n in _PIPELINE:
        _r, _s = _n, os.path.join("src", _n)
        if not os.path.exists(_r):
            continue
        if not os.path.exists(_s):
            _drift.append(f"{_n}: src/ copy missing"); continue
        if open(_r, "rb").read() != open(_s, "rb").read():
            _drift.append(f"{_n}: root != src/")
    ok("src/ mirror: every pipeline script is byte-identical to the root copy",
       not _drift, "; ".join(_drift[:6]))

# ---------- 12. research/pbo-stability.json must agree with research/gates.json ----------
# pbo_stability.py recomputes gate 2 (CSCV PBO) at S=4/6/8/10/12 for every family.
# Until 2026-12-25 it was hardcoded to Trend and never run by refresh.sh, so the file
# froze at an older build while gates.json moved on and a newly 4/4 family
# (MomentumRotation) had no stability reading at all. refresh.sh now runs it after
# cv_validate.py; this check fails the audit if the S=8 value disagrees with gates.json
# or if a family that clears all four gates is missing.
if os.path.exists("research/gates.json") and os.path.exists("research/pbo-stability.json"):
    _GP = json.load(open("research/gates.json"))
    _PS = json.load(open("research/pbo-stability.json"))
    _pf = _PS.get("families") or {}
    _cvf = _GP["cv"]["families"]
    _bad12 = []
    for f in _cvf:
        pf = _pf.get(f["family"])
        if not pf:
            _bad12.append(f"{f['family']}: missing"); continue
        s8 = (pf.get("cscv") or {}).get("8", {}).get("pbo")
        if s8 is None or abs(float(s8) - float(f["pbo_mean"])) > 1e-3:
            _bad12.append(f"{f['family']}: {s8} vs {f['pbo_mean']:.4f}")
    ok("research/pbo-stability.json: S=8 PBO per family = research/gates.json",
       not _bad12, "; ".join(_bad12[:6]))
    _clearing = sorted(f["family"] for f in _cvf if f["gate1_5of6"] and f["gate2_pbo"]
                        and f["gate3_dsr"] and f["gate4_cost20"])
    _missing_clear = [fam for fam in _clearing
                       if not (_pf.get(fam) or {}).get("clears_all_four")]
    ok("research/pbo-stability.json: lists every family clearing all four gates",
       not _missing_clear, f"missing {_missing_clear}")

# ---------- 13. research/cost_margin.json must agree with research/gates.json ----------
# cost_margin.py computes each config's break-even cost per side (the sharper form of
# gate 4) and copies the gate panel's readings for the best-by-IS config of each family.
# It was NOT run by refresh.sh, so the file sat at the 2026-12-15 build for 11 days while
# gates.json moved on. refresh.sh now runs it right after pbo_stability.py; this check
# fails the audit if its gate readings or roster counts disagree with gates.json.
if os.path.exists("research/gates.json") and os.path.exists("research/cost_margin.json"):
    _GC = json.load(open("research/gates.json"))
    _CM = json.load(open("research/cost_margin.json"))
    _ccv = {f["family"]: f for f in _GC["cv"]["families"]}
    _cm_fams = {f["family"]: f for f in _CM.get("families", [])}
    _bad13 = []
    for fam, g in _ccv.items():
        c = _cm_fams.get(fam)
        if not c:
            _bad13.append(f"{fam}: missing"); continue
        if c.get("id") != g["best_by_is"]:
            _bad13.append(f"{fam}: id {c.get('id')} vs {g['best_by_is']}")
        for k_cm, k_g in (("fold_pos", "best_fold_pos"), ("pbo_mean", "pbo_mean"),
                          ("dsr_prob_N", "dsr_prob_N"), ("sr20_ann", "best_sr20_ann")):
            if abs(float(c.get(k_cm, float("nan"))) - float(g.get(k_g, float("nan")))) > 1e-6:
                _bad13.append(f"{fam}: {k_cm} {c.get(k_cm)} vs {g.get(k_g)}")
        if (bool(c.get("gate1")), bool(c.get("gate2")), bool(c.get("gate3")), bool(c.get("gate4"))) != (
                bool(g["gate1_5of6"]), bool(g["gate2_pbo"]), bool(g["gate3_dsr"]), bool(g["gate4_cost20"])):
            _bad13.append(f"{fam}: gate flags differ")
    ok("research/cost_margin.json: per-family gate readings = research/gates.json",
       not _bad13, "; ".join(_bad13[:5]))
    ok("research/cost_margin.json: roster count = gates.json panel",
       int((_CM.get("counts") or {}).get("n", -1)) == int(_GC["panel"]["n_configs"]),
       f"{(_CM.get('counts') or {}).get('n')} vs {_GC['panel']['n_configs']}")
    _cm_gen = str(_CM.get("source", ""))
    if os.path.exists("arena.json"):
        _arena_gen = str(json.load(open("arena.json")).get("generated_utc", ""))
        ok("research/cost_margin.json: names the arena build it was computed from",
           _arena_gen in _cm_gen, f"source {_cm_gen[:80]!r} vs arena {_arena_gen}")

# ---------- 14. research/survivorship.json must match the current baseline and ex panels ----------
# survivor.py compares series_all.npz with five leave-one-out series_all_ex<SYM>.npz panels. Those
# panels were NOT rebuilt by refresh.sh, so on 2026-12-27 they still ended 2026-12-11/13 while the
# baseline ended 2026-12-24/26, and survivorship.json (and the hand-written .md) sat at the 2026-12-13
# build for 14 days. survivor_refresh.py rebuilds any stale ex panel and rewrites json + md; these
# checks fail the audit if the json disagrees with the baseline, or if any ex panel is behind.
if os.path.exists("series_all.npz") and os.path.exists("research/survivorship.json"):
    import numpy as _np14
    _z14 = _np14.load("series_all.npz")
    _bends = {k.split("__")[0]: str(_z14[k][-1]) for k in _z14.files if k.endswith("__dates")}
    _SV = json.load(open("research/survivorship.json"))
    _DROPS14 = {"NVDA": "EQUITY", "GLD": "ETF", "BTC-USD": "CRYPTO", "USDJPY=X": "FOREX", "GC=F": "COMMODITY"}
    _ex_ends = {}
    _ex_missing = []
    for _sym in _DROPS14:
        _p = "series_all_ex%s.npz" % _sym.replace("-", "").replace("=", "").replace(".", "")
        if not os.path.exists(_p):
            _ex_missing.append(_sym); continue
        _z = _np14.load(_p)
        _ex_ends[_sym] = {k.split("__")[0]: str(_z[k][-1]) for k in _z.files if k.endswith("__dates")}
    ok("survivorship: every leave-one-out panel exists", not _ex_missing, f"missing {_ex_missing}")
    _behind = [s for s, e in _ex_ends.items() if e != _bends]
    ok("survivorship: every leave-one-out panel ends on the same closed bars as the baseline",
       not _behind, f"{_behind} behind; baseline {_bends}")
    ok("survivorship: json baseline_ends = series_all.npz", _SV.get("baseline_ends") == _bends,
       f"{_SV.get('baseline_ends')} vs {_bends}")
    ok("survivorship: json ex_panel_ends = the ex panels on disk", _SV.get("ex_panel_ends") == _ex_ends,
       "mismatch")
    ok("survivorship: json lists all 5 leave-one-out classes",
       len(_SV.get("classes", [])) == len(_DROPS14),
       f"{len(_SV.get('classes', []))} vs {len(_DROPS14)}")
    if os.path.exists("arena.json"):
        _agen = str(json.load(open("arena.json")).get("generated_utc", ""))
        ok("survivorship: json names the arena build it was computed from",
           _SV.get("arena_generated_utc") == _agen,
           f"{_SV.get('arena_generated_utc')} vs {_agen}")

print(f"{'PASS' if not FAILS else 'FAIL'}  {len(CHECKS)-len(FAILS)}/{len(CHECKS)} checks")
for n, good, detail in CHECKS:
    if not good:
        print(f"  FAIL  {n}  ({detail})")
if FAILS:
    sys.exit(1)
