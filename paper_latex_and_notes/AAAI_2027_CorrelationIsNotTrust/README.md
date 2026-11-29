# AAAI-27 Paper: Correlation Is Not Trust (11-29-2026)

**Doc link:** <https://github.com/brando90/correlation-is-not-trust/blob/main/paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/README.md>

**TLDR:** Modular AAAI-27 LaTeX draft for `brando90/correlation-is-not-trust` (`00_main_aaai_2027.pdf` anonymized venue submission with `\supplementaryfalse`; `00_main_arxiv.pdf` preprint with authors and `\withsupplementary=1`).

Date: 11-29-2026
As of 11-29-2026 (aligned to `main` commit `f87cdef` and [`docs/STATE_OF_EVIDENCE.md`](../../docs/STATE_OF_EVIDENCE.md)).

## Title Candidates (Claim-Driven, Countervailing Wisdom + Discovery Archetype)

- **Primary (active in `00_main_aaai_2027.tex`):**
  `Correlation Is Not Trust: LLM Judges That Match Human Ratings Still Fail Axiomatic Properties`
- **Alternate A (Proper-Score Sharpened):**
  `Beyond Correlation and Proper Scores: Aligned LLM Judges Still Fail Axiomatic Trustworthiness`
- **Alternate B (Formal-Methods Specific):**
  `High Human Agreement Masks Formal Judge Failures: Axiomatic Auditing and Label-Free Certification for Code Verification`
- **Alternate C (Short Question Form, matching repo subtitle):**
  `Correlation Is Not Trust: Do AI Judges That Match Humans Still Fail Foundational Judge Properties?`

## Paper Archetype & Submission Summary

- **Archetype ([paper-archetypes.md](https://github.com/brando90/agents-config/blob/main/writing/ml_research/paper-archetypes.md)):** Primary = **Countervailing Wisdom** (challenging correlation-only and proper-score-only judge validation); Secondary = **Discovery** + **Problem Solving** (`RUBRIC_I` mechanism + label-free `ATI` certification).
- **TL;DR (237 chars):** LLM judges matching human correlation or beating human LORO on strictly proper RPS still violate theorem-weakening, stability, and bug axioms; we diagnose statement-rubric blindness and evaluate label-free ATI certification.
- **Keywords:** `LLM-as-a-judge`, `trustworthy evaluation`, `axiomatic invariance`, `strictly proper scoring rules`, `ranked probability score`, `formal code verification`
- **Authors (preprint/arXiv build only; anonymous in `00_main_aaai_2027.pdf`):** Brando Miranda, Sanmi Koyejo (Stanford University). Confirm final author roster with Brando Miranda and Sanmi Koyejo before submission.

## Build Targets & Dual PDF Policy (Trigger Rule 89)

```bash
make -C paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust all body-only
```

- `00_main_aaai_2027.pdf` — Anonymized double-blind venue edition (`\usepackage[submission]{aaai2027}`, `\supplementaryfalse`: main body + references + core appendices `A` and `B`).
- `00_main_arxiv.pdf` — Author-named arXiv preprint (`\usepackage[preprint]{aaai2027}`, `\withsupplementary=1`: adds post-appendix Section `C` Supplementary Figures and Extended Evidence with zero unguarded cross-references from the venue PDF).
- `_build/00_main_aaai_2027_body_only.pdf` — Verification-only build omitting appendices (`\withoutappendices=1`).

## Sentence-Line Verification

Every prose sub-file (`1-abstract.tex` through `10-supplementary.tex`) enforces one sentence per line for direct source diffing and review:

```bash
python3 ~/agents-config/scripts/latex_sentence_lines.py --check \
  paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/[1-9]*.tex \
  paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/10-supplementary.tex
```
