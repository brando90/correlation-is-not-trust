# Rater removal bounds (12-26-2026)

We test whether the apparent advantage of ratings over other votes survives possible overlap in who supplied them. [Registration](PREREG.md) · [Results](RESULTS.md).

Source material and derived labels from NVIDIA [HelpSteer2](https://huggingface.co/datasets/nvidia/HelpSteer2) and HelpSteer2-Preference, Wang et al. (2024), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Use the same release as Experiment 46 and the individual rating file described in the protocol.

## Reproduction (12-26-2026)

Run `python3 scripts/analyze51.py` with NumPy and SciPy to replay the matched analysis from the integer counts. To rebuild the counts, run `python3 scripts/build51.py --source /path/to/HS2` with train, validation, preference and disagreements files named as in the script. The individual rating file omits split names. Its exact prompt and answer were mapped back to a unique source split before the preference join. Of 23,652 individual-rating records, 21,362 had one matching split and 2,290 had none. This left no missing or ambiguous match in either panel. Supply that directory as `HS2_DIR` when running `python3 -m pytest -q scripts/test_analyze51.py` for the source test in addition to numerical checks.

To reproduce the paper's interval figure from the saved estimates, run `python3 scripts/plot51.py` with Matplotlib. The horizontal bar is the range under possible rater matches. The whiskers describe sampling uncertainty in its two endpoints and in the comparison with published ratings.
