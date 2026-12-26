# Preparing a factual-review pilot (12-26-2026)

As of 12-26-2026. **Blank materials only.** This proposed pilot has no
registration or new human judgments. It does not complete the planned
Experiment 32C adjudication. The earlier group definitions, correctness
ratings, model decisions and existing preference analysis were known to
the designers. Neither a factual determination nor a model performance
estimate follows from preparing forms.

## Coordinator setup

Use Python 3.10 or newer. Set `HS2_DIR` to a private directory with
`validation.jsonl.gz` from the frozen source below. Run these commands
from the Experiment 38 directory. Use a new destination outside Git.

```sh
python3 -B scripts/blind38.py --source "$HS2_DIR" --out "$HOME/review-pilot"
python3 -B -m pytest -q scripts/test_blind38.py
```

The first build creates a private 32-byte random seed. Keyed SHA-256
determines ordering, assignment and case codes. The same seed and source
files regenerate identical packets. Preserve the seed, script version and
receipt securely. To reproduce the exact blank forms in a fresh directory,
run the following command.

```sh
python3 -B scripts/blind38.py --source "$HS2_DIR" --out "$HOME/rebuilt-pilot" \
  --seed-file "$HOME/review-pilot/organizer/seed.bin"
```

The organizer directory holds the seed, private case map and file digest
receipt. The map links each code to its original pair, group, original
higher-rated side and presentation. That side records historical orientation,
without presuming which response is factually better. Keep the entire
output tree outside Git. Do not expose the seed, organizer files, other
forms, provenance notes or earlier evaluations to reviewers during the
pilot. Keep any returned worksheets separate from blank materials. The
program neither sends invitations nor accepts completed forms.

## Proposed use and limits

Each form has two rounds of twelve comparisons. Round one contains twelve
distinct pairs. Round two mixes eight unseen pairs with four earlier
pairs. Each repeat has a new code and reversed answer order. The same
four cases repeat on both forms. Every case has opposite A/B orders
across forms, with positions shuffled independently subject to different
slots. Each round has three cases per historical group and higher-rated
side combination. Neither group nor earlier choices appear in the forms.

A reviewer would receive only the `packet.html` and blank `worksheet.csv`
for one assigned form and one round at a time. The HTML is static,
escapes all quoted text and contains the factual-review instructions.
A later round would follow a delay and separate recording of round one.
Prevent access to earlier responses and keep reviewers independent.
Freeze any recruitment, scheduling, evidence standards, missingness rules,
adjudication procedure and analysis plan before collecting data.

Readers may recognize repeated material or locate the public source.
The design cannot guarantee memory-free or fully blind assessment.
The four repeats per person give very low precision. They mix possible
effects of memory, answer order and elapsed time. The selected twenty
cases offer no representative estimate of population error. An
uncertain assessment must remain distinguishable from a factual tie.

## Source credit for the coordinator

The fixed input comes from [NVIDIA HelpSteer2](https://huggingface.co/datasets/nvidia/HelpSteer2/tree/990b2711a36180dd19d9c94b8627844866f8982a),
[Wang et al. (2024)](https://arxiv.org/abs/2406.08673),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The builder selects and reorders existing pairs, replaces identifying
codes, and formats the unchanged prompts and answers for display. It
checks the validation archive, the Experiment 31A manifest and the
[20 frozen Experiment 38 case IDs](results/frozen_ids.json) by SHA-256.
It reads no model outputs, preference reports or past human worksheets.
Keep source attribution separate from the factual-review instructions.
Plan attribution and the timing of any source disclosure before distribution.

## Construction check (12-26-2026)

Two builds from the same private seed yielded identical files. The receipt SHA-256 was `687852652a30364d9f41f7bb58978f838db1cf28ca517a41c5d4915cbe5fb9ed`. The blank packet, schedule and seed remain private. All 16 tests passed. No ratings were requested or received.
