
SVG=lensmodel.svg points.svg relativeeta.svg software.svg lensmodel-portrait.svg
PDF=lensmodel.pdf points.pdf relativeeta.pdf software.pdf lensmodel-portrait.pdf

all: $(SVG)
pdf: $(PDF)

$(PDF):

install: $(SVG)
	cp $(SVG) ../../cosmoai-aes.github.io/docs/model

%.pdf: %.tex
	pdflatex $<

%.svg: %.pdf
	convert $< $@
	# inkscape --export-type=svg --pdf-poppler -l $<
