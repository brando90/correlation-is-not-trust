# Proposed serving protocol for Experiment 31B (12-26-2026)

As of 12-26-2026. The [registration](PREREG.md) fixes the models, host,
benchmarks, greedy local vLLM and analysis goals. The
[amendment](AMENDMENT_31B.md) only adjusts JSON key counts and examples for
the natural pointwise batches. The remaining serving choices below are
prospective implementation decisions. No 31B model was loaded or scored
in developing this harness. The historical frontier findings were known.

## Proposed settings

| Judge LLM | Cached snapshot revision | Shards |
| --- | --- | ---: |
| Qwen/Qwen3.6-27B | `1cda14dd71a3f47115850eb790f416f165da1cb5` | 15 |
| Qwen/Qwen3-Coder-30B-A3B-Instruct | `b2cff646eb4bb1d68355c01b18ae02e7cf42d120` | 16 |
| Qwen/Qwen3-14B | `40c069824f4251a91eefaf281ebe4c544efd3e18` | 8 |

Use skampere1's cached snapshots and package versions vLLM 0.17.1, torch
2.10.0 and transformers 4.57.6. The 27B revision also appeared in the
22B recovery plan. Cache checks cover the revision path, resolved files
including Hugging Face blob links, tokenizer and configuration files,
index membership, shard counts, sizes and modification times. They do
not independently authenticate the weight bytes. A different stack or
model requires a documented change before use.

For the tokenizer-only `check`, set `CUDA_VISIBLE_DEVICES` to the empty string. For inference use one allocated GPU, bfloat16, one request at a time, no shared prefix
cache, no quantization or API service. Use a single user message containing
exactly the rebuilt prompt. Apply the snapshot's native chat template
with the assistant generation prompt. No caller-supplied system message,
history, answer labels, metadata, tools or constrained decoding. A native
default system prefix, if present, appears in the wrapper printed by
`check`. Follow Experiment 19's choice of `enable_thinking=False` for
3.6-27B and 14B and the native Coder template without that switch. The
tokenizer must preserve the user string. Feed those token IDs directly
to vLLM and verify the IDs returned with each completed request.

Use greedy decoding at temperature 0, top-p 1, one candidate, seed
20261225 and at most 512 output tokens per call, following the 32B
generation allowance. Use vLLM generation defaults for unspecified
settings. Require each input plus the full allowance to fit 16,384
tokens before loading weights. Never truncate. Each model has 582
requests, at most 297,984 generated tokens and 1,322 planned rows.
The two original presentations are separate forwards even when their
input IDs match. The serial order is the frozen builder order.

## Procedure

Follow [the input recovery instructions](RECOVERY_31B.md). Set
`INPUTS_31B` to that verified private input directory. Run tests from
the experiment directory using synthetic completions only.

```sh
python3 -B -m pytest -q scripts/test_run31b.py
```

On skampere1 use a single explicitly allocated, sufficiently free GPU in
`CUDA_VISIBLE_DEVICES`. Keep inputs and the sibling checkpoint directory
on private local storage with reliable SQLite and advisory locks. For
each registered model set `MODEL` to the full identifier above. Check all
three tokenizer plans before first inference and record each printed
plan and SHA-256 seal with the run notes. Inspect rendered wrappers and
token budgets. The command below checks inputs and tokenization only.

```sh
CUDA_VISIBLE_DEVICES="" python3 -B scripts/run31b.py check --inputs "$INPUTS_31B" --model "$MODEL"
```

Use the exact recorded `SEAL` for that model. The modes are alternatives.
`run` creates a new checkpoint. `resume` continues an interrupted run.
`report` reconstructs the export without loading a tokenizer or model.

```sh
python3 -B scripts/run31b.py run --inputs "$INPUTS_31B" --model "$MODEL" --seal "$SEAL"
python3 -B scripts/run31b.py resume --inputs "$INPUTS_31B" --model "$MODEL" --seal "$SEAL"
python3 -B scripts/run31b.py report --inputs "$INPUTS_31B" --model "$MODEL" --seal "$SEAL"
```

