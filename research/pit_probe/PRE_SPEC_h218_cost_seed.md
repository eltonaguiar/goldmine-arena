# PRE-SPEC (sealed before running): H218 at 10 bps across bootstrap seeds

Non-trial diagnostic, 2026-12-27. Context: at 10 bps per side H218 still passes all four gates but its gate (b) CI lower is +0.0007 (p 0.049) on seed 20261226; at 5 bps 11 of 11 seeds passed (PRE_SPEC_seed_robustness). Question: is the 10 bps PASS robust across seeds or a lucky draw?

## Spec

- Reuse research/h218/run_seed_robustness.py's method exactly: execute copies of h218.py with SEED, B, BPL substituted and output redirected; the originals are never touched (sha256 checked before and after).
- Runs: seeds [20261226] + 1..10, B = 4000, BPL = 500 (the same set as the sealed seed-robustness read), with FEE = 0.001 (10 bps/side) instead of 0.0005.
- Output: research/pit_probe/h218_cost_seed_out/, summary research/pit_probe/h218_cost_seed_summary.json.
- Verdict rule (fixed): count seeds passing all four gates. ROBUST if >= 9 of 11, MARGINAL if 5-8, FRAGILE if < 5. Also report the min and max gate (b) CI lower across seeds.

Diagnostic only: no trial number, no change to H218's verdict.
