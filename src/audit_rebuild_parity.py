"""audit_rebuild_parity.py - prove the COPY of the scripts that gets published
reproduces the published numbers, and that the working copy and the publish copy
have not drifted apart.

Why this exists (2026-12-24). The repo (eltonaguiar/goldmine-arena) keeps the
pipeline scripts under src/, while the VM working copy keeps them at the repo
root AND under src/. Two copies of one script is one too many: on 2026-12-24 the
VM's root copies of simple.py, verify_numbers.py and live_section.py had been
edited (11:35-11:39Z) but the published src/ copies were still the previous
revision, so a clean checkout of the repo could not reproduce the published
pages. Running the PUBLISHED audit (src/verify_numbers.py from GitHub) against
the current artifacts failed 4 checks, including
"001 backtest: compounded trades reproduce published return (41.11% vs
published 38.17%)" - i.e. the repo's own audit could not reproduce the repo's
own published number.

Two checks, both hard:

  1. root/src drift - for every pipeline script, the root copy and the src/
     copy must be byte-identical. The publish step copies root -> src, so any
     difference means the repo would ship a script other than the one that ran.

  2. clean-checkout parity - rebuild the repo layout in a temp directory
     (scripts under src/, artifacts at the root and in data/, research/,
     samples/), run the AUDIT THAT WILL BE PUBLISHED (src/verify_numbers.py)
     there, and require it to pass with the same number of checks as the local
     audit. That is the "issue #5 clean-checkout rebuild" the repo commits
     e84a2f46 / 2fbbbf53 set out to fix, turned into an automated gate.

Exit code 0 = both checks pass. Exit code 1 = do not publish.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

# Scripts that make up the arena pipeline. The publish step copies the root
# copy into the repo's src/, so these pairs must never differ.
PIPELINE = [
    "arena.py", "gates.py", "dsr.py", "engine.py", "live_book.py", "live_section.py",
    "ledger.py", "build_index.py", "build_page.py", "build_validation.py",
    "build_detail_data.py", "build_repeat.py", "forensics.py", "verify_numbers.py",
    "validate.py", "cv_validate.py", "survivor.py", "pbo_stability.py",
    "cost_margin.py", "sync_queue_book.py", "simple.py", "mk_simple_page.py",
    "samples_live.py", "samples_top20.py", "refresh.sh",
    "sync_src.py", "audit_rebuild_parity.py",
]

# Artifacts the published audit reads. They are NOT committed to the repo (they
# are regenerated), so the parity run copies them from the working copy.
ARTIFACTS = [
    "live.json", "simple.json", "arena.json", "ledger.json",
    "index.html", "simple.html", "validation.html", "repeat.html",
    "portfolio.html", "portfolios.html", "prompts.html", "BLOCKERS.md",
]

FAILS: list[str] = []
CHECKS: list[tuple[str, bool, str]] = []


def ok(name: str, cond: bool, detail: str = "") -> None:
    CHECKS.append((name, bool(cond), detail))
    if not cond:
        FAILS.append(f"{name} :: {detail}")


def sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_drift() -> None:
    """1. root copy vs src/ copy must be byte-identical."""
    drift = []
    for name in PIPELINE:
        root_p, src_p = name, os.path.join("src", name)
        if not os.path.exists(root_p):
            continue                      # not present in this layout
        if not os.path.exists(src_p):
            drift.append(f"{name}: src/ copy missing")
            continue
        if sha(root_p) != sha(src_p):
            drift.append(f"{name}: root {sha(root_p)[:12]} != src {sha(src_p)[:12]}")
    ok("pipeline: root and src/ copies are byte-identical", not drift,
       "; ".join(drift) if drift else f"{len(PIPELINE)} scripts")


def build_layout(tmp: str) -> str:
    """Recreate the published repo layout in tmp/.

    The repo keeps the pipeline under src/ and the artifacts at the root and
    under data/, research/, samples/. This is exactly what the publish step
    produces, so running the audit here answers: does a clean checkout of the
    repo reproduce the published numbers?
    """
    src_dir = os.path.join(tmp, "src")
    os.makedirs(src_dir, exist_ok=True)
    for name in PIPELINE:
        if os.path.exists(name):
            shutil.copy2(name, os.path.join(src_dir, name))
    for name in ARTIFACTS:
        if os.path.exists(name):
            shutil.copy2(name, os.path.join(tmp, name))
    for sub, exts in (("data", (".json", ".csv")),
                      ("research", (".json", ".md")),
                      ("samples", (".json",))):
        d = os.path.join(tmp, sub)
        os.makedirs(d, exist_ok=True)
        if os.path.isdir(sub):
            for f in sorted(os.listdir(sub)):
                if f.endswith(exts):
                    shutil.copy2(os.path.join(sub, f), os.path.join(d, f))
    return tmp


def audit_check_count(text: str) -> int:
    m = re.search(r"PASS\s+(\d+)/(\d+) checks", text)
    if m:
        return int(m.group(1))
    m = re.search(r"FAIL\s+(\d+)/(\d+) checks", text)
    if m:
        return int(m.group(1))
    return -1


def published_audit_path(tmp: str) -> str | None:
    """Fetch the audit script that is actually PUBLISHED in the repo.

    The local src/ mirror can be ahead of GitHub (the publish step copies root ->
    src/ only when someone pushes). To test what a reader of the repo gets, the
    script has to come from the repo, not from the working copy.

    Fetched through the GitHub API (contents endpoint), NOT raw.githubusercontent:
    on 2026-12-24 raw.githubusercontent served a CACHED older revision for
    minutes after the push while the API already returned the new blob
    (raw 27,796 B vs API 30,322 B for the same path). A parity check must read
    what the repo holds, not what a CDN still has cached.
    """
    repo = os.environ.get("GOLDMINE_REPO", "eltonaguiar/goldmine-arena")
    ref = os.environ.get("GOLDMINE_REF", "main")
    dest = os.path.join(tmp, "published_verify_numbers.py")
    try:
        import base64
        import json as _json
        import urllib.request

        url = f"https://api.github.com/repos/{repo}/contents/src/verify_numbers.py?ref={ref}"
        req = urllib.request.Request(url, headers={
            "User-Agent": "goldmine-parity/1.0",
            "Accept": "application/vnd.github+json",
        })
        tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if tok:
            req.add_header("Authorization", f"Bearer {tok}")
        with urllib.request.urlopen(req, timeout=25) as r:
            doc = _json.loads(r.read().decode())
        data = base64.b64decode(doc["content"])
        with open(dest, "wb") as f:
            f.write(data)
        return dest
    except Exception as exc:  # offline / repo renamed -> report, don't pass silently
        print(f"parity: could not fetch the published audit ({exc})")
        return None


def check_parity() -> None:
    """2. the PUBLISHED audit must pass on the published layout."""
    local = subprocess.run([sys.executable, "verify_numbers.py"], capture_output=True, text=True)
    local_n = audit_check_count(local.stdout)
    with tempfile.TemporaryDirectory(prefix="goldmine-parity.") as tmp:
        build_layout(tmp)
        published = published_audit_path(tmp)
        if published is None:
            ok("parity: the PUBLISHED audit reproduces the published numbers", False,
               "could not fetch src/verify_numbers.py from the repo")
            ok("parity: published audit runs the same number of checks as the local audit",
               False, "no published audit available")
            return
        shutil.copy2(published, os.path.join(tmp, "src", "verify_numbers.py"))
        r = subprocess.run([sys.executable, os.path.join("src", "verify_numbers.py")],
                           cwd=tmp, capture_output=True, text=True)
        out = r.stdout + r.stderr
        pub_n = audit_check_count(out)
        fails = [l.strip() for l in out.splitlines() if l.strip().startswith("FAIL")]
        ok("parity: the PUBLISHED audit reproduces the published numbers",
           r.returncode == 0 and not fails,
           (fails[0] if fails else out.strip().splitlines()[-1]))
        ok("parity: published audit runs the same number of checks as the local audit",
           local_n > 0 and pub_n == local_n, f"local {local_n} vs published {pub_n}")
        if r.returncode != 0 or fails:
            with open("/tmp/goldmine_parity_fail.txt", "w") as f:
                f.write(out)


def main() -> int:
    check_drift()
    check_parity()
    print(f"{'PASS' if not FAILS else 'FAIL'}  {len(CHECKS)-len(FAILS)}/{len(CHECKS)} parity checks")
    for n, good, detail in CHECKS:
        mark = "ok  " if good else "FAIL"
        print(f"  {mark} {n}" + (f"  ({detail})" if detail else ""))
    if FAILS:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
