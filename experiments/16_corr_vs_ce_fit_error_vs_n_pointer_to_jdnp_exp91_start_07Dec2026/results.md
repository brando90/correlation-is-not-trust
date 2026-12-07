# Experiment 16 results (12-07-2026): pointer to Exp 91

Full write-up: https://github.com/brando90/judges-dont-need-psychometrics-or-corr/tree/main/experiments/91_fit_sample_complexity_known_truth_toy_derivation_n_curves_ce_vs_pearson_start_07Dec2026/results.md. Run by Claude Code (`claude-sonnet-5-5`) on CPU, no judge model, $0; result review by Claude Opus 5.5 via the Claude Vals CLI (the preferred Vals Codex `gpt-6.2-astra` ultra lane was unavailable).

Lead metrics are excess nRPS, excess CE and TVD; Pearson and Spearman are secondary.
- **Toy matches the closed form.** S1 (truth inside the class), CE-fit, N = 4096: measured / (a/N) = 0.97 (CE), 1.00 (nRPS); TVD x sqrt(N) / 1.3778 = 0.99. Fitted b (c = 0, N >= 512): CE 0.908 [0.878, 0.941], nRPS 0.920 [0.880, 0.962], TVD 0.470 [0.450, 0.491].
- **Raw correlation-fit has no N-law:** excess nRPS 0.050 at N = 4096 (about 383x the CE-fit's 0.00013) while its Pearson with the truth is 0.9991 and Spearman 1.0000.
- **Pearson-then-calibrate** keeps a floor when the score is not sufficient (S2: 4-bin 18x and logit 14x the CE-fit at N = 4096) but beats CE-fit in S3 (mean-sufficient truth outside the CE class): 0.00025 vs 0.00172 at N = 4096.
- **Pre-registered verdicts:** H1, H2 (under the amended text; see the audit trail in Exp 91), H3, H5, H6 met; H4 not met (not evaluable); H8 (exploratory) met.
- **Dollars (Exp 41 assumptions):** S1 target nRPS 0.001: CE-fit about 445 ratings ($22 crowd, $2,224 expert, 0.07 researcher-months).

Figures (grid on): `figures/fig_S{1,2,3}_error_vs_N.png`. Derivation: `derivation/derivation91.pdf` (6 pages).
