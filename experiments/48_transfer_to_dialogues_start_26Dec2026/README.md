# Transfer to dialogue preferences (12-26-2026)

As of 12-26-2026. [Protocol](PREREG.md) · [Results](RESULTS.md). We test label instability and two decision rules against choices from another annotation project.

Source material and derived labels are from [Anthropic HH-RLHF](https://huggingface.co/datasets/Anthropic/hh-rlhf), Bai et al., MIT license. Download the pinned Helpful Base test file in the protocol. Run `python3 scripts/sample48.py /path/to/test.jsonl.gz /external/directory`. Keep the text outside Git.

## Reproduce (12-26-2026)

Use the software and checkpoints in [Experiment 44](../44_multifamily_replication_start_26Dec2026/README.md). From a separate external directory containing the dialogue inputs and model directories, run `python3 /path/to/collect48.py qwen qwen` then repeat for smol and phi. At 12:08 CST, these jobs used idle RTX A4000 GPUs 7, 8 and 9 respectively on mercury2. Training exposure and shared annotators are unknown. No provider spend.
