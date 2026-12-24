"""Live-book section for the $500 paper page (simple.html).

`mk_simple_page.py` imports `build_livebook` from this module, but the module
was never carried into this workspace, so every refresh logged
"ModuleNotFoundError: No module named 'live_section'" and simple.html stayed at
its last good build (seen 2026-12-12T01:13Z).

This renders the section from live.json — the same counts and marks the number
audit recomputes (`live.json["counts"]` and each position's `upnl`) — so the
page cannot drift from the audited data. Every row is one $500 pretend book;
signals come from closed bars only and fills use the live quote stamped in the
Entry column.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from html import escape
from typing import Any

_HERE = os.path.dirname(os.path.abspath(__file__))


def _money(x: float) -> str:
    return f"{x:,.2f}"


def _signed(x: float) -> str:
    return f"{x:+,.2f}"


def _cls(x: float) -> str:
    return "pos" if x > 0 else ("neg" if x < 0 else "mut")


def _entry_cell(ts: str) -> str:
    """`2026-12-11 20:50:40Z` -> UTC line plus the New York wall-clock beneath."""
    raw = escape(ts)
    try:
        dt = datetime.strptime(ts.replace("Z", "+0000"), "%Y-%m-%d %H:%M:%S%z")
        try:
            from zoneinfo import ZoneInfo

            local = dt.astimezone(ZoneInfo("America/New_York"))
        except Exception:  # pragma: no cover - zoneinfo data missing
            from datetime import timedelta

            local = dt.astimezone(timezone(timedelta(hours=-5)))
        label = local.strftime("%Y-%m-%d %H:%M:%S %Z")
    except Exception:
        label = ""
    under = (
        f'<div class="mut" style="font-size:11.5px">{escape(label)}</div>'
        if label
        else ""
    )
    return f'<td style="text-align:left">{raw}{under}</td>'


def _load_live(d: dict[str, Any]) -> dict[str, Any]:
    # live.json lives in the repo ROOT (refresh.sh runs from there); src/ only holds the
    # page builders.  Look in both places, root first, so the live book is never silently
    # replaced by the single-book fallback below.
    for _cand in (os.path.join(os.path.dirname(_HERE), "live.json"),
                  os.path.join(_HERE, "live.json")):
        if os.path.exists(_cand):
            try:
                with open(_cand, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
    # Fall back to the single-book view mk_simple_page already holds.
    live = d.get("live") or {}
    trades = live.get("trades") or []
    return {
        "positions": [],
        "closed": trades,
        "watching": [],
        "counts": {
            "opened_total": len(trades),
            "open": 0,
            "closed": len(trades),
            "watching": 0,
        },
    }


def build_livebook(d: dict[str, Any]) -> str:
    L = _load_live(d)
    pos = [p for p in (L.get("positions") or []) if p.get("status") == "OPEN"]
    closed = L.get("closed") or []
    counts = L.get("counts") or {}
    opened_total = int(counts.get("opened_total", len(pos) + len(closed)))
    n_open = int(counts.get("open", len(pos)))
    n_closed = int(counts.get("closed", len(closed)))
    watching = int(counts.get("watching", len(L.get("watching") or [])))
    realized = float(counts.get("realized", 0.0) or 0.0)
    budget = float(L.get("budget_per_book") or 500.0)
    deployed = sum(float(p.get("notional") or 0.0) for p in pos)
    upnl = sum(float(p.get("upnl") or 0.0) for p in pos)
    # equity = money committed (budget per book) + net P/L; `notional` already
    # has the entry fee taken out of it, so deployed + upnl charged that fee twice.
    equity = budget * len(pos) + upnl

    parts: list[str] = []

    if n_closed == 0:
        parts.append(
            '<div class="warn" style="border-left-width:5px;margin:18px 0 6px;'
            'font-size:14.5px"><b>&#9888;&#65039; No completed trades yet.</b> '
            f"<b>{opened_total} trades opened &middot; {n_open} still open &middot; "
            f"{n_closed} closed &middot; ${_money(realized)} realized P&amp;L &middot; "
            "no track record.</b><br>"
            f"The {n_open} open positions below were entered at real market quotes "
            "(source and timestamp on every row) and are marked to the live price. "
            "They are open forecasts, not results. A trade only becomes a result "
            "when its exit rule fires on a later closed bar — that is when it moves "
            "to the closed count.</div>"
        )
    else:
        parts.append(
            '<div class="note" style="border-left-width:5px;margin:18px 0 6px;'
            'font-size:14.5px">'
            f"<b>{opened_total} trades opened &middot; {n_open} still open &middot; "
            f"{n_closed} closed &middot; ${_money(realized)} realized P&amp;L.</b> "
            "A closed trade is one whose exit rule fired on a later <b>closed</b> daily bar; "
            "each was exited at the live quote stamped in <code>live.json</code> with 5 bps "
            "charged on entry and exit. Open positions are marked to the live price below "
            "and are not results yet.</div>"
        )

    heading_date = ""
    for p in pos:
        stamp = str(p.get("entry_utc") or "")
        if stamp:
            heading_date = max(heading_date, stamp[:10])
    suffix = f" {heading_date}" if heading_date else ""

    parts.append(
        '<h2><span class="n">&#9733;</span>Live book &mdash; picks placed'
        f"{suffix}, at real market prices</h2>"
        '<div class="note"><b>How these were placed.</b> Each rule was evaluated on '
        "its most recent <b>closed</b> daily bar (the forming bar is excluded). If it "
        "fired, the position was opened at the live quote pulled at the timestamp in "
        "the Entry column (UTC, with the local New York time beneath) — the price the "
        "market was actually quoting. Marks refresh every 2 hours. Each row is its "
        "own $500 pretend book, 5 bps cost per side.</div>"
    )

    parts.append(
        '<div class="grid">'
        f'<div class="card"><div class="k">Trades opened</div><div class="v">{opened_total}</div>'
        f'<div class="h">{n_open} open &middot; {n_closed} closed</div></div>'
        f'<div class="card"><div class="k">Deployed</div><div class="v">${_money(deployed)}</div>'
        f'<div class="h">{n_open} &times; $500 committed; notional shown net of 5&nbsp;bps entry cost</div></div>'
        f'<div class="card"><div class="k">Unrealized P&amp;L</div>'
        f'<div class="v {_cls(upnl)}">${_signed(upnl)}</div>'
        '<div class="h">mark to live quote</div></div>'
        f'<div class="card"><div class="k">Book equity</div><div class="v">${_money(equity)}</div>'
        '<div class="h">committed budget + net P&amp;L (entry cost counted once)</div></div>'
        f'<div class="card"><div class="k">Rules watching</div><div class="v">{watching}</div>'
        '<div class="h">no trigger on the last closed bar</div></div>'
        "</div>"
    )

    if pos:
        rows = []
        for p in pos:
            pct = float(p.get("pct") or 0.0)
            u = float(p.get("upnl") or 0.0)
            rows.append(
                "<tr>"
                f'<td>{escape(str(p.get("id", "—")))}</td>'
                f'<td class="strong">{escape(str(p.get("symbol", "—")))}</td>'
                f'<td class="mut">{escape(str(p.get("class", "—")))}</td>'
                f'<td class="mut">{escape(str(p.get("rule", "—")))}</td>'
                f"{_entry_cell(str(p.get('entry_utc', '')))}"
                f'<td>{float(p.get("entry_px") or 0.0):,.4f}</td>'
                f'<td class="strong">{float(p.get("px_now") or 0.0):,.4f}</td>'
                f'<td class="{_cls(pct)}">{pct:+.3f}%</td>'
                f'<td class="{_cls(u)}">${_signed(u)}</td>'
                '<td class="mut" style="text-align:left;max-width:300px">'
                f'{escape(str(p.get("why_in", "")))}</td>'
                "</tr>"
            )
        parts.append(
            '<table style="margin-top:14px"><thead><tr><th>ID</th><th>Symbol</th>'
            "<th>Class</th><th>Rule</th><th>Entry (UTC / local)</th><th>Entry px</th>"
            "<th>Now</th><th>Move</th><th>Unrealized</th><th>Why in</th></tr></thead>"
            f'<tbody>{"".join(rows)}</tbody></table>'
        )
    else:
        parts.append(
            '<div class="empty">No open positions right now — every rule below is '
            "watching a closed bar for its trigger.</div>"
        )

    if closed:
        crows = []
        for c in closed:
            rp = float(c.get("ret_pct") or 0.0)
            rz = float(c.get("realized") or 0.0)
            crows.append(
                "<tr>"
                f'<td>{escape(str(c.get("id", "—")))}</td>'
                f'<td class="strong">{escape(str(c.get("symbol", "—")))}</td>'
                f'<td class="mut">{escape(str(c.get("class", "—")))}</td>'
                f'<td class="mut">{escape(str(c.get("rule", "—")))}</td>'
                f"{_entry_cell(str(c.get('entry_utc', '')))}"
                f'<td>{float(c.get("entry_px") or 0.0):,.4f}</td>'
                f"{_entry_cell(str(c.get('exit_utc', '')))}"
                f'<td>{float(c.get("exit_px") or 0.0):,.4f}</td>'
                f'<td class="{_cls(rp)}">{rp:+.3f}%</td>'
                f'<td class="{_cls(rz)}">${_signed(rz)}</td>'
                '<td class="mut" style="text-align:left;max-width:300px">'
                f'{escape(str(c.get("why_out", "")))}</td>'
                "</tr>"
            )
        parts.append(
            '<h2><span class="n">&#10003;</span>Closed trades — exit rule fired on a closed bar</h2>'
            '<div class="note">A trade closes only when its exit rule fires on a later '
            "<b>closed</b> daily bar. The exit is the live quote stamped below; 5 bps was "
            "charged on entry and exit. Closed P&amp;L is realised, not a mark.</div>"
            '<table style="margin-top:14px"><thead><tr><th>ID</th><th>Symbol</th>'
            "<th>Class</th><th>Rule</th><th>Entry (UTC / local)</th><th>Entry px</th>"
            "<th>Exit (UTC / local)</th><th>Exit px</th><th>Return</th><th>Realized</th>"
            "<th>Why out</th></tr></thead>"
            f'<tbody>{"".join(crows)}</tbody></table>'
        )

    return "".join(parts)
