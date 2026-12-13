"""Live paper book: places timestamped picks at REAL current market prices.

Rules are evaluated only on CLOSED daily bars (yesterday and earlier).
A signal that fires opens a position at the live quote fetched THIS RUN,
stamped with the UTC time of that fetch. Positions persist in live.json so
P&L accrues from the real entry price and time.
"""
import json, csv, math, os, ssl, sys, urllib.request, datetime

BUDGET = 500.0
COST = 0.0005

UNIVERSE = [
    ("L01", "BTCUSDT",  "CRYPTO",    "mean-rev", "BTC-USD.csv", 2, 10),
    ("L02", "ETHUSDT",  "CRYPTO",    "mean-rev", "ETH-USD.csv", 2, 10),
    ("L03", "SOLUSDT",  "CRYPTO",    "mean-rev", "SOL-USD.csv", 2, 10),
    ("L04", "SPY",      "ETF",       "trend",    "SPY.csv",     50, 200),
    ("L05", "QQQ",      "ETF",       "trend",    "QQQ.csv",     50, 200),
    ("L06", "NVDA",     "EQUITY",    "momentum", "NVDA.csv",   126, None),
    ("L07", "GLD",      "COMMODITY", "breakout", "GLD.csv",     20, None),
    ("L08", "TLT",      "ETF",       "mean-rev", "TLT.csv",      2, 10),
    ("L09", "EURUSD=X", "FOREX",     "trend",    "EURUSD_X.csv",50, 200),
    ("L10", "GC=F",     "COMMODITY", "breakout", "GC_F.csv",    20, None),
    ("L11", "MSFT",     "EQUITY",    "momentum", "MSFT.csv",   126, None),
    ("L12", "AAPL",     "EQUITY",    "momentum", "AAPL.csv",   126, None),
    ("L13", "AMZN",     "EQUITY",    "momentum", "AMZN.csv",   126, None),
    ("L14", "JPM",      "EQUITY",    "trend",    "JPM.csv",     50, 200),
    ("L15", "XOM",      "EQUITY",    "trend",    "XOM.csv",     50, 200),
    ("L16", "IWM",      "ETF",       "trend",    "IWM.csv",     50, 200),
    ("L17", "EEM",      "ETF",       "trend",    "EEM.csv",     50, 200),
    ("L18", "GLD",      "COMMODITY", "trend",    "GLD.csv",     50, 200),
    ("L19", "CL=F",     "COMMODITY", "trend",    "CL_F.csv",    50, 200),
    ("L20", "NG=F",     "COMMODITY", "mean-rev", "NG_F.csv",     2, 10),
]

CTX = ssl.create_default_context()

def get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 goldmine-paper/1.0"})
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return json.loads(r.read().decode())

def quote(sym):
    """Live price right now + 24h range where available."""
    if sym.endswith("USDT"):
        t = get(f"https://api.binance.com/api/v3/ticker/24hr?symbol={sym}")
        return float(t["lastPrice"]), float(t["lowPrice"]), float(t["highPrice"]), float(t["priceChangePercent"]), "Binance spot"
    m = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1d&interval=5m")["chart"]["result"][0]["meta"]
    px = m.get("regularMarketPrice")
    return float(px), float(m.get("regularMarketDayLow") or px), float(m.get("regularMarketDayHigh") or px), None, "Yahoo Finance"

def bars(path):
    """CLOSED daily bars only, dividend-adjusted as a consistent OHLC set.

    Today's row is always dropped: at any moment during the session it is a
    partial candle, so a signal computed on it is not tradeable and its
    "close" is just the last tick.
    """
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    out = []
    with open(os.path.join("data", path)) as f:
        rd = csv.DictReader(f)
        dk = "date" if "date" in (rd.fieldnames or []) else (rd.fieldnames or [""])[0]
        for r in rd:
            try:
                o, h, l, c = float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])
                adj = float(r.get("adjclose") or c) or c
                d = str(r[dk])[:10]
                if d >= today:
                    continue
                k = adj / c if c else 1.0
                out.append((d, o * k, h * k, l * k, adj))
            except Exception:
                pass
    out.sort(key=lambda x: x[0])
    return out

def sma(v, n):
    return sum(v[-n:]) / n if len(v) >= n else None

def rsi(v, n=2):
    """Wilder RSI on closes."""
    if len(v) < n + 1: return None
    g = l = 0.0
    for i in range(1, n + 1):
        d = v[i] - v[i - 1]
        g += max(d, 0); l += max(-d, 0)
    ag, al = g / n, l / n
    for i in range(n + 1, len(v)):
        d = v[i] - v[i - 1]
        ag = (ag * (n - 1) + max(d, 0)) / n
        al = (al * (n - 1) + max(-d, 0)) / n
    if al == 0: return 100.0
    rs = ag / al
    return 100 - 100 / (1 + rs)

