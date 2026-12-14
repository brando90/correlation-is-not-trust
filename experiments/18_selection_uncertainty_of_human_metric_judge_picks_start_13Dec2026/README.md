# Exp 18: selection uncertainty of human-metric judge picks (start 2026-12-13)

**Date:** 2026-12-13 (America/Los_Angeles). **Status:** pre-registered ([PREREG.md](PREREG.md)); results in `RESULTS.md` when run.

**Question:** Exp 17 held the correlation and proper-score judge picks fixed. If the human-rating side is resampled, how often does each human metric pick each judge, and what Lean-grounded eval-decision loss does selecting by that metric cost, compared with a property audit?

**How:** CPU-only on SNAP skampere1 (private human ratings read in place, never committed). 2000 paired task-cluster bootstrap draws over human-study train tasks, held-out tasks and Lean decision tasks; seed `20261128`. Reuses Exp 07 and Exp 17 code. `$0`.
