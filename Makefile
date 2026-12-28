.PHONY: all pdf html data verify clean

all:
	quarto render

pdf:
	quarto render --to pdf

html:
	quarto render --to html

data:
	python3 scripts/score_drivers.py
	python3 scripts/generate_figures.py
	python3 scripts/generate_catalog_chapters.py

verify:
	python3 scripts/verify_book.py

clean:
	rm -rf _book _freeze .quarto
