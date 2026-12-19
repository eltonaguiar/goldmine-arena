"""Live paper-book section for simple.html.

Reconstructed 2026-12-19: the original module was never committed, so this
renders the section from live.json (the authoritative book state) with the
same information the page audit expects: opened / open / closed counts plus
the per-position detail.
"""
import json, os


def _esc(x):
    return (str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace("'", "&#39;").replace('"', "&quot;"))


def _money(x):
    try:
        return f"${float(x):,.2f}"
    except (TypeError, ValueError):
        return "&mdash;"


def _load():
    path = "live.json"
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build_livebook(d=None):
    L = _load()
    if L is None:
        return ('<div class="empty">No live book snapshot (live.json) on this build &mdash; '
                'the paper book was not refreshed.</div>')
    c = L.get("counts") or {}
    opened = c.get("opened_total", 0)
    open_n = c.get("open", 0)
    closed_n = c.get("closed", 0)
    watching_n = c.get("watching", 0)
    errors_n = c.get("errors", 0)

    out = ['<h2><span class="n">0</span>The paper book</h2>']
    out.append(f'<div class="note"><b>{_esc(opened)} trades opened</b> &middot; '
               f'{_esc(open_n)} open &middot; {_esc(closed_n)} closed &middot; '
               f'{_esc(watching_n)} watching &middot; {_esc(errors_n)} errors. '
               f'Book snapshot: {_esc(L.get("generated_utc", "unknown"))}.</div>')

    pos = L.get("positions") or []
    if pos:
        rows = []
        for p in pos:
            rows.append(
                "<tr>"
                f'<td>{_esc(p.get("id", ""))}</td>'
                f'<td class="strong">{_esc(p.get("symbol", ""))}</td>'
                f'<td>{_esc(p.get("class", ""))}</td>'
                f'<td>{_esc(p.get("side", ""))}</td>'
                f'<td>{_esc(p.get("rule", ""))}</td>'
                f'<td>{_esc(p.get("entry_utc", ""))}</td>'
                f'<td>{_esc(p.get("entry_px", ""))}</td>'
                f'<td>{_esc(round(float(p.get("qty") or 0), 6))}</td>'
                f'<td>{_esc((p.get("why_in") or "")[:140])}</td>'
                "</tr>")
        out.append('<table><thead><tr><th>id</th><th>symbol</th><th>class</th><th>side</th>'
                   '<th>rule</th><th>entry UTC</th><th>entry px</th><th>qty</th><th>why in</th>'
                   f'</tr></thead><tbody>{"".join(rows)}</tbody></table>')

    closed = L.get("closed") or []
    if closed_n == 0 or not closed:
        out.append('<div class="empty">No completed trades yet &mdash; every position in the book is still open.</div>')
    else:
        rows = []
        for t in closed[-20:]:
            rows.append(
                "<tr>"
                f'<td>{_esc(t.get("id", ""))}</td>'
                f'<td class="strong">{_esc(t.get("symbol", ""))}</td>'
                f'<td>{_esc(t.get("side", ""))}</td>'
                f'<td>{_esc(t.get("entry_px", ""))}</td>'
                f'<td>{_esc(t.get("exit_px", ""))}</td>'
                f'<td>{_money(t.get("pnl"))}</td>'
                f'<td>{_esc(t.get("exit_reason", ""))}</td>'
                "</tr>")
        out.append('<h3>Closed trades</h3><table><thead><tr><th>id</th><th>symbol</th><th>side</th>'
                   '<th>entry</th><th>exit</th><th>PnL</th><th>reason</th></tr></thead>'
                   f'<tbody>{"".join(rows)}</tbody></table>')

    watch = L.get("watching") or []
    if watch:
        names = []
        for w in watch[:40]:
            names.append(_esc(w.get("symbol") if isinstance(w, dict) else w))
        out.append(f'<div class="empty">Watching ({len(watch)}): ' + ", ".join(names) + "</div>")

    errs = L.get("errors") or []
    if errs:
        out.append(f'<div class="empty">Errors: {_esc(len(errs))} &mdash; {_esc(str(errs)[:300])}</div>')

    return "\n".join(out)
