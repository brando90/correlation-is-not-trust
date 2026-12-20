SUB=00_main_icml_2027_submission
PRE=00_main_icml_2027_preprint
PDFLATEX?=pdflatex
BIBTEX?=bibtex

.PHONY: all submission preprint clean

all: submission preprint

submission:
	mkdir -p _build
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(SUB).tex
	cd _build && BSTINPUTS=..: BIBINPUTS=..: $(BIBTEX) $(SUB)
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(SUB).tex
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(SUB).tex
	cp _build/$(SUB).pdf .

preprint:
	mkdir -p _build
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(PRE).tex
	cd _build && BSTINPUTS=..: BIBINPUTS=..: $(BIBTEX) $(PRE)
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(PRE).tex
	$(PDFLATEX) -interaction=nonstopmode -halt-on-error -output-directory=_build $(PRE).tex
	cp _build/$(PRE).pdf .

clean:
	rm -rf _build
