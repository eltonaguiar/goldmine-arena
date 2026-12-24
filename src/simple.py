"""Portfolio 001 - $500 paper account, forward-only.

Rules that make this honest:
  * only CLOSED daily bars produce signals (a bar is closed once its UTC day ends)
  * a signal from bar i's close is executed at bar i+1's OPEN - the first price a
    human could have traded after seeing that close
  * the live account starts today, flat, in cash; historical trades are reported
    separately as a backtest and never mixed into the live record
"""
import json, math, datetime as dt
import requests, pandas as pd

import engine as E

SYM = "BTC-USD"
BUDGET = 500.0
COST = 0.0005           # 5 bps per side
STOP = 0.04             # -4% hard stop
NOW = dt.datetime.utcnow()
TODAY = NOW.date()

df = E.yahoo(SYM)
closed = df[df.index.date < TODAY].copy()          # bars whose UTC day has finished
partial = df[df.index.date == TODAY]
o = closed["open"].values; h = closed["high"].values
l = closed["low"].values;  c = closed["close"].values
dates = [d.strftime("%Y-%m-%d") for d in closed.index]
sma20 = closed["close"].rolling(20).mean().values
sma10 = closed["close"].rolling(10).mean().values

def bull_engulf(i):
    if i < 1 or not (c[i-1] < o[i-1] and c[i] > o[i]): return False
    return c[i] >= o[i-1] and o[i] <= c[i-1] and (c[i]-o[i]) > (o[i-1]-c[i-1])

def bear_engulf(i):
    if i < 1 or not (c[i-1] > o[i-1] and c[i] < o[i]): return False
    return c[i] <= o[i-1] and o[i] >= c[i-1] and (o[i]-c[i]) > (c[i-1]-o[i-1])

def entry_ok(i):
    return bull_engulf(i) and not math.isnan(sma20[i]) and c[i] > sma20[i]

# ---------------- backtest (clearly NOT live money) ----------------
cash, qty, pos, entry = BUDGET, 0.0, 0, None
trades, eq_bt = [], []
pending = None                     # decision made at close of bar i, filled at open of i+1
for i in range(len(closed)):
    fill_px = None
    if pending == "buy" and pos == 0:
        fill_px = o[i]
        qty = (cash * (1-COST)) / fill_px
        cash -= qty * fill_px * (1+COST)
        pos = 1
        entry = {"date": dates[i], "px": float(fill_px), "reason": "bullish engulfing above SMA20 (signal 2026-.. prior close)"}
    elif pending == "sell" and pos == 1:
        fill_px = o[i]
        cash += qty * fill_px * (1-COST)
        pnl_n = qty*(fill_px-entry["px"]) - qty*entry["px"]*COST - qty*fill_px*COST
        trades.append({**{k: entry[k] for k in ("date","px","reason")},
                       "exit_date": dates[i], "exit_px": float(fill_px),
                       "days": (closed.index[i]-closed.index[dates.index(entry["date"])]).days,
                       "pnl": round(pnl_n, 2),
                       "ret_pct": round(pnl_n / (qty*entry["px"]) * 100, 2),
                       "why": pending_why if False else entry.get("why","exit rule")})
        qty, pos, entry = 0.0, 0, None
    pending = None
    # stop is intrabar and beats any close-based decision
    if pos == 1 and entry:
        stop_px = entry["px"]*(1-STOP)
        if l[i] <= stop_px:
            sp = min(stop_px, o[i])
            cash += qty*sp*(1-COST)
            pnl_s = qty*(sp-entry["px"]) - qty*entry["px"]*COST - qty*sp*COST
            trades.append({**{k: entry[k] for k in ("date","px","reason")},
                           "exit_date": dates[i], "exit_px": float(sp),
                           "days": (closed.index[i]-closed.index[dates.index(entry["date"])]).days,
                           "pnl": round(pnl_s, 2),
                           "ret_pct": round(pnl_s / (qty*entry["px"]) * 100, 2), "why": "stop -4%"})
            qty, pos, entry = 0.0, 0, None
    # decide at this close, for tomorrow's open
    if pos == 0 and entry_ok(i):
        pending = "buy"
    elif pos == 1 and entry:
        if bear_engulf(i):
            pending, entry["why"] = "sell", "bearish engulfing"
        elif not math.isnan(sma10[i]) and c[i] < sma10[i]:
            pending, entry["why"] = "sell", "close < SMA10"
    eq_bt.append(round(cash + qty*c[i], 2))

