# Repo rules (as of 2026-11-29)

Project: correlation-is-not-trust (Paper title: *Correlation Is Not Trust: LLM Judges That Match Human Ratings Still Fail Axiomatic Properties*; original question: do AI judges that correlate highly with humans still fail trustworthy judge properties?). Read `README.md`, `docs/PROJECT_IDEA.md`, and `docs/STATE_OF_EVIDENCE.md` first.
Sibling repo, different question: `brando90/judges-dont-need-psychometrics-or-corr` is correlation vs. CE (which objective to train/select judges on). This repo is bad judge properties despite high correlation or strictly proper scoring superiority. Do not mix their experiments.

- Commit straight to `main`. No branches, no open PRs, no issues. Keep `main` current: pull before work, push when done, print the commit link.
- Keep `AGENTS.md` and `CLAUDE.md` byte-identical (`diff -u AGENTS.md CLAUDE.md` empty) and sync matching changes to `.cursor/rules/repo-rules.mdc`.
- Every experiment is a numbered folder `experiments/NN_<name>/` with `README.md`, `PREREG.md` (committed before any run), `scripts`, `results`, `RESULTS.md`. Start from `experiments/00_template/PREREG.md`. Index in `experiments/README.md`, newest first.
- Canonical evidence & manuscript layout (as of `2026-11-29`):
  - Single verified ledger of all experiment numbers, 95% CIs, and verdicts: `docs/STATE_OF_EVIDENCE.md`.
  - Modular AAAI-27 paper: `paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/` with dual builds (`00_main_aaai_2027.pdf` anonymized venue + `00_main_arxiv.pdf` preprint via `make all`); never commit `_build/` or LaTeX temp files.
  - Chronological Mega Tech Report: `paper_latex_and_notes/mega_tech_report/` (`mega_tech_report.pdf`, ordered by `git log --follow` first-landing date).
  - Slide deck deliverables: `slides/aaai27_phd_defense_style/` (`.pptx`, `.pdf`, `.txt`, `.sha256.json`) synced with the live Google Slides deck (`1s5kxKWdi0_FUkuVxSDAvWBG2ewaepplvvLGjMSdCGCs`).
- Date every note and doc (date in the title and at the top; `"as of"` date on updated parts).
- Reports: takeaway first, then simple tables. Name the harness and the model for every result. Give 95% intervals.
- Terms: say `"solver agent"`, `"solver LLM"`, `"judge agent"`, `"judge LLM"`. Say `"scientific thesis"` or `"written thesis"`, never `"thesis"` alone. One precise term per concept.
- Experiments run on Brando's own plans only (Vals and Stanford lanes first, then personal), no extra charges on any account, real experiments never through `agy`, never Llama 4.
- Never print or commit a key or token.
- matplotlib figures use grid lines (`ax.grid(True)` / `plt.grid(True)`).
