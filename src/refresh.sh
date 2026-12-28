#!/usr/bin/env bash
# Rebuild + verify the paper-trading arena, then report publish status.
# Numbers are only ever quoted from verify_numbers.py; nothing is pushed here
# because this VM has no git binary and no push credential.
#
# Relocatable (issue #5): the repo root is the folder holding index.html and
# data/ that encloses this script (so `bash src/refresh.sh` works in a fresh
# clone, not only in /home/cua/workspace/goldmine), and every step is looked up
# in the root first and then in src/ (the VM working copy keeps most scripts at
# the root; the GitHub repo keeps them under src/).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$HERE/index.html" ] && [ -d "$HERE/data" ]; then
  ROOT="$HERE"
else
  ROOT="$(cd "$HERE/.." && pwd)"
fi
ROOT="${GOLDMINE_ROOT:-$ROOT}"
cd "$ROOT" || exit 1
LOG=refresh.log

exec 9>/tmp/goldmine-refresh.lock
if ! flock -n 9; then
  echo "$(date -u +%FT%TZ) SKIP: another refresh already holds the lock"; exit 0
fi

# Resolve a step name to a path relative to ROOT: ROOT/<name> if present, else
# src/<name>. Keeps one refresh.sh working in both layouts.
script() {
  if [ -f "$ROOT/$1" ]; then echo "$1"
  elif [ -f "$ROOT/src/$1" ]; then echo "src/$1"
  else echo "$1"; fi
}

run() {
  local f
  f="$(script "$1")"
  echo "--- $(date -u +%FT%TZ) python3 $f"
  python3 "$f"
  local rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "FAILED: python3 $f exited $rc"
    echo "ABORT: stopped before the next step"
    return 1
  fi
  echo "ok: $f"
}

# A page builder failing must not hide the number audit: the audit is the gate
# that decides whether anything may be published. Record the degradation, keep
# going, and let the audit's own verdict stand.
run_optional() {
  local f
  f="$(script "$1")"
  echo "--- $(date -u +%FT%TZ) python3 $f (optional)"
  python3 "$f"
  local rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "DEGRADED: python3 $f exited $rc - page not rebuilt; continuing to the number audit"
    DEGRADED="$DEGRADED $f"
    return 0
  fi
  echo "ok: $f"
}

DEGRADED=""
pipeline() {
  echo "########## refresh $(date -u +%FT%TZ)"
  echo "--- age price cache so daily bars are refetched (engine.yahoo refetches past 6h)"
  find data -maxdepth 1 -name '*.csv' -exec touch -d '7 hours ago' {} + 2>/dev/null || true

  run arena.py
  run live_book.py
  run ledger.py
  # live.json changes on every run, and the synthesis paper-book row quotes it,
  # so resync that row here or check_synthesis_numbers.py fails within 2 hours.
  run_optional research/fx_bar_dates/sync_paper_book_row.py
  run_optional research/forward_paper_ledger.py
  # Mirror the paper book counts into the QUEUE.md header (checked again by
  # verify_numbers.py, so a stale header fails the audit instead of shipping).
  run sync_queue_book.py
  # Keep the src/ mirror identical to the root pipeline, so a clean checkout of
  # the published repo runs the same code that produced the pages.
  run sync_src.py
  # forensics.json must be recomputed before the page is rendered, or the
  # Forensics panel would quote a previous build's numbers.
  run_optional forensics.py
  # index.html is rendered by build_index.py from arena.json + live.json +
  # ledger.json (the artifacts that exist here) plus research/gates.json when
  # present. build_page.py is retired: its five inputs died with the old desktop
  # and its page was frozen at a roster the arena no longer contains.
  run build_index.py
  run simple.py
  run_optional mk_simple_page.py

  # Gate readings are recomputed from series_all.npz on every refresh so a stale
  # gates.json can never be quoted. Both steps run before the number audit so the
  # pages, samples and validation page built from gates.json are audited in the
  # same run.
  run_optional validate.py
  run_optional cv_validate.py
  # PBO block-count sensitivity for every family (reads series_all.npz and gates.json;
  # checked by verify_numbers.py so a stale pbo-stability.json fails the audit).
  run_optional pbo_stability.py
  # Break-even cost per side per config - the sharper form of gate 4. Also checked
  # against gates.json by verify_numbers.py.
  run_optional cost_margin.py
  # Survivorship sensitivity: rebuild any leave-one-out panel that is behind the
  # baseline, then regenerate research/survivorship.json + .md. Audited below.
  run_optional survivor_refresh.py
  # samples/arena_top20.json and samples/gates_summary.json are built from
  # arena.json + research/gates.json; refresh them after the gates are rewritten
  # so the published samples never lag the gate readings.
  run_optional samples_top20.py
  # validation.html is rebuilt from arena.json + research/gates.json (the old
  # page was a hand build from the retired 4,330-config roster).
  run_optional build_validation.py
  # data/index.json + data/dNNN.json (portfolio.html / portfolios.html) and
  # repeat.html were from the retired 4,330-config / 3,880-id roster too.
  run_optional build_detail_data.py
  run_optional build_repeat.py
  # samples/live.json + samples/ledger_sample.json + the "(current book: ...)"
  # line in BLOCKERS.md / prompts.html are refreshed from live.json / ledger.json.
  run_optional samples_live.py

  local vn
  vn="$(script verify_numbers.py)"
  echo "--- $(date -u +%FT%TZ) python3 $vn"
  if ! python3 "$vn"; then
    echo "FAILED: the number audit did not pass - nothing may be published"
    echo "ABORT: stopped at the number audit"
    return 1
  fi
  echo "NUMBER AUDIT: PASS"

  echo "--- JavaScript syntax check of the published pages"
  python3 - <<'PY'
import re,subprocess,tempfile,os,sys
bad=[]
for page in ["index.html","simple.html","portfolio.html","portfolios.html","validation.html","repeat.html","prompts.html"]:
    if not os.path.exists(page): continue
    html=open(page,encoding="utf-8",errors="replace").read()
    for i,m in enumerate(re.finditer(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S|re.I)):
        code=m.group(1)
        if not code.strip(): continue
        with tempfile.NamedTemporaryFile("w",suffix=".js",delete=False,encoding="utf-8") as f:
            f.write(code); p=f.name
        r=subprocess.run(["node","--check",p],capture_output=True,text=True)
        if r.returncode!=0:
            bad.append(f"{page} block {i}: {r.stderr.strip().splitlines()[:3]}")
        os.unlink(p)
print("JS LINT: PASS" if not bad else "JS LINT: FAIL\n"+"\n".join(bad))
sys.exit(1 if bad else 0)
PY
  if [ $? -ne 0 ]; then echo "ABORT: JavaScript syntax check failed"; return 1; fi

  if [ -n "$DEGRADED" ]; then
    echo "PAGES: NOT fully rebuilt - degraded steps:$DEGRADED (see DEGRADED lines above)"
  else
    echo "PAGES: rebuilt and verified"
  fi
  echo "--- $(date -u +%FT%TZ) python3 publish_pages.py (GitHub API publish; refuses unless the number audit passes)"
  if python3 publish_pages.py; then
    echo "PAGES: published via the GitHub API and verified by blob sha256"
  else
    echo "PUBLISH_FAILED: publish_pages.py exited non-zero - the public site keeps the last successful push"
  fi
  echo "########## done $(date -u +%FT%TZ)"
  return 0
}

rc=0
pipeline >> "$LOG" 2>&1 || rc=$?
tail -n 12 "$LOG"
exit "$rc"
