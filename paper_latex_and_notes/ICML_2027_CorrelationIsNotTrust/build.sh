#!/bin/bash
# Build both editions and fail on unresolved citations or references.
set -euo pipefail
cd "$(dirname "$0")"
for f in 00_main_icml_2027_submission 00_main_icml_2027_preprint; do
  echo "== $f"
  pdflatex -interaction=nonstopmode -halt-on-error "$f.tex" >"$f.build.log" 2>&1
  bibtex "$f" >>"$f.build.log" 2>&1
  for pass in 2 3; do
    pdflatex -interaction=nonstopmode -halt-on-error "$f.tex" >"$f.build.log" 2>&1
  done
  if grep -anE "^!|[Uu]ndefined|multiply defined" "$f.build.log"; then exit 1; fi
  grep -an "Overfull" "$f.build.log" || true
  pdfinfo "$f.pdf" | grep Pages
done
