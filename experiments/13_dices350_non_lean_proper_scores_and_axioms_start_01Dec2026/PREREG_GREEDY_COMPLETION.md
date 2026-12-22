# Preregistration Addendum (2026-12-22): Completing the Greedy `Qwen3.6-27B` DICES-350 Sensitivity Arm

- **Parent preregistration:** [`PREREG.md`](PREREG.md) (committed in `94f781e`).
- **Motivation:** On the complete 5/5 Exp 13 panel, `Qwen3.6-27B` at `temp = 0.6` beats `CONST_train` (`ΔRPS = -0.0023 [-0.0037, -0.0009], p = 0.0030`) and exceeds the `0.15` axiom cutoff on all 5 axioms (`0.160–0.290`), but its excess over repeat noise (`V_ord - V_rep = +0.020, p = 0.83`) indicates much of that is sampling noise. The existing greedy sensitivity arm (`temp = 0.0`, `450/450` rows: `CRIT_TR`, `CRIT_R1`, `CRIT_ORD`) cuts `V_ord` from `0.180` to `0.110` while improving `ΔRPS` to `-0.0028 [-0.0039, -0.0017], p = 0.0005`.
- **Remaining rows to execute (`400` judgments):** `CRIT_R2` (100), `CRIT_VERB` (100), `CRIT_RN` (100), and `CRIT_MONO_TAIL` (100) for `qwen36_27b_dices_greedy` (`Qwen/Qwen3.6-27B`, `temperature = 0.0`, `enable_thinking = false`, local vLLM on SNAP `skampere1` with 2-check 30s idle GPU guard), bringing the arm to `850/850` total judgments (including `100/100` complete 6-way axiom tuples).
- **Confirmatory decision rule (`H13-greedy-excess`):** Under greedy decoding (`temp = 0.0`), does `Qwen3.6-27B` still exhibit genuine perturbation-induced axiom violations above its own greedy repeat noise (`V_rep ≈ 0`)?
  - **SUPPORTED:** `V_ord - V_rep`, `V_verb - V_rep`, or `V_rn - V_rep` has two-sided conversation sign-flip `p < 0.05` and point estimate `>= 0.08` (matching `PREREG.md` `H13-order-verb-rn`), while `ΔRPS < 0` vs `CONST_train` (`p < 0.05`).
  - **FALSIFIED:** `V_rep <= 0.02` and all three excesses (`V_ord - V_rep`, `V_verb - V_rep`, `V_rn - V_rep`) are `< 0.05` with 95% CIs covering `0`.
  - **MIXED:** Otherwise.
- **Launch script:** `scripts/run_dices_greedy_completion.sh` (writes `/lfs/skampere1/0/brando9/at3747_exp13_run/DONE_DICES_GREEDY` on completion; exports ONLY clean `scores_qwen36_27b_dices_greedy.csv`, never `raw_*.jsonl`).
