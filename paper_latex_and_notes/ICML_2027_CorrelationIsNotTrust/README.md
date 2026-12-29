# ICML-27 Paper: Correlation Is Not Trust (updated 12-29-2026)

**TLDR:** ICML-27 LaTeX build of "Correlation Is Not Trust". On 12-20-2026 the manuscript moved from AAAI-27 to ICML format (target: ICML 2027 main conference or position track). The AAAI-27 folder is kept unchanged for history.

- `00_main_icml_2027_submission.pdf`: anonymous ICML-27 submission (review line numbers, "Under review" notice). The main text, AI disclosure, and Impact Statement fit strictly within eight pages; the full PDF has 34 pages (References on pp. 8--9, Appendix A starting p. 10).
- `00_main_icml_2027_preprint.pdf`: named preprint (Brando Miranda, Sanmi Koyejo; "Preprint" notice, 34 pages), for SDR and arXiv.
- Section files `1-abstract.tex` ... `10-supplementary.tex` are shared by both builds; `\RepoBenchmark` and `\CertBenchmark` are anonymized only in the submission build.
- Style: `icml2027.sty` / `icml2027.bst` (ICML 2027 style package).

```bash
bash build.sh
```

As of 12-25-2026, [matched_replay.zip](matched_replay.zip) reproduces the score analyses of Experiments 34 through 36. Install its requirements in Python 3.11 and run `bash replay.sh` inside the extracted folder. It excludes private prompts and does not rerun model inference. See the [independent reviews and remaining limitations](../../experiments/35_tie_breaking_transfer_on_lean_start_25Dec2026/review/ICML_READINESS.md).

The 12-26-2026 [fresh numerical replay](fresh_replay.zip) covers experiments 37 through 43, including the four-category sensitivity analysis and the interleaved follow-up. See the [earlier review](../../experiments/37_fresh_human_preferences_start_25Dec2026/review/ICML_READINESS.md). It reruns the preference and selection analyses, verifies the historical choice costs and reconstructs the abstention audit and label intervention. Only aggregates are available for the private Lean ensemble fits. Extract and run `bash replay.sh` with the included requirements installed.

The 12-29-2026 [choice replay](choice_replay.zip) includes all numeric inputs (with account-profile columns stripped for double-blind anonymity), analysis scripts, and independent `L-BFGS-B` / dual-optimizer point-estimate checks for Experiments 44–56 (extending Exps 44–52 with Exps 53–56: five-family unseen HelpSteer2, Chatbot Arena 140k Bradley-Terry Elo reversals, objective RewardBench, production CoT judging across open-weight and two frontier labs, and the controlled same-weights decoding/reasoning ablation). Run `bash replay.sh` in the extracted directory. The package includes no private probes, human response text, account labels, or identity information. See the [new comparisons](9b-readout.tex) and [review of the earlier draft](../../experiments/48_transfer_to_dialogues_start_26Dec2026/review/ICML_READINESS.md).
