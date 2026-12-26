# Qwen completion plan for Experiment 22B (12-26-2026)

As of 12-26-2026, before resuming inference. The [preregistration](PREREG.md) remains unchanged. The 196 historical ratings per judge are known. This run asks whether the entailment rubric also distinguishes the missing renamings and stays stable when the batch order changes. A single completed judge cannot resolve the registered multi-judge hypothesis.

## Inputs and scope

The original plan omitted the reversed batches and both renamings. The [completion builder](scripts/complete_part_b.py) adds 45 reversed presentations in their nine original batches and 38 renamings across 17 task-disjoint batches. The latter arrangement was reconstructed after the omission was known. All 26 are previously unattempted batch IDs. The 83 judgments complete the 279-key manifest for this judge only. The historical and new CSVs remain separate. Validate exact item, task, level, batch, slot and probe identities before combining them for analysis. Use the same registered thresholds. With missing cells, retain partial coverage and withhold any completeness claim.

The original SHA-256-verified probes stayed on skampere1. The owner-only preparation step produced a private missing-prompt plan with digest b36bc3e2d551b9857fc0a05269cdb8ec6ca1a0a66360a52b29655b2b33bb2a0e. The Qwen/Qwen3.6-27B snapshot is 1cda14dd71a3f47115850eb790f416f165da1cb5. Verify file hashes on shared storage before serving. Keep raw requests, responses and attempt journals off Git. Only the eight-column per-item export belongs in results.

## Serving change

The original vLLM 0.17.1 single-device setup on skampere1 is unavailable. Use local vLLM 0.30.0+cu129 with Transformers 5.20.2 and PyTorch 2.13.0+cu129 on mercury2. Use five idle RTX A4000 GPUs, pipeline stages with 13, 14, 14, 13 and 10 layers, bfloat16, 49,152 context, eager execution, 2,048-token prefill chunks, prefix caching off, one sequence at a time. Check devices twice 30 seconds apart. Recheck any revised placement. No extra spend. This respects the local SNAP vLLM specification but a new serving version, batching, GPU arithmetic and seeds can change outputs. Reversed comparisons with historical judgments conflate order with these execution differences. Do not interpret a new contrast as the isolated effect of reversing order.

Use the same rubric and sampling function, temperature 0.6, top-p 0.95, thinking disabled and 4,096 output tokens. In the standalone missing plan, the original seed formula gives 20261223 + 10 times the zero-based batch index + attempt number (1 through 3). Numerical seed values can recur across different historical prompts. Reserve each attempt durably before sending, never reissue a success or reset exhausted attempts, and stop after three hours. Log the device and server exit. Report any launch change here.

## Startup correction (12-26-2026)

The first server start stopped before inference. The operating system denied inspection of the child process's open files. The revised launcher uses a private Unix socket, checks the server PID and owner through Linux peer credentials before sending any bytes, and still requires API authentication. The loopback URL in the frozen request builder now serves only as an internal handle for the Unix transport. The GPU placement was devices 4 through 8. The request plan and attempt accounting remain unchanged.

The second startup reached the vLLM engine but its internal RPC path exceeded the Linux socket limit. Use the same short, owner-only temporary directory for internal sockets. Again zero inference attempts were reserved.

## Completed 12-26-2026 at 13:09 CST

The third launch executed 26/26 new batches, all on their first attempt. The 52 journal entries comprise 26 reservations and 26 accepted responses. The launcher exited successfully. The eight-column export matched the final server receipt, SHA-256 `dce783c018fc94a58ebc5af177dc908a3c11a6c1c2e96cd8d2236d1dcefdb1e2`. Converting CRLF to LF for Git gave `f40c51dd7d31c60a3eca1aed6a8a6e80b6e35cde3370070bef58173456e32ff6`. No scores or IDs changed. The [replay](results/part_b_completion_12-26-2026.json) checks the counts and all task intervals against a second implementation. See [results](results.md).

## Historical source verification (12-26-2026)

For the exact nine source files checked by the completed launcher, use [the pre-guard snapshot](https://github.com/brando90/correlation-is-not-trust/commit/b317d2d04f1be9f4033bf4e8dc77fc8f36f2e087). We checked each blob in this revision against the launcher's original SHA-256 list. A later change to the Experiment 10 output-location check also protects a source archive without Git metadata. That file now differs from the frozen byte sequence. Leave the original launch pins and completed attempt journals intact. Numerical reproduction uses the saved scores and `scripts/status22b.py` without any model calls.
