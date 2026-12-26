# Predicting one person's preference from human ratings or other votes (12-26-2026)

As of 12-26-2026. This archival control for [Correlation Is Not Trust](../../README.md) asks whether ranking by human helpfulness ratings predicts an individual preference as well as asking other people to compare the same two answers. It tests a gap between annotation tasks, with no model judge involved.

[Preregistration](PREREG.md) · [Results](RESULTS.md) · [Post hoc sensitivity](SENSITIVITY.md)

Set `HS2_DIR` to a local directory containing `train.jsonl.gz`, `validation.jsonl.gz` and `preference.jsonl.gz` from [NVIDIA HelpSteer2](https://huggingface.co/datasets/nvidia/HelpSteer2/tree/990b2711a36180dd19d9c94b8627844866f8982a). The utility checks compressed file hashes. From this experiment directory run `python3 scripts/humans46.py`, `python3 scripts/sensitivity46.py` and `python3 -m pytest -q scripts/test_humans46.py`. Keep the downloaded response text and preference statements local.

The labels and vote counts are derived from NVIDIA HelpSteer2 and HelpSteer2-Preference, Wang et al. (2024), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We use previously collected judgments. No participant was recruited or contacted.
