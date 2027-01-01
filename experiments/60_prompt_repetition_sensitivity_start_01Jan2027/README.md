# Experiment 60 — Prompt repetition sensitivity (01-01-2027)

As of 01-01-2027. Fixing Experiment 58's observed contributions, every one-pair-per-prompt estimate exceeds three points. Removing the eight shared prompts allows values below three points, all positive. These are point estimates without a new confidence interval.

Run from the repository root with Python 3 and the pinned local Git history.

```sh
exp=experiments/60_prompt_repetition_sensitivity_start_01Jan2027
python3 -B "$exp/scripts/prompt_bounds.py" | diff -u "$exp/results/bounds_01-01-2027.json" -
python3 -B "$exp/scripts/prompt_bounds.py" --aggregate-only | diff -u "$exp/results/aggregate_bounds_01-01-2027.json" -
python3 -B -m unittest discover -s "$exp/tests" -v
```

The [registered analysis](PREREG.md) uses only the [aggregate receipt](results/exp58_receipt_01-01-2027.json). It reproduces the original [aggregate output](results/aggregate_bounds_01-01-2027.json). The default adds a [post-hoc replay](POSTHOC.md) of the public Experiment 58 layout, validity and winner-side columns. It checks the published accuracy and switch summaries and writes no identifying fields. [Combined output](results/bounds_01-01-2027.json) · [Results and proofs](RESULTS.md)

## Experiment 59 prerequisite

The dated Experiment 59 audit remains blocked pending the authorized 911-ID metadata export. With that export, the coordinator can run the existing offline preflight from the repository root. The prompt eligibility, quota, power and matched-provenance requirements still apply. [Export contract](../59_verifiable_native_think_replication_start_31Dec2026/README.md) · [Receipt audit](../59_verifiable_native_think_replication_start_31Dec2026/RESULTS.md)

```sh
python3 -B experiments/59_verifiable_native_think_replication_start_31Dec2026/scripts/preflight.py --metadata "$EXP59_METADATA"
```
