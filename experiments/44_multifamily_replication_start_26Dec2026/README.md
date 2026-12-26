# Three families on fresh prompts (12-26-2026)

As of 12-26-2026. We test whether forecasting helpfulness ratings well protects against changing a chosen answer when we exchange its label. See the [protocol](PREREG.md) and [results](RESULTS.md).

The prompt pool and numeric labels derive from [NVIDIA HelpSteer2 and HelpSteer2-Preference](https://huggingface.co/datasets/nvidia/HelpSteer2/tree/990b2711a36180dd19d9c94b8627844866f8982a), Wang et al. (2024), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Set HS2_DIR to the directory containing the three files in the manifest. Run `python3 scripts/sample44.py /path/outside/repo` from this folder to reconstruct the blind inputs. Keep the text outside Git.

## Reproduce (12-26-2026)

From the repository root run `python3 experiments/44_*/scripts/analyze44.py` with NumPy and SciPy. The analysis pins the numerical labels and Experiment 37 calibration source. The separate comparison in Experiment 47 validates the collector hashes and checks the token digests. See [the numerical results](results/analysis44.json) for all estimates. For inference, put each verified public checkpoint in a directory named qwen, smol or phi in the external directory alongside blind.jsonl. Use Transformers 4.55.4, PyTorch 2.7.0+cu126 and Accelerate 1.10.1. From that directory invoke the absolute path to collect44.py with the tag twice, e.g. `python3 /path/to/collect44.py qwen qwen`, on a single visible GPU. CHECK_ONLY=1 verifies tokenizer and request counts without inference. Keep the generated text inputs off Git. Replays use the stored logits since numerical results can change across batching and hardware.

The 11:53 CST launch used unoccupied RTX A4000 GPUs 3, 5 and 7 on mercury2 for Qwen, SmolLM2 and Phi. The tasks all exited normally. Initial model loading is included in the elapsed seconds recorded in each metadata file. No provider spend.
