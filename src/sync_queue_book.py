"""Keep research/QUEUE.md's paper-book line in step with live.json.

live_book.py is the only writer of the paper book. QUEUE.md's header carries a
human-readable mirror of its counts ("closed trades at last review"). That line
was last written by hand and went stale the moment the first exit fired: on
2026-12-22 it still said 0 closed (opened 8, open 8) while live.json had
2 closed, 10 opened, 8 open, $53.51 realised. This script recomputes the line
from live.json and rewrites only that one line; it is a no-op when the text is
already right, so it can run on every refresh without churning the file.

verify_numbers.py checks the same line against live.json, so a stale header can
never ship again.

Usage: python3 sync_queue_book.py [--check]
  (no flag)  rewrite the line if needed
  --check     exit 1 if the line is out of date, write nothing
"""
import json
import os
import re
import sys
import tempfile
import datetime

QUEUE = os.path.join("research", "QUEUE.md")
LIVE = "live.json"
PREFIX = "- closed trades at last review: "
LINE_RE = re.compile(r"^- closed trades at last review:.*$", re.M)


def expected_line(live):
    c = live.get("counts", {})
    closed = int(c.get("closed", len(live.get("closed", []))))
    opened = int(c.get("opened_total", len(live.get("positions", [])) + closed))
    open_ = int(c.get("open", len(live.get("positions", []))))
    realized = float(c.get("realized", sum(x.get("realized", 0) for x in live.get("closed", []))))
    return (f"{PREFIX}**{closed}** (opened {opened}, open {open_}, closed {closed}, "
            f"realized ${realized:.2f})")


def current_line(text):
    m = LINE_RE.search(text)
    return m.group(0) if m else None


def main():
    check_only = "--check" in sys.argv[1:]
    if not os.path.exists(LIVE):
        print(f"sync_queue_book: {LIVE} missing, nothing to do")
        return 0
    if not os.path.exists(QUEUE):
        print(f"sync_queue_book: {QUEUE} missing, nothing to do")
        return 0
    live = json.load(open(LIVE))
    want = expected_line(live)
    text = open(QUEUE, encoding="utf-8").read()
    have = current_line(text)
    if have is None:
        print(f"sync_queue_book: no paper-book line found in {QUEUE}")
        return 2
    if have == want:
        print(f"sync_queue_book: up to date — {want[len(PREFIX):]}")
        return 0
    if check_only:
        print(f"sync_queue_book: STALE in {QUEUE}\n  have: {have}\n  want: {want}")
        return 1
    new_text = LINE_RE.sub(lambda _m: want, text, count=1)
    fd, tmp = tempfile.mkstemp(prefix=".QUEUE.", suffix=".tmp", dir=os.path.dirname(QUEUE))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(new_text)
        os.replace(tmp, QUEUE)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ")
    print(f"sync_queue_book: updated {QUEUE} at {stamp}\n  old: {have}\n  new: {want}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
