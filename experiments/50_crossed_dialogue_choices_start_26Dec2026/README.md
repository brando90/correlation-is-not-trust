# Crossed dialogue choices (12-26-2026)

We test whether the apparent advantage of a comparison rule survives alternative uses of two calls, label exchanges and free generation. See the [protocol](PREREG.md) and [results](RESULTS.md).

The source is Anthropic's [HH-RLHF](https://huggingface.co/datasets/Anthropic/hh-rlhf) (Bai et al., MIT license). From this directory use `python3 scripts/sample50.py /path/to/helpful-base/test.jsonl.gz /outside/repo`. Keep the blind text outside Git. Only the numerical assignment file and selection manifest belong in results.

To collect, keep the two experiment directories as siblings. Put the pinned local model snapshot under `qwen/` next to `blind.jsonl`, change to that directory, and use `CHECK_ONLY=1 python3 /path/to/scripts/collect50.py` before running the same command without `CHECK_ONLY`. See [the registered configuration](PREREG.md). The collector imports the frozen Experiment 48 request builder. Preserve the journal and configuration on any interruption.

For numerical replay from the experiment directory, run

```bash
python3 scripts/analyze50.py
python3 scripts/verify50.py --out results/verification50.json
python3 scripts/crosscheck50.py
python3 -m pytest -q scripts/test_crosscheck50.py
```

The independent verifier uses the same fixed sample, resampling seed and endpoint definitions. Agreement tests implementation consistency. Both analyses share the stored model outputs.