# The backtest window can end while a position is still open (no exit rule fired before the
# last closed bar).  equity_end then marks that position to the last close, so the published
# return is NOT the same as compounding the closed trades alone.  Publish the open position
# so the number audit can rebuild the same equity instead of guessing.
open_pos = None
if pos == 1 and entry:
    mark = float(c[-1])
    open_pos = {"date": entry["date"], "px": float(entry["px"]), "qty": float(qty),
                "mark_px": mark, "mark_date": dates[-1],
                "unrealized": round(qty*(mark-entry["px"]) - qty*entry["px"]*COST, 2),
                "why": entry.get("why", entry.get("reason", ""))}

bt_ret = (eq_bt[-1]/BUDGET-1)*100 if eq_bt else 0.0
wins = [t for t in trades if t["pnl"] > 0]
peak, mdd = BUDGET, 0.0
for v in eq_bt:
    peak = max(peak, v); mdd = min(mdd, v/peak-1)

# ---------------- market snapshot ----------------
snap = {"price": float(closed["close"].iloc[-1]), "as_of": dates[-1], "source": "Yahoo BTC-USD daily close"}
try:
    r = requests.get("https://api.binance.com/api/v3/ticker/24hr", params={"symbol":"BTCUSDT"}, timeout=10)
    r.raise_for_status(); j = r.json()
    snap = {"price": float(j["lastPrice"]), "as_of": NOW.strftime("%Y-%m-%d %H:%M UTC"),
            "chg24": float(j["priceChangePercent"]), "high24": float(j["highPrice"]),
            "low24": float(j["lowPrice"]), "source": "Binance spot BTCUSDT (keyless public API)"}
except Exception as e:
    snap["binance_error"] = str(e)[:120]

last_i = len(closed)-1
out = {
  "symbol": SYM, "budget": BUDGET,
  "strategy": "Bullish candlestick reversal above SMA20; exit on bearish engulfing, close below SMA10, or -4% stop",
  "generated_utc": NOW.strftime("%Y-%m-%d %H:%M:%SZ"),
  "live": {"opened": "2026-12-10", "cash": BUDGET, "qty": 0.0, "equity": BUDGET,
           "realized": 0.0, "unrealized": 0.0, "in_position": False, "trades": [],
           "first_decision": "the 2026-12-10 daily bar closes at 00:00 UTC on 2026-12-11; the first entry it allows fills at that bar's open"},
  "backtest": {"label": "Historical backtest - NOT live money", "trades": trades,
               "equity_end": eq_bt[-1] if eq_bt else BUDGET, "return_pct": round(bt_ret,2),
               "wins": len(wins), "n": len(trades),
               "hit": round(100*len(wins)/len(trades),1) if trades else 0.0,
               "max_dd_pct": round(mdd*100,2),
               "start": dates[20] if len(dates)>20 else dates[0], "end": dates[-1],
               "fills": "next bar's open, 5 bps per side",
               "open_position": open_pos,
               "buy_hold_pct": round((float(c[-1])/float(c[20])-1)*100,2) if len(c)>20 else 0.0},
  "market": snap,
  "now_signal": {"bar": dates[last_i], "close": float(c[last_i]),
                 "sma20": None if math.isnan(sma20[last_i]) else round(float(sma20[last_i]),2),
                 "sma10": None if math.isnan(sma10[last_i]) else round(float(sma10[last_i]),2),
                 "state": "flat", "setup_today": bool(entry_ok(last_i))},
  "chart": {"dates": dates[-140:], "o": [round(float(x),2) for x in o[-140:]],
            "h": [round(float(x),2) for x in h[-140:]], "l": [round(float(x),2) for x in l[-140:]],
            "c": [round(float(x),2) for x in c[-140:]],
            "sma20": [None if math.isnan(x) else round(float(x),2) for x in sma20[-140:]],
            "sma10": [None if math.isnan(x) else round(float(x),2) for x in sma10[-140:]]},
  "audit_bars": [{"date": dates[j], "o": round(float(o[j]),2), "h": round(float(h[j]),2),
                  "l": round(float(l[j]),2), "c": round(float(c[j]),2),
                  "sma20": None if math.isnan(sma20[j]) else round(float(sma20[j]),2)}
                 for j in range(max(0,len(closed)-10), len(closed))],
}
json.dump(out, open("simple.json","w"), indent=1)
print("closed bars", len(closed), "last", dates[-1], "price", round(float(c[-1]),2))
print("backtest trades", len(trades), "ret", round(bt_ret,2), "%  live trades 0  equity 500.00")
print("binance", snap.get("source"), snap.get("price"))
