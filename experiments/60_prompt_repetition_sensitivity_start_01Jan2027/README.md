# Experiment 60 — Prompt repetition sensitivity (01-01-2027)

As of 01-01-2027. Complete retrospective analysis. This experiment tests whether the evidence of a label-invariance failure in the Experiment 58 preference judge depends on how repeated user prompts are represented.

From the repository root, run with Python 3 and its standard library.

```sh
exp=experiments/60_prompt_repetition_sensitivity_start_01Jan2027
python3 -B "$exp/scripts/prompt_bounds.py"
python3 -B -m unittest discover -s "$exp/tests" -v
```

The script reads a dated aggregate transcription of the Experiment 58 receipt, derives missing-comparison counts and prints deterministic JSON. [Input receipt](results/exp58_receipt_01-01-2027.json) · [Expected output](results/bounds_01-01-2027.json) · [Results and proof](RESULTS.md)

## Experiment 59 prerequisite

The dated Experiment 59 audit remains blocked pending the authorized 911-ID metadata export. With that export, the coordinator can run the existing offline preflight from the repository root. The prompt eligibility, quota, power and matched-provenance requirements still apply. [Export contract](../59_verifiable_native_think_replication_start_31Dec2026/README.md) · [Receipt audit](../59_verifiable_native_think_replication_start_31Dec2026/RESULTS.md)

```sh
python3 -B experiments/59_verifiable_native_think_replication_start_31Dec2026/scripts/preflight.py --metadata "$EXP59_METADATA"
```