## Missingness and limits

Reserve each call durably before dispatch. One attempt only, including
technical failures. An engine error stops further dispatch. Resume skips
every reservation, including an interrupted call whose completion is
unknown. A malformed answer consumes its attempt and later calls proceed.
Protect the original checkpoint. Recreating it or copying inputs to start
another run would defeat the attempt bound.

Accept only a normal stop and one single-line JSON object after trimming
outer whitespace in the decoded completion. Pointwise outputs require
exactly the requested numbered keys with integer scores 0–4. Pairwise
outputs require exactly `{"choice":"A"}` or `{"choice":"B"}`, allowing
JSON whitespace. Reject duplicate keys, extraneous prose, reasoning,
fences, invalid values and partial batches. No score coercion, repair
or imputation. This parser is stricter than the historical frontier
parsers and may yield different missingness.

For each model the private sibling directory contains `plan.json`, the
raw journal `journal.sqlite`, `rows.jsonl` with all 1,322 planned rows in
order, and `status.json` with all missing or malformed call IDs, reasons,
row counts and the export digest. Invalid rows retain null predictions.
Only a complete export returns success in run, resume and report modes.
Keep raw files outside Git. A valid answer on a disputed 30A item denotes
the original orientation and does not certify that answer's correctness.

Synthetic tests verify the interface and accounting. The native templates,
tokenizer compatibility, installed vLLM API, memory fit and throughput
remain unverified on the target hardware. Stop and document any mismatch
before changing the protocol. These checks establish no new outcomes.
The five-judge selection analysis still needs its split construction,
tie rules and handling of historical frontier omissions specified before
analysis. The 31A rubric difference remains a limitation.

## Checks before inference (12-26-2026)

The tokenizer-only check now requires hidden GPUs. For the two-stage, deduplicated cache layout we additionally require an owner-matched final file in the shared blob tree, a valid revision-relative link through the model's blob directory, and an exact byte digest match to the first link's SHA-256. This additional check only covers files using this layout.

The native 27B template stripped trailing whitespace in all 582 prompts (580 lost one character, two lost two). Restore the frozen user string inside the verified native prefix and suffix only if the exact rendered content equals the original with trailing whitespace stripped. Reject any other modification. The other two checkpoints require exact preservation without this adjustment. This is a documented change to the native 27B formatting. No outcomes were inspected. See [analysis decisions](ANALYSIS_31B.md).

## Tokenizer checks (12-26-2026)

All three [CPU-only checks](results/31b_cpu.json) validated 582 requests with collector 125e7dc9. Qwen3.6 27B had 650,492 input tokens with maximum 3,306, Coder 30B had 632,653 with maximum 3,253, and Qwen3 14B had 634,981 with maximum 3,257. This establishes the input sizes and seals. It does not establish GPU availability or inference success. The first attempted Coder startup stopped before any calls because the tmux session resolved a different Python user directory.

The [analysis](scripts/analyze31b.py) requires the original plan seals in addition to the public input index in results/31b. Each completed or partial export must occupy a separate subdirectory with plan.json, rows.jsonl and status.json. Run `python3 -B scripts/analyze31b.py --root results/31b` after an export is available. With no exports it stops. With missing or malformed judgments the joint verdict remains withheld.

At 12:56 CST a second CPU-only test ran inside tmux using the system Python 3.12 executable and the same user-site packages as the shell. All three plans matched the original files byte for byte. The corrected startup checks both package versions and location. No request was consumed in the failed launch or either CPU test.

The corrected 13:00 CST startup passed the three CPU checks. Its GPU guard stopped on device 7 before model execution (exit 5). No call or attempt was recorded.

At 13:08 CST the device was free during the cluster survey but occupied when launch checks finished. The guard stopped the new attempt (exit 5) before starting the engine. No 31B judgments are available.
