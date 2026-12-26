# Generated verdicts (12-26-2026)

As of 12-26-2026. This [preregistered test](PREREG.md) checks whether the way a system reads a judge's answer changes the measured label sensitivity. See [results](RESULTS.md). It reuses [Experiment 44's inputs and attribution](../44_multifamily_replication_start_26Dec2026/README.md).

## Reproduce (12-26-2026)

From the root run `python3 experiments/47_*/scripts/analyze47.py` with NumPy. For generation use the same external directory and environment as 44. Keep the two collectors in their original relative locations in the repository. From the external directory run `python3 /path/to/collect47.py qwen` for the Qwen checkpoint and repeat for smol and phi. The generated directory contains decisions and digests without completion strings. The 11:57 CST run used idle RTX A4000 GPUs 2, 4 and 6 on mercury2 for Qwen, SmolLM2 and Phi. No provider spend.
