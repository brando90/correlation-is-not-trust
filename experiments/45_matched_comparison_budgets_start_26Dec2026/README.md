# Are ties worth a comparison? (12-26-2026)

As of 12-26-2026. This replay tests whether a judge that predicts human ratings can allocate comparison calls better than random allocation when the alternative breaks score ties by length. It uses the same natural response pairs for four judge models and scores decisions against individual human preferences. See the [protocol](PREREG.md) and [results](RESULTS.md).

The public sources are NVIDIA [HelpSteer2 and HelpSteer2-Preference](https://huggingface.co/datasets/nvidia/HelpSteer2/tree/990b2711a36180dd19d9c94b8627844866f8982a), Wang et al., [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep the original compressed validation and preference files off Git. Set `HS2_DIR` to their directory. The analysis uses saved numeric predictions and makes no model calls.
