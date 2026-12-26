# Experiment 49. Can a short answer prefix elicit a readable verdict? (12-26-2026)

As of 12-26-2026, after the failures in Experiment 47. We know the previous outcomes and chose Phi because only 251 of 1,600 primary calls yielded a single letter. This follow-up tests an interface modification on those same prompts. Keep 47 unchanged and never use these responses as substitutes.

## Hypothesis and falsifier

Prefilling the assistant turn with the exact string `Final answer:` improves the rate of parseable answers by at least 20 percentage points. Compute prefix minus original on matched cells 000 and 010. Support requires a two-sided 95% paired prompt percentile lower endpoint above .20. An upper endpoint below .20 contradicts the claim. Otherwise call it unresolved. Higher parseability need not imply improved judgment.

## Data and harness

Use all 200 test prompts from Experiment 44. Use the same pinned microsoft/Phi-3.5-mini-instruct, Transformers 4.55.4, bfloat16 on RTX A4000, greedy generation for up to 16 tokens, original user messages and generation settings of Experiment 47. Test only the original text order, the instruction naming A then B, and both field orders. Include a literal repeat of 000 in a separate forward pass. Append the tokenizer encoding of the prefix with add_special_tokens=False to the original unpadded sequence. Record both input hashes, check all originals against 47, and score generated tokens alone by the identical strict one-letter parser. Never reinterpret failed outputs.

## Metrics and baselines

Give marginal 95% intervals from 20,000 paired draws using default_rng(2026122650) with prompt indices in labels.csv order. Secondary outcomes are the original and new label and repeat switch rates, label minus repeat and expected error against numerical preferences. Count any missing endpoint as allowing the full [0,1] range for that decision or comparison. Use opposite endpoints for conservative differences. Retain every prompt. Include complete-case denominators. This assesses one prefix for one selected model. It cannot isolate an effect of first-token restriction or establish transfer across models.

## Cost estimate

600 calls, no extra spend. Stop at completion or two hours and no more than one retry per missing technical request. Withhold results for missing calls and do not inspect outcomes before completion.
