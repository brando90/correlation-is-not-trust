# Reproduction checks (12-25-2026)

As of 12-25-2026 23:57 CST. 208 distinct tests through Experiment 42 passed across two machines. The final targeted run passed all 31 checks on Experiment 22 and Experiments 34 through 42. We counted a test only once even if it ran on multiple revisions or both machines. These checks assess the computations and saved files. They cannot validate a judgment or substitute for independent scientific review.

## Test accounting

Run each tracked experiment test module in a separate Python process to isolate same-named historical modules. Set HS2_DIR to the directory containing the pinned public annotations and limit numerical libraries to one thread. Test collection included 34 files. The first pass found 192 passes, three failures and seven skips. The follow-up runs below resolved every failure.

| Resolution | Original local result | Follow-up and added passes |
|---|---|---|
| Experiment 04 | One failed because an upstream table expanded | Recovered the exact 150 rows and verified the 211 additional keys separately. All four tests passed plus one new regression test. Two additional passes. |
| Experiment 08 | One skipped for a missing local ratings path | One passed on skampere1 after setting DEFAULT_ITEMS in the test process to the original file with the same SHA-256 pin. |
| Experiment 12 | One skipped for a missing harvest | One passed on skampere1. |
| Experiment 13 | Two skipped for the external DICES data | Two passed on skampere1, including the stubbed inference test. |
| Experiment 14 | Two skipped for private source inputs | Two passed on skampere1. |
| Experiment 15 | Two failed for a missing local ratings path | Two passed on skampere1 with unchanged tests. |
| Experiment 37 | One skipped during collection | Passed on the complete 200-prompt test set. The two additional vote and selection tests passed after collection. |

The command for each local module was `python3 -m pytest -q -rsfE PATH`. The second pass ran the exact eight checks requiring host-only files on a temporary copy of the affected folders at d8e5069. No labels were exported. The host also warned that two Matplotlib installations prevented loading Axes3D. No test or figure uses 3D plotting. Experiment 25 compiled with Lean 4.18.0. These are combined results, so a single invocation without the external files will still fail the two path-dependent tests in Experiment 15.

## Additional evidence

- Experiment 37 has a separate implementation of sampling and reconstruction from the public files. It verified all 1,056 request hashes, source splits, presentation order, exclusion of the earlier 287 prompts and their responses, and uniqueness of the new 264 prompts and 528 responses.
- Experiment 38 maps preference signs to original response strings before recomputing costs. It checks the missing preference and both groups of ten cases.
- Experiment 40 verified the private rating pin and all seven other inputs on skampere1. The exported aggregate SHA-256 matched the remote artifact. Reproduction of those fits requires access to the private labels.
- Experiment 41 verified all positions in each batch of five across three presentations and two judges. A separate implementation checked the conditional zeroes and the number of changes in the full output.
- Experiment 42 checked all 400 request pairs against the source and independently mapped labels to displayed positions. The original result and the swapped-order error both reproduced.
