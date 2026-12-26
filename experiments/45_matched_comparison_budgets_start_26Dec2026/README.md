# Are ties worth a comparison? (12-26-2026)

As of 12-26-2026. This replay tests whether a judge that predicts human ratings can allocate comparison calls better than random allocation when the alternative breaks score ties by length. It uses the same natural response pairs for four judge models and scores decisions against individual human preferences. See the [protocol](PREREG.md) and [results](RESULTS.md).

The public sources are NVIDIA [HelpSteer2 and HelpSteer2-Preference](https://huggingface.co/datasets/nvidia/HelpSteer2/tree/990b2711a36180dd19d9c94b8627844866f8982a), Wang et al., [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep the original compressed validation and preference files off Git. Set `HS2_DIR` to their directory. The analysis uses saved numeric predictions and makes no model calls.

## Replay as of 12-26-2026

From this directory, run `python3 scripts/replay45.py --verify` with NumPy to reproduce every estimate from [panel45.csv](results/panel45.csv). No source downloads are required for this step. Each row is one judge and one prompt. The suffixes `hi` and `lo` refer to higher and lower published correctness. Comparison columns name the first response shown and use 1 for choosing the lower-rated response, 0 for the higher. Zero total votes identifies the single missing preference pair. Votes and lengths repeat across judges.

For full reconstruction, place `validation.jsonl.gz` and `preference/preference.jsonl.gz` from the linked public release side by side under their basenames in `HS2_DIR`. Export that variable, run `python3 scripts/replay45.py`, then `python3 -m pytest -q scripts/test_replay45.py`. The script checks the public input hashes and reads the manifests and numeric judgments in Experiments 31, 32, 33 and 38. The registered run used NumPy 2.2.6.
