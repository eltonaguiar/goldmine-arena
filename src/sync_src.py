"""sync_src.py - keep the VM's src/ mirror identical to the root pipeline.

The arena lives in two layouts at once: the working copy keeps the pipeline at
the repo root, and the published repo (eltonaguiar/goldmine-arena) keeps it
under src/. refresh.sh resolves each step as ROOT/<name> first and src/<name>
second, so src/ is the fallback that a clean checkout of the repo uses.

Two copies of one script is one too many. On 2026-12-24 the VM's src/ mirror
held eight pipeline scripts that the root did not even have copies of (gates.py,
validate.py, cv_validate.py, forensics.py, survivor.py, pbo_stability.py,
cost_margin.py, sync_queue_book.py) and three that were behind the root
revision. Any step whose root copy went missing would then have fallen back to
a stale or absent script, and the published repo would have shipped code that
was not the code that produced the pages.

This script copies the root pipeline into src/ (idempotent) and reports what
changed. --check reports drift and writes nothing (exit 1 on drift).
"""
from __future__ import annotations

import hashlib
import os
import shutil
import sys

PIPELINE = [
    "arena.py", "gates.py", "dsr.py", "engine.py", "live_book.py", "live_section.py",
    "ledger.py", "build_index.py", "build_page.py", "build_validation.py",
    "build_detail_data.py", "build_repeat.py", "forensics.py", "verify_numbers.py",
    "validate.py", "cv_validate.py", "survivor.py", "pbo_stability.py",
    "cost_margin.py", "sync_queue_book.py", "simple.py", "mk_simple_page.py",
    "samples_live.py", "samples_top20.py", "refresh.sh",
    "sync_src.py", "audit_rebuild_parity.py",
]


def sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    check_only = "--check" in sys.argv[1:]
    if not os.path.isdir("src"):
        print("sync_src: no src/ directory here, nothing to do")
        return 0
    changed, missing = [], []
    for name in PIPELINE:
        root_p = name
        src_p = os.path.join("src", name)
        if not os.path.exists(root_p):
            missing.append(name)
            continue
        if not os.path.exists(src_p) or sha(root_p) != sha(src_p):
            changed.append(name)
            if not check_only:
                shutil.copy2(root_p, src_p)
    for n in changed:
        print(f"sync_src: {'would update' if check_only else 'updated'} src/{n}")
    for n in missing:
        print(f"sync_src: no root copy of {n} (skipped)")
    if check_only:
        if changed:
            print(f"sync_src: DRIFT in {len(changed)} of {len(PIPELINE)} scripts: {', '.join(changed)}")
            return 1
        print(f"sync_src: src/ mirror is identical to root ({len(PIPELINE)} scripts)")
        return 0
    print(f"sync_src: src/ mirror up to date ({len(PIPELINE)} scripts, {len(changed)} updated)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
