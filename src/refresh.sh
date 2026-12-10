#!/bin/bash
# Rebuild the paper-money arena from fresh bars and mirror it to GitHub Pages.
set -uo pipefail
cd /home/cua/workspace/goldmine || exit 1
LOG=refresh.log
say(){ echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
say "=== refresh start ==="

# 1. age the price cache so engine.yahoo() refetches instead of using 6h-old bars
python3 - <<'PY'
import glob, os
for p in glob.glob("data/*.csv"):
    os.utime(p, (0, 0))
print("cache aged:", len(glob.glob("data/*.csv")), "files")
PY

# 2. rebuild arena -> arena.json, results.json, series.json
if ! python3 arena.py >>"$LOG" 2>&1; then say "arena.py FAILED"; exit 2; fi
say "arena.json $(python3 -c 'import json;a=json.load(open("arena.json"));print(a["counts"]["total"],"portfolios",a["generated_utc"])')"

# 3. refresh the paper book FIRST so the pages read today's marks, not last cycle's
if ! python3 live_book.py >>"$LOG" 2>&1; then say "live_book.py FAILED"; exit 3; fi
say "paper book $(python3 -c 'import json;c=json.load(open("live.json"))["counts"];print(c)')"

# 3b. rebuild the backtest round-trip ledger from the engine (never reused from disk)
if ! python3 ledger.py >>"$LOG" 2>&1; then say "ledger.py FAILED"; exit 4; fi

# 3c. rebuild pages
if ! python3 build_page.py >>"$LOG" 2>&1; then say "build_page.py FAILED"; exit 5; fi
if ! python3 simple.py >>"$LOG" 2>&1; then say "simple.py FAILED"; exit 6; fi
if ! python3 mk_simple_page.py >>"$LOG" 2>&1; then say "mk_simple_page.py FAILED"; exit 7; fi

# 3d. NUMBER AUDIT - every published figure recomputed from source. No pass, no publish.
if ! python3 verify_numbers.py >>"$LOG" 2>&1; then
  say "NUMBER AUDIT FAILED - not pushing. See verify_numbers.py output:"
  python3 verify_numbers.py 2>&1 | grep FAIL | head -20 | tee -a "$LOG"
  exit 8
fi
say "number audit $(python3 verify_numbers.py 2>&1 | head -1)"

# 4. same JS syntax gate the Pages build runs, so a bad build never reaches main
if ! python3 ci/js_lint.py index.html simple.html >>"$LOG" 2>&1; then say "js_lint FAILED - not pushing"; exit 6; fi

# 5. mirror
if ! python3 push_pages.py >>"$LOG" 2>&1; then say "push FAILED"; exit 7; fi
say "=== refresh done: $(grep -c . <<< "$(tail -2 $LOG)") ==="
