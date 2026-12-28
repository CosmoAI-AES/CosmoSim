# (C) 2026: Hans Georg Schaathun <georg+sprofessor@schaathun.net>
#
# Symbolic generation of the roulette amplitude tables for the SIS
# lens.  Revamped (December 2026) to use the current
# CosmoSim.Roulettes module:
#
#   sis$(N)  - the generic generator,
#              `python -m CosmoSim.Roulettes --lens SIS`
#
# For each generator two outputs are produced at order N (default 3,
# override with `make N=8`):
#
#   *.txt   - the sorted `m:s:alpha:beta` table, the format read by
#             the Amplitudes class (sorted from the *.raw output of
#             the generator)
#   *.pdf   - a LaTeX table of the same formulas (from *.tex)
#
# The SIE generators (sie, fastsie) were retired in v3.6.0 (issue
# #287); the SIE TeX targets are gone with them - SIE amplitude
# data exists as term tables (sietables), which have no expression
# form to typeset.  The legacy `chris` cross-check (the sie
# generator restricted to SIS) is likewise gone; the pm/sis
# generators are regression-tested by RegressionTest/amplitudes.
#
# Requirements: sympy (in the build venv) and pdflatex.

N ?= 2
NPROC ?= 8

rootdir := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)
PYTHON := $(shell test -x $(rootdir)/.venv/test/bin/python3 \
                && echo $(rootdir)/.venv/test/bin/python3 || echo python3)
export PYTHONPATH := $(rootdir)/src

all: sis$(N).txt sis$(N).pdf

sis$(N).raw:
	$(PYTHON) -m CosmoSim.Roulettes $(N) $(NPROC) --lens SIS --output $@

sis$(N).tex:
	$(PYTHON) -m CosmoSim.Roulettes $(N) $(NPROC) --lens SIS --tex $@

%.txt: %.raw
	sort $< > $@

%.pdf: %.tex
	pdflatex $<

clean:
	rm -f *.raw *.txt *.tex *.pdf *.aux *.log
