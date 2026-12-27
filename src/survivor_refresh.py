"""survivor_refresh.py - keep the survivorship leave-one-out panels in step with the baseline.

`survivor.py` compares the baseline arena (series_all.npz) with five leave-one-out
rebuilds (series_all_ex<SYM>.npz, written by
`GM_EXCLUDE=<SYM> GM_SUFFIX=_ex<SYM> python3 arena.py`). Those panels are NOT
written by arena.py's normal run, so they went stale: on 2026-12-27 the ex-symbol
panels still ended 2026-12-11 (EQUITY/ETF/COMMODITY) and 2026-12-13 (CRYPTO/FOREX)
while the baseline ended 2026-12-24/26, and research/survivorship.json had sat at
the 2026-12-13 build for 14 days.

This script checks each ex panel's last closed date per class against the baseline
and rebuilds only the ones that are behind, then runs survivor.py (which writes
research/survivorship.json and research/survivorship.md). refresh.sh runs it after
cost_margin.py; verify_numbers.py fails the audit if survivorship.json disagrees
with series_all.npz or if any ex panel is behind.
"""
from __future__ import annotations

import os
import subprocess
import sys

import numpy as np

from survivor import DROPS


def suffix(sym: str) -> str:
    return "_ex" + sym.replace("-", "").replace("=", "").replace(".", "")


def ends(path: str) -> dict[str, str]:
    z = np.load(path)
    return {k.split("__")[0]: str(z[k][-1]) for k in z.files if k.endswith("__dates")}


def main() -> int:
    if not os.path.exists("series_all.npz"):
        print("survivor_refresh: series_all.npz missing - nothing to do")
        return 0
    base = ends("series_all.npz")
    rebuilt, fresh, failed = [], [], []
    for sym in DROPS:
        suf = suffix(sym)
        path = "series_all%s.npz" % suf
        need = True
        if os.path.exists(path):
            try:
                need = ends(path) != base
            except Exception:
                need = True
        if not need:
            fresh.append(sym)
            continue
        env = dict(os.environ)
        env["GM_EXCLUDE"] = sym
        env["GM_SUFFIX"] = suf
        print(f"survivor_refresh: rebuilding {path} (GM_EXCLUDE={sym}) ...", flush=True)
        try:
            r = subprocess.run([sys.executable, "arena.py"], env=env,
                                capture_output=True, text=True, timeout=280)
        except subprocess.TimeoutExpired:
            print(f"survivor_refresh: {sym} rebuild timed out")
            failed.append(sym)
            continue
        if r.returncode != 0 or not os.path.exists(path):
            print(f"survivor_refresh: {sym} rebuild FAILED rc={r.returncode}")
            print((r.stdout or "")[-1500:])
            print((r.stderr or "")[-1500:], file=sys.stderr)
            failed.append(sym)
            continue
        rebuilt.append(sym)
    print(f"survivor_refresh: rebuilt {rebuilt or 'none'}; already current {fresh or 'none'}; failed {failed or 'none'}")
    if failed:
        return 1
    r = subprocess.run([sys.executable, "survivor.py"])
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
