MAIN=00_main_aaai_2027
ARXIV=00_main_arxiv
BODY_ONLY=00_main_aaai_2027_body_only
PDFLATEX?=pdflatex
BIBTEX?=bibtex

.PHONY: all pdftex arxiv body-only submission clean

all: pdftex arxiv submission

pdftex:
	mkdir -p _build
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(MAIN).tex
	$(BIBTEX) _build/$(MAIN)
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(MAIN).tex
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(MAIN).tex
	cp _build/$(MAIN).pdf .

arxiv:
	mkdir -p _build
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(ARXIV).tex
	$(BIBTEX) _build/$(ARXIV)
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(ARXIV).tex
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(ARXIV).tex
	cp _build/$(ARXIV).pdf .

body-only:
	mkdir -p _build
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(BODY_ONLY).tex
	$(BIBTEX) _build/$(BODY_ONLY)
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(BODY_ONLY).tex
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(BODY_ONLY).tex

submission:
	mkdir -p _build
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -jobname=00_main_aaai_2027_submission_no_appendix -output-directory=_build $(BODY_ONLY).tex
	$(BIBTEX) _build/00_main_aaai_2027_submission_no_appendix
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -jobname=00_main_aaai_2027_submission_no_appendix -output-directory=_build $(BODY_ONLY).tex
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -jobname=00_main_aaai_2027_submission_no_appendix -output-directory=_build $(BODY_ONLY).tex
	cp _build/00_main_aaai_2027_submission_no_appendix.pdf .

clean:
	rm -rf _build
