# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Symbolic generation of the roulette amplitude tables for the SIE
# lens.  Revamped (December 2026) to use the current
# CosmoSim.Roulettes module; the v3.0-era scripts
# (CosmoSimPy/sieamplitudes.py and CosmoSimPy/sieorig.py) live on
# there:
#
#   chris$(N)  - the legacy SIE pipeline,
#                `python -m CosmoSim.Roulettes.sie --lens SIE`
#                (successor of sieamplitudes.py)
#   bd$(N)     - the fast SIE pipeline of 2026,
#                `python -m CosmoSim.Roulettes.fastsie`
#                (filling the slot of the v3.0 sieorig.py; requires
#                scipy, declared as a package dependency for this
#                purpose)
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
# symbolic machinery.
#
# Requirements: sympy and scipy (in the build venv) and pdflatex.

N ?= 3
NPROC ?= 8

rootdir := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../../..)
PYTHON := $(shell test -x $(rootdir)/.venv/test/bin/python3 \
                && echo $(rootdir)/.venv/test/bin/python3 || echo python3)
export PYTHONPATH := $(rootdir)/src

all: chris$(N).txt bd$(N).txt chris$(N).pdf bd$(N).pdf

chris$(N).raw:
	$(PYTHON) -m CosmoSim.Roulettes.sie $(N) $(NPROC) --lens SIE --output $@

bd$(N).raw:
	$(PYTHON) -m CosmoSim.Roulettes.fastsie $(N) $(NPROC) --output $@

chris$(N).tex:
	$(PYTHON) -m CosmoSim.Roulettes.sie $(N) $(NPROC) --lens SIE --tex $@

bd$(N).tex:
	$(PYTHON) -m CosmoSim.Roulettes.fastsie $(N) $(NPROC) --tex $@

%.txt: %.raw
	sort $< > $@

%.pdf: %.tex
	pdflatex $<

clean:
	rm -f *.raw *.txt *.tex *.pdf *.aux *.log