def signal(kind, b, p1, p2):
    """Decide from CLOSED bars only. Returns (side or None, reason, detail)."""
    c = [x[4] for x in b]; h = [x[2] for x in b]
    if kind == "mean-rev":
        r = rsi(c, p1)
        if r is None: return None, "not enough bars", {}
        if r < p2:
            return "long", f"RSI({p1}) {r:.1f} < {p2} — oversold on the closed bar", {"rsi": r}
        return None, f"RSI({p1}) {r:.1f} — no oversold trigger (<{p2} needed)", {"rsi": r}
    if kind == "trend":
        f, s = sma(c, p1), sma(c, p2)
        if f is None or s is None: return None, "not enough bars", {}
        if f > s:
            return "long", f"SMA{p1} {f:,.2f} > SMA{p2} {s:,.2f} — uptrend on closed bars", {"fast": f, "slow": s}
        return None, f"SMA{p1} {f:,.2f} < SMA{p2} {s:,.2f} — downtrend, no long", {"fast": f, "slow": s}
    if kind == "momentum":
        if len(c) <= p1: return None, "not enough bars", {}
        m = c[-1] / c[-1 - p1] - 1
        if m > 0:
            return "long", f"{p1}-day momentum {m*100:+.1f}% > 0", {"mom": m}
        return None, f"{p1}-day momentum {m*100:+.1f}% — negative, no long", {"mom": m}
    if kind == "breakout":
        if len(h) < p1 + 1: return None, "not enough bars", {}
        prior = max(h[-p1 - 1:-1])
        if c[-1] >= prior:
            return "long", f"close {c[-1]:,.2f} broke {p1}-day high {prior:,.2f}", {"level": prior}
        return None, f"close {c[-1]:,.2f} below {p1}-day high {prior:,.2f}", {"level": prior}
    return None, "unknown rule", {}

def exit_signal(kind, b, p1, p2):
    """The mirror of each entry rule, evaluated on closed bars only."""
    c = [x[4] for x in b]
    h = [x[2] for x in b]
    l = [x[3] for x in b]
    if kind == "trend":
        s1, s2 = sma(c, p1), sma(c, p2)
        if s1 is None or s2 is None: return False, "no exit: not enough bars"
        return (s1 < s2), f"SMA{p1} {s1:,.2f} {'<' if s1 < s2 else '>'} SMA{p2} {s2:,.2f}"
    if kind == "mean-rev":
        r = rsi(c, 2)
        if r is None: return False, "no exit: no RSI"
        return (r > 60), f"RSI(2) {r:.1f} {'> 60 — reverted' if r > 60 else '<= 60'}"
    if kind == "momentum":
        if len(c) < p1 + 1: return False, "no exit: short history"
        m = (c[-1] / c[-p1 - 1] - 1) * 100
        return (m < 0), f"{p1}-day momentum {m:+.1f}% {'< 0' if m < 0 else '>= 0'}"
    if kind == "breakout":
        if len(l) < 11: return False, "no exit: short history"
        lo = min(l[-10:])
        return (c[-1] < lo), f"close {c[-1]:,.2f} {'<' if c[-1] < lo else '>'} 10-day low {lo:,.2f}"
    return False, "no exit rule"

