# Forecasts and generated choices on the same responses (12-26-2026)

The [protocol](PREREG.md) tests whether rating quality beyond a length baseline coexists with changes to generated choices. See the [results](RESULTS.md). Keep the original [Experiment 44](../44_multifamily_replication_start_26Dec2026/README.md) blind input outside Git. Use the frozen local model in `qwen/` beside `blind.jsonl` and run `python3 /path/to/scripts/collect52.py` from there. Use `CHECK_ONLY=1` for tokenizer checks.

## Numerical checks (12-26-2026)

Run from this experiment directory with NumPy and SciPy. The replay uses scripts and numeric inputs from Experiments 37, 44 and 50. Python 3.11 was used for the local tests.

```bash
python3 scripts/analyze52.py
python3 scripts/verify52.py --out results/verification52.json
python3 scripts/crosscheck52.py
python3 -m pytest -q scripts/test_*.py
```

The independent verifier fits ordered cut points via positive gaps with L-BFGS-B in place of the original SLSQP implementation. The algorithms use the same objective. Before unsealing, we allowed an absolute difference of 0.000002 on the primary rating gains and interval endpoints, and 1e−12 on generated choices. We require identical verdicts. For the figure run `python3 scripts/plot52.py` with Matplotlib. The figure uses the two studies' separate simultaneous intervals.

The [release checksums](CHECKSUMS_12-26-2026.sha256) cover the numerical journal, metadata, replay summaries, figure, anonymous supplement, both PDFs and technical report at [revision 8dd7fa2](https://github.com/brando90/correlation-is-not-trust/commit/8dd7fa21a9aa4d3c3f1c21ebf97af97be1f5303a). From the repository root at that revision, run `shasum -a 256 -c experiments/52_joint_forecast_and_generation_start_26Dec2026/CHECKSUMS_12-26-2026.sha256` with the checksum file from this update. These are byte checks for the published files. Rebuilding a PDF can change its metadata.
