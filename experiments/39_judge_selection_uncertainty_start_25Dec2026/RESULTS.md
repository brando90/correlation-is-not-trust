# The apparent penalty for selecting by choice error depends on the development set (12-25-2026)

**Status:** DONE. **Last updated:** 12-25-2026 23:35 CST.

In [Experiment 37](../37_fresh_human_preferences_start_25Dec2026/RESULTS.md), selecting the lower development choice error picked DeBERTa over Qwen by one expected mistake on 64 prompts. This cost 13.25 points [5.00, 21.50] in fixed-choice error on 200 test prompts. When we repeated both selection and evaluation, the paired interval included zero, **[0.00, 20.25] points** against each forecast-based selector. The registered comparison with Spearman is inconclusive.

[Protocol](PREREG.md) frozen in [5add693](https://github.com/brando90/correlation-is-not-trust/commit/5add6935d865c086ef1aaeb1d35ac49f66c42176) before opening predictions. [Numerical output](results/selection.json) uses the same Qwen3.5 9B Q4_K_M (Ollama) and OpenAssistant DeBERTa-v3-large-v2 (Transformers CPU) as Experiment 37. This is a sensitivity analysis on the same data.

| Phase | Status |
|---|---|
| Replicate original selections and errors | DONE |
| Resample within four development folds and two held-out strata | DONE |
| Refit 16,000 ordinal predictors in 2,000 joint draws | DONE |

| Development criterion | Original selection | Original test error | Qwen selected | Mean error over draws [95% percentile interval] |
|---|---|---:|---:|---|
| Highest Spearman correlation | Qwen | 33.25% | 1,956/2,000 | 33.51% [29.00%, 39.25%] |
| Lowest ranked probability score | Qwen | 33.25% | 1,954/2,000 | 33.51% [29.00%, 39.25%] |
| Lowest decision loss | DeBERTa | 46.50% | 818/2,000 | 41.10% [29.75%, 52.50%] |

The direct and Spearman selectors chose different judges in 1,144/2,000 draws. Direct selection had higher error in 1,141 draws, lower error in three and equal error in 856. Against RPS, the corresponding counts were 1,142 higher, six lower and 852 equal. The mean paired penalties were 7.59 points for both comparisons. The point mass at zero comes from shared winners. In 80/2,000 draws the two candidates tied on development preference loss. Array order resolved these ties in favor of Qwen (verified 12-26-2026). These frequencies describe resampling and are not posterior probabilities of a better rule.

Each development sample kept repeated prompts in their original fold. Test data played no role in choosing the judge. Bootstrap uncertainty is conditional on the two candidates, the fold assignment and the source mixture. Discrete selection close to a tie makes nominal interval coverage uncertain. Neither broad superiority of a forecast criterion nor a benefit of direct selection follows from these two models.

Run `python3 scripts/select39.py` then `python3 -m pytest -q scripts/test_select39.py` after generating the Experiment 37 numerical summary. No inference or extra charges.

**TLDR-end:** [correlation-is-not-trust: repeat judge selection] Selection by preference loss was unstable on the small development set. The paired interval includes zero.
