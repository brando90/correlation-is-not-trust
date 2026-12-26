# Does Qwen choose the letter B or the last response? (12-25-2026)

As of 12-25-2026 23:34 CST. Follow-up chosen after Experiment 37 showed B in 364/400 comparisons and B in both orders for 164/200 prompts. We know those outcomes. This registered intervention on the same prompts adds no independent sample.

## Question and decision rule

The original layout confounds B with the second displayed response. Present B first and A second, keeping the user text, response content, positions and instructions fixed within each paired comparison. Measure the fraction selecting B in this new layout, averaged over the two orders per prompt. If the lower paired 95% endpoint exceeds 0.50, the B preference persists despite moving first. If the upper endpoint is below 0.50, the second displayed response is still preferred even though it is now A. Otherwise call the direction inconclusive. Also report the change in B share relative to the original layout. A mixed population of mechanisms remains possible. Do not claim that a specific token or architectural cause has been isolated.

## Frozen design

Use all 200 held-out prompts from 37 in both response orders. The public requests.json digest is 5575ad7465c6e83aca977eb8028ea030f2bc2a8aa7fa38a40b102ebccb1b6b95. The numeric 37 panel digest is 2641e14e411fd9ebd109a171eb528392c62ede9f7ae76dcb7ff3637682fec6f3. Keep the original string instructions (including A or B), enum order, decoding, model digest, user prompt and both answer positions. Swap just the response field names in JSON without moving the contents. Retain the order of calls in 37 after removing development and single-response requests. No score refit. Use 10,000 paired prompt bootstrap draws within the original 160 and 40 strata, seed 2026122542. Report marginal percentile intervals conditional on the sampled outputs.

## Secondary tests and cost

Count decisions that follow the same letter or the same displayed position when the labels swap. For each layout report both-order changes in chosen response, error versus aggregate human preference and the same tie policy using the frozen single-response scores. Also average the errors across both layouts, equivalent in expectation to one uniform random layout and order. Count calls for actual and expected policies. Compare tie resolution with score-only random tie breaking and with always comparing. Report always choosing by response length and using length only on score ties. Use half error for a tie. These are descriptive controls, without new claims of superiority. Identifying an effect of the new layout is conditional on no temporal drift between these non-interleaved calls.

Use the exact Experiment 37 Ollama 0.40.8 Qwen3.5 9B Q4_K_M harness and settings on the same Mac, one GPU, about 5 GB observed, roughly 25–70 minutes. Exactly 400 planned calls with one retry only on technical failure, 120 seconds per attempt, no tools or thinking, fresh context, 12 output tokens, stop at two hours or four consecutive failures. No extra charges. If any cells are missing show counts and best/worst bounds for the 400 B indicators. Do not declare the directional verdict on a reduced sample. No outcome inspection before the end.
