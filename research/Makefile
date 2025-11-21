# Makefile for Decomp Research Paper
# LaTeX compilation with IEEE format

PAPER = paper
LATEX = pdflatex
BIBTEX = bibtex

# Default target
all: $(PAPER).pdf

# Main compilation with bibliography
$(PAPER).pdf: $(PAPER).tex references.bib
	$(LATEX) $(PAPER)
	$(BIBTEX) $(PAPER)
	$(LATEX) $(PAPER)
	$(LATEX) $(PAPER)

# Quick compile without bibliography update
quick:
	$(LATEX) $(PAPER)

# Clean auxiliary files
clean:
	rm -f $(PAPER).aux $(PAPER).bbl $(PAPER).blg $(PAPER).log \
	      $(PAPER).out $(PAPER).toc $(PAPER).lof $(PAPER).lot \
	      $(PAPER).fls $(PAPER).fdb_latexmk $(PAPER).synctex.gz

# Clean everything including PDF
distclean: clean
	rm -f $(PAPER).pdf

# View PDF (Linux)
view: $(PAPER).pdf
	xdg-open $(PAPER).pdf &

# Continuous compilation (requires latexmk)
watch:
	latexmk -pdf -pvc $(PAPER)

# Word count (approximate)
wordcount:
	@detex $(PAPER).tex | wc -w

# Spell check
spell:
	aspell -t -c $(PAPER).tex

.PHONY: all quick clean distclean view watch wordcount spell
