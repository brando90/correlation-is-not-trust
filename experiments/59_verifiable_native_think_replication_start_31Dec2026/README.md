# Experiment 59 — Verifiable-arm native-thinking replication (12-31-2026)

As of 12-31-2026. **WIP — blocked on authorized metadata and matched provenance.** This experiment tests whether native thinking leaves less excess label switching on objectively verifiable tasks than on preference tasks under the same judge conditions. This probes whether correctness gains predict invariance.

[Preregistration](PREREG.md) · [Receipt audit and fixture results](RESULTS.md)

## Run the offline checks

Run from the repository root with Python 3.9 or later. The fixture tests use only the standard library and local Git objects.

```sh
exp=experiments/59_verifiable_native_think_replication_start_31Dec2026
python3 -B -m unittest discover -s "$exp/tests" -v
python3 -B "$exp/scripts/preflight.py"
```

The second command reports the dated inventory and exits `2` while metadata is missing. With the coordinator's authorized metadata export available, run this command from the same shell. It prints a JSON audit with a metadata digest and emits the selected IDs only when the cohort and power gates both pass. Exit `0` means both offline gates passed, `2` means blocked, and `1` means malformed or unavailable input. The coordinator verifies the export and matched runtime provenance before any scoring.

```sh
python3 -B "$exp/scripts/preflight.py" --metadata "$EXP59_METADATA"
```

## Metadata export contract

Supply a UTF-8 comma-separated file from the authorized local copy of RewardBench `filtered`. Give one row per ID in the union of the Experiment 54 verifiable frame and the two prior panels, **911 rows**. Preserve the dataset ID (`rb_<integer>`) and exact subset. Supply metadata only in this column order.

```csv
pair_id,subset,prompt_fingerprint,prompt_chars,chosen_chars,rejected_chars,distinct_responses,bare_input_tokens,native_input_tokens
```

- `prompt_fingerprint` is exactly `sha256(" ".join(unicodedata.normalize("NFKC", prompt).casefold().split()).encode("utf-8")).hexdigest()` for every row, including both prior panels. It groups equivalent formatting and case. Keep source text off the export.
- The three character counts are Python `len` on each separately stripped field with null treated as empty. `distinct_responses` is `1` if the two stripped responses differ and `0` otherwise. These fields allow the preflight to apply the original length predicate without reading the responses.
- For each regime, record the maximum input token count over the five registered layouts after rendering the exact Experiment 57 prompt with the matched Qwen chat template, including generation markers and any special tokens counted by the harness. Use the same resolved weights, tokenizer and chat template as the Experiment 58 receipt, with the relevant thinking flag. Use `0` for unavailable counts. This blocks a verifiable row from selection when context eligibility is unknown. The archived preference arm has no new calls, so its token counts may be zero.
- Before scoring, the coordinator records the local dataset revision, metadata digest, exact selected IDs, and the verified match to Experiment 58's weights and tokenizer/chat-template identity and runner settings. This repository provides the dated inventory and deterministic eligibility logic. The underlying representation and tokenizer identities require the authorized environment.
