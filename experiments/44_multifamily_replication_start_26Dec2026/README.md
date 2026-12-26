# Three families on fresh prompts (12-26-2026)

As of 12-26-2026. We test whether forecasting helpfulness ratings well protects against changing a chosen answer when we exchange its label. See the [protocol](PREREG.md) and [results](RESULTS.md).

The prompt pool and numeric labels derive from [NVIDIA HelpSteer2 and HelpSteer2-Preference](https://huggingface.co/datasets/nvidia/HelpSteer2/tree/990b2711a36180dd19d9c94b8627844866f8982a), Wang et al. (2024), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Set HS2_DIR to the directory containing the three files in the manifest. Run `python3 scripts/sample44.py /path/outside/repo` from this folder to reconstruct the blind inputs. Keep the text outside Git.
