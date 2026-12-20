# Exp 19: forced-choice pairwise judging without the 0..5 ceiling (start 2026-12-14)

**Date:** 2026-12-14 (America/Los_Angeles). **Status:** partial, 4/7 judges complete (12-20-2026); see [RESULTS.md](RESULTS.md). `phi-4`, `Qwen3-14B`, `Qwen3.5-9B` running/queued on SNAP.

**Question:** When the judge must choose between gold and a defect (no ties possible), do open-weight judges that beat `CONST_train` on proper scores strictly prefer defective Lean formalizations or wrong math/code answers, and can human-agreement metrics tell apart judges whose forced-choice decisions differ?

**How:** 245 Lean pairs (Exp 10 probes, gold vs weakened/over-constrained/vacuous/missing-theorem/buggy) + 611 RewardBench pairs (math-prm, hep-python), both orders, 6 open-weight judges via vLLM on SNAP, `$0`. Analysis reuses Exp 18's human-side resampling.
