"""samples_live.py - refresh samples/live.json, samples/ledger_sample.json and the
"current book" line in BLOCKERS.md / prompts.html.

The two sample files were written 2026-12-11 and still said 8 open / 0 closed /
$0 realized with L05 and L19 open; the live book has since closed L05 (QQQ, +$28.96)
and L19 (CL=F, +$24.55), opened L08 (TLT) and L20 (NG=F), and realized $53.51.
BLOCKERS.md and prompts.html still print "(current book: 8 open, 0 closed, 12
watching)" inside the B3 prompt.

Writes:
  samples/live.json          - live.json restricted to the sample fields
                                 (generated_utc, budget_per_book, cost_bps_per_side,
                                 counts, positions, watching, closed)
  samples/ledger_sample.json - the first 3 portfolios of ledger.json
  BLOCKERS.md, prompts.html  - the "(current book: X open, Y closed, Z watching)" phrase
                                 is rewritten from live.json counts (idempotent)
"""
import json
import re

SAMPLE_LIVE_KEYS = ["generated_utc", "budget_per_book", "cost_bps_per_side",
                      "counts", "positions", "watching", "closed"]
LEDGER_SAMPLE_N = 3
BOOK_RE = re.compile(r"\(current book: \d+ open, \d+ closed, \d+ watching\)")


def main():
    live = json.load(open("live.json", encoding="utf-8"))
    out_live = {k: live[k] for k in SAMPLE_LIVE_KEYS if k in live}
    json.dump(out_live, open("samples/live.json", "w", encoding="utf-8"), indent=1)

    ledger = json.load(open("ledger.json", encoding="utf-8"))
    sample = ledger[:LEDGER_SAMPLE_N]
    json.dump(sample, open("samples/ledger_sample.json", "w", encoding="utf-8"), indent=1)

    c = live.get("counts", {})
    book_txt = "(current book: %s open, %s closed, %s watching)" % (
        c.get("open"), c.get("closed"), c.get("watching"))
    updated = []
    for name in ("BLOCKERS.md", "prompts.html"):
        try:
            s = open(name, encoding="utf-8").read()
        except OSError:
            continue
        if not BOOK_RE.search(s):
            continue
        s2 = BOOK_RE.sub(book_txt, s)
        if s2 != s:
            open(name, "w", encoding="utf-8").write(s2)
            updated.append(name)

    print("wrote samples/live.json (%s; opened %s, open %s, closed %s, realized %s) "
          "and samples/ledger_sample.json (%d portfolios, %d trades); book line %r updated in %s"
          % (live.get("generated_utc"), c.get("opened_total"), c.get("open"), c.get("closed"),
             c.get("realized"), len(sample),
             sum(len(x.get("trades", [])) for x in sample), book_txt, updated))


if __name__ == "__main__":
    main()
