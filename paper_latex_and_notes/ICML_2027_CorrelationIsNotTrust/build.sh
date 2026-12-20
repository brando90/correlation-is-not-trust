#!/bin/bash
# Build the ICML-27 anonymous submission and the named preprint. Prints errors, undefined references, overfull boxes and page counts.
cd "$(dirname "$0")"
for f in 00_main_icml_2027_submission 00_main_icml_2027_preprint; do
  pdflatex -interaction=nonstopmode -halt-on-error "$f.tex" >"$f.build.log" 2>&1
  bibtex "$f" >/dev/null 2>&1
  pdflatex -interaction=nonstopmode -halt-on-error "$f.tex" >"$f.build.log" 2>&1
  pdflatex -interaction=nonstopmode -halt-on-error "$f.tex" >"$f.build.log" 2>&1
  echo "== $f"
  grep -n -e "^!" -e "undefined" -e "Undefined" -e "Overfull" "$f.build.log" | head -20
  pdfinfo "$f.pdf" | grep Pages
done
