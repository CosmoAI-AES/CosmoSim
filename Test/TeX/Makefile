# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Symbolic generation of the roulette amplitude tables for the SIS
# lens.  Revamped (December 2026) to use the current
# CosmoSim.Roulettes module; the v3.0-era scripts
# (CosmoSimPy/amplitudes.py and CosmoSimPy/sieamplitudes.py) live on
# there:
#
#   sis$(N)    - the generic generator,
#                `python -m CosmoSim.Roulettes --lens SIS`
#                (successor of amplitudes.py)
#   chris$(N)  - the legacy SIE pipeline restricted to the SIS lens,
#                `python -m CosmoSim.Roulettes.sie --lens SIS`
#                (successor of sieamplitudes.py)
#
# For each generator two outputs are produced at order N (default 3,
# as in the legacy test; override with `make N=8`):
#
#   *.txt   - the sorted `m:s:alpha:beta` table, the format read by
#             the Amplitudes class (sorted from the *.raw output of
#             the generator)
#   *.pdf   - a LaTeX table of the same formulas (from *.tex)
#
# The two generators derive the same coefficients through independent
# code paths, so agreement between the tables is a cross-check of the
# symbolic machinery.  The fastsie generator has no SIS mode; it is
# exercised by SIE/Makefile.
#
# Requirements: sympy (in the build venv) and pdflatex.

N ?= 2
NPROC ?= 8

rootdir := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)
PYTHON := $(shell test -x $(rootdir)/.venv/test/bin/python3 \
                && echo $(rootdir)/.venv/test/bin/python3 || echo python3)
export PYTHONPATH := $(rootdir)/src

all: sis$(N).txt chris$(N).txt sis$(N).pdf chris$(N).pdf

sis$(N).raw:
	$(PYTHON) -m CosmoSim.Roulettes $(N) $(NPROC) --lens SIS --output $@

chris$(N).raw:
	$(PYTHON) -m CosmoSim.Roulettes.sie $(N) $(NPROC) --lens SIS --output $@

sis$(N).tex:
	$(PYTHON) -m CosmoSim.Roulettes $(N) $(NPROC) --lens SIS --tex $@

chris$(N).tex:
	$(PYTHON) -m CosmoSim.Roulettes.sie $(N) $(NPROC) --lens SIS --tex $@

sie%.tex:
	$(PYTHON) -m CosmoSim.Roulettes.sie $* $(NPROC) --tex $@
fastsie%.tex:
	$(PYTHON) -m CosmoSim.Roulettes.fastsie $* $(NPROC) --tex $@

%.txt: %.raw
	sort $< > $@

%.pdf: %.tex
	pdflatex $<

clean:
	rm -f *.raw *.txt *.tex *.pdf *.aux *.log
