# Rebuilding and verifying Experiment 31B inputs (12-26-2026)

As of 12-26-2026. This is an offline input check. No 31B judge LLM
predictions, statistical analyses or decisions are produced. The
[amendment](AMENDMENT_31B.md) changes only the JSON instructions for
natural pointwise batches. Keep it alongside the original [registration](PREREG.md).

## Reproduce

Use Python 3.10 or newer and the two local gzip files from
[NVIDIA HelpSteer2](https://huggingface.co/datasets/nvidia/HelpSteer2/tree/990b2711a36180dd19d9c94b8627844866f8982a)
(Wang et al., CC BY 4.0). Set `HS2_DIR` to the directory containing
`train.jsonl.gz` and `validation.jsonl.gz` with the exact Experiment 37
digests. From the experiment directory, use a fresh non-Git output path
whose parent directory already exists.

```sh
python3 -B scripts/test_build31b.py -v
python3 -B scripts/build31b.py --out "$HOME/cint-31b-inputs"
python3 -B scripts/build31b.py --verify "$HOME/cint-31b-inputs"
```

Without `HS2_DIR`, the data-dependent tests skip. The builder requires
either that variable or `--source`. It never downloads data or dispatches
requests. Verification reconstructs the entire plan and requires byte
equality. It rejects missing, extra or changed artifacts. Rebuilding at
an existing path fails to protect prior files.

The builder reuses only the named data-selection and formatting functions
from the pinned original scripts. The source reader uses local gzip files
and the builders write their intermediate files in an isolated temporary
directory. Both public manifests must match byte for byte. All row
metadata must match the published frontier CSVs in order, excluding
only known Opus omissions from the historical comparison. Those are
batches 005 and 027 in both natural pointwise orders and both pairwise
orders for `hs2val_0237_0236`. The builder restores all of them in the
plan. It never uses frontier predictions as labels.

| Block per model | Requests | Expected rows |
| --- | ---: | ---: |
| Experiment 27 | 120 | 600 |
| Experiment 30A | 200 | 200 |
| Experiment 31A pointwise | 88 | 348 |
| Experiment 31A pairwise | 174 | 174 |
| Total | 582 | 1,322 |

The three registered models share one copy of the inputs. The planned
total is 1,746 requests with 3,966 output rows across three models.
Keep the generated files outside Git. `requests.jsonl` contains
`key` and `prompt`. Only `prompt` is model input. The join key encodes
ordering and must stay hidden from the model. `index.jsonl` maps each
key to the block, SHA-256 of the UTF-8 prompt and exact expected row
metadata, including human labels. Keep this separate from model inputs.
`receipt.json` records the digests, model IDs, host, engine and planned
counts. The input and index digests are pinned in the builder.

## Original prerequisites

This check verifies reproducible text and membership. It cannot recover
the historical model-side tokenization or establish that a GPU or the
specified weights are available. Inference still requires the three
registered Qwen models with greedy local vLLM on SNAP skampere1. The
original registration leaves model revisions, prompt wrappers, output
parsing, failure handling and some selection details unspecified. Record
those choices before inference. Preserve both repeated originals as
separate calls. No substitute model or host is covered by this check.
The collection and analysis require separate validation. Keep the 31A rubric discrepancy visible in any
five-judge comparison.

## Update (12-26-2026)

The [serving checks](SERVING_31B.md) verified the input plans at all three pinned revisions without inference. The [analysis implementation](ANALYSIS_31B.md) now requires the matching seals. The machine lacked a sustained free GPU at launch. No new model outputs were collected.
