# PRE-SPEC (sealed before running): H218 cost sensitivity

Non-trial sensitivity read, 2026-12-27. Question: H218 (CRYPTO:xs-momentum-tilt-4) is the lab's only 4-of-4 gate PASS, measured at 5 bps/side. Crypto spot round-trip costs are closer to 10-20 bps. Do its gates survive higher costs?

## Spec

- Copy research/h218/h218.py unchanged except (i) FEE = 0.001 (10 bps) then 0.002 (20 bps) per side, and (ii) its results output redirected to research/pit_probe/h218_cost_<bps>_results.json. The original script and h218_results.json are NOT modified (verified by sha256 before and after).
- Same data, same rule, same seeds, same gates and bootstrap settings as the original.
- Reported: net SR / cum / MDD, each gate's pass flag and CI, verdict at each cost level.
- Verdict rule: H218 is called COST-ROBUST at N bps if all four gates still pass at N bps; otherwise COST-FRAGILE and the first failing gate is named.

Paper research only; the original H218 record and its prereg are untouched.