def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    stamp = now.strftime("%Y-%m-%d %H:%M:%SZ")
    state = {"positions": {}}
    closed, history = [], []
    if os.path.exists("live.json"):
        try:
            old = json.load(open("live.json"))
            state["positions"] = {p["id"]: p for p in old.get("positions", [])}
            closed = old.get("closed", [])
            history = old.get("scan_history", [])[-199:]
        except Exception:
            pass

    marks, watching, errors, rows = [], [], [], []
    signals_long = entries = exits = 0
    last_bars = []
    for pid, sym, cls, kind, f, p1, p2 in UNIVERSE:
        row = {"id": pid, "symbol": sym, "class": cls, "rule": kind}
        try:
            px, lo, hi, chg, src = quote(sym)
        except Exception as e:
            msg = str(e)[:120]
            errors.append({"id": pid, "symbol": sym, "error": msg})
            rows.append({**row, "decision": "ERROR", "why": msg, "px": None, "last_bar": None})
            continue
        b = bars(f)
        if not b:
            errors.append({"id": pid, "symbol": sym, "error": "no cached bars"})
            rows.append({**row, "decision": "ERROR", "why": "no cached bars",
                         "px": round(px, 6), "last_bar": None})
            continue
        side, why, det = signal(kind, b, p1, p2)
        last_bar, last_close = b[-1][0], b[-1][4]
        last_bars.append(last_bar)
        if side == "long":
            signals_long += 1

        pos = state["positions"].get(pid)
        decision = None
        if pos is None and side == "long":
            notional = BUDGET / (1 + COST)
            qty = notional / px
            pos = {
                "id": pid, "symbol": sym, "class": cls, "rule": kind,
                "side": "long", "status": "OPEN",
                "entry_utc": stamp, "entry_px": round(px, 6), "qty": qty,
                "notional": round(notional, 2), "why_in": why,
                "signal_bar": last_bar, "signal_close": last_close,
                "quote_source": src,
            }
            state["positions"][pid] = pos
            entries += 1
            decision = "NEW_ENTRY"

        if pos is None:
            watching.append({"id": pid, "symbol": sym, "class": cls, "rule": kind,
                             "px": px, "chg": chg, "src": src, "why": why,
                             "last_bar": last_bar, "last_close": last_close, **det})
            rows.append({**row, "decision": "NO_SIGNAL", "why": why,
                         "px": round(px, 6), "last_bar": last_bar})
            continue

        hit, why_out = exit_signal(kind, b, p1, p2)
        if hit:
            exit_notional = px * pos["qty"]
            pnl = (px - pos["entry_px"]) * pos["qty"] - pos["notional"] * COST - exit_notional * COST
            closed.append({**pos, "status": "CLOSED", "exit_utc": stamp, "exit_px": round(px, 6),
                           "why_out": why_out, "exit_source": src,
                           "realized": round(pnl, 2),
                           "ret_pct": round((px / pos["entry_px"] - 1) * 100, 3),
                           "held_hours": round((now - datetime.datetime.strptime(
                               pos["entry_utc"], "%Y-%m-%d %H:%M:%SZ").replace(
                               tzinfo=datetime.timezone.utc)).total_seconds() / 3600, 2)})
            state["positions"].pop(pid, None)
            watching.append({"id": pid, "symbol": sym, "class": cls, "rule": kind,
                             "px": px, "chg": chg, "src": src,
                             "why": f"EXITED: {why_out}", "last_bar": last_bar, "last_close": last_close})
            exits += 1
            rows.append({**row, "decision": "EXIT", "why": why_out,
                         "px": round(px, 6), "last_bar": last_bar})
            continue

        upnl = (px - pos["entry_px"]) * pos["qty"] - pos["notional"] * COST
        pct = (px / pos["entry_px"] - 1) * 100
        marks.append({**pos, "px_now": round(px, 6), "chg": chg, "upnl": round(upnl, 2),
                      "pct": round(pct, 3), "equity": round(BUDGET + upnl, 2),
                      "why_now": why})
        rows.append({**row, "decision": decision or "HOLD", "why": why,
                     "px": round(px, 6), "last_bar": last_bar})

    realized = sum(c.get("realized", 0) for c in closed)
    scan = {
        "as_of_utc": stamp,
        "symbols": len(UNIVERSE),
        "held": len(marks),
        "signals_long": signals_long,
        "new_entries": entries,
        "exits": exits,
        "no_signal": sum(1 for r in rows if r["decision"] == "NO_SIGNAL"),
        "errors": sum(1 for r in rows if r["decision"] == "ERROR"),
        "last_closed_bar": max(last_bars) if last_bars else None,
        "rows": rows,
    }
    history.append({k: scan[k] for k in ("as_of_utc", "symbols", "held", "signals_long",
                                         "new_entries", "exits", "no_signal", "errors",
                                         "last_closed_bar")})
    out = {"generated_utc": stamp, "budget_per_book": BUDGET, "cost_bps_per_side": COST * 1e4,
           "positions": marks, "closed": closed, "watching": watching, "errors": errors,
           "scan": scan, "scan_history": history[-200:],
           "counts": {"opened_total": len(marks) + len(closed), "open": len(marks),
                      "closed": len(closed), "watching": len(watching), "errors": len(errors),
                      "realized": round(realized, 2)}}
    json.dump(out, open("live.json", "w"), indent=1)
    print(f"{stamp}  open={len(marks)}  watching={len(watching)}  errors={len(errors)}")
    print(f"  SCAN symbols={scan['symbols']} signals_long={scan['signals_long']} "
          f"new_entries={scan['new_entries']} exits={scan['exits']} "
          f"no_signal={scan['no_signal']} held={scan['held']} last_bar={scan['last_closed_bar']}")
    for m in marks:
        print(f"  OPEN {m['id']} {m['symbol']:<9} entry {m['entry_px']:>12,.4f} now {m['px_now']:>12,.4f} {m['pct']:+6.2f}%  ${m['upnl']:+7.2f}  @{m['entry_utc']}")
    for w in watching:
        print(f"  --   {w['id']} {w['symbol']:<9} {w['why'][:70]}")
    for e in errors:
        print(f"  ERR  {e['id']} {e['symbol']}: {e['error']}")

if __name__ == "__main__":
    main()
