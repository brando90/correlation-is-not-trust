# Experiment 28B effort comparison checks (12-26-2026)

As of 12-26-2026, the comparison remains pending. This change checks score exports offline. It makes no model calls and leaves the original protocol, runner and checkpoints untouched.

The public Experiment 10 manifest fixes the probe order. Its builder sorted by probe ID before writing the private file. The Experiment 28B runner retains 24 references, 57 weakened statements and 37 overconstrained statements. The 94 variants span 19 tasks. All 118 entries must be present at each effort, including five references without variants. The runner packs 29 batches of four and a final batch of two. The analyzer checks every exported field and rejects duplicates, unknown or misplaced probes, fractional scores and wrong effort labels. It reports the number of valid rows for each incomplete export and withholds its estimates. A missing export means zero available rows here. Remote progress may differ.

The historical comparisons are the hash-pinned Astra exports from Experiment 10 and Experiment 14 (first rotation), restricted to the same probes. Each uses GPT-6 Astra through the Codex command-line interface at medium effort. The analysis keeps the original tie-inclusive rule, strict comparisons, score drops and 2,000 paired task bootstrap draws with seed offsets from 202612282. Only the tie-inclusive weakening rate enters the registered high-effort threshold of 0.15. All four arms must be complete before applying the decision rule. The score exports alone cannot verify the private prompts, actual model, effort, attempts or payment route. Verify those from the original execution records before interpreting a completed run.

The historical estimates and 95% intervals match the previous analyzer. The original rubric tied or exceeded the reference on 36/57 weakened statements (0.632 [0.439, 0.807]) and 20/37 overconstrained statements (0.541 [0.368, 0.711]). The entailment rubric did so on 1/57 (0.018 [0.000, 0.053]) and 0/37, respectively. Strict errors were 0/57 and 0/37 in both arms. An all-zero bootstrap interval cannot establish zero population risk. Batch size and context differ across historical and new conditions, so these comparisons alone cannot isolate an effect of reasoning effort.

From the project root run `python3 -m pytest -q experiments/28_*/tests`. All low- and high-effort test scores are synthetic.

## Recovery on 12-26-2026

Verified the original 9,413,645-byte probe file against SHA-256 7953f3ee7b850a2565e4b168badd27572eccddeb22310b56fecc621f8b5b11b6. Restored the identical bytes at the registered location on the original host with owner-only access and verified again. No private text left the host. The pinned Stanford plan was at 86% weekly use against an 80% stop. We made no new calls. The recorded 20/30 low-effort batches and absent high-effort results cannot answer the question.
