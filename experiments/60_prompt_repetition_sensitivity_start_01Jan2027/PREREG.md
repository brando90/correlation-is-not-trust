# Experiment 60 analysis plan — Prompt repetition sensitivity (01-01-2027)

As of 01-01-2027. Retrospective analysis plan for already published aggregates at `08ea7768cb71eb9e76bf50426abf0d0c64d2c2cb`.

## Question and estimand

Can the Experiment 58 native-thinking label-switch excess fall below the original 3-percentage-point bar when every distinct user prompt gets one retained preference pair? Can it do so when the prompts shared with Experiment 57 are also excluded?

Replay the conservative mean of the two fixed-order label-switch lower endpoints minus the identical-repeat upper endpoint per pair. Include every scheduled native call. Compute the sharp minimum and maximum of the resulting point estimate for 187 representatives, then for 179 after excluding eight shared prompts. Vary the unseen grouping, representative selection, shared-group membership and contribution allocation over the configurations compatible with the published endpoint and prompt counts.

## Data and comparison

Use the [Experiment 58 dated receipt](../58_larger_n_preference_native_think_excess_start_30Dec2026/results.md) and its aggregate summary only. The historical model was `Qwen/Qwen3-14B` in a stateless `vLLM 0.17.1` harness at temperature zero in `bfloat16`. Compare each range to zero and the historical 3-point threshold. If an attainable point lies at or below 3 points, the published counts cannot guarantee a point estimate above the bar for that estimand. The original pair-bootstrap intervals and H58 verdict remain the historical inference. The retrospective ranges carry no confidence level or hypothesis test.

Prove the deletion relaxation and the attainability of its endpoints. Exhaustively compare the formula with synthetic prompt partitions, shared-group choices and representative selections for small cohorts. Record unmeasured dependencies and the existing Experiment 59 gate.

## Cost

Zero new model calls and zero extra spend. The replay and tests use local Python standard-library computations.
