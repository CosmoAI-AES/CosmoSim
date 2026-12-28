# (C) 2026: Hans Georg Schaathun <georg+sprofessor@schaathun.net>
# See README.md for usage.

rootdir := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)
export rootdir

SHELL := /bin/bash
.SHELLFLAGS := -o pipefail -c

PYTHON ?= python3
export PYTHONPATH := $(rootdir)/src

N ?= 7
NP ?= 4

# o7.txt is the frozen expression reference - the validated
# order-7 output of the retired fastsie generator (issue #287);
# the expression format can no longer be generated, so the
# equivalence filter compares against this committed file.
check: o$(N).txt o$(N).tbl
	$(PYTHON) $(rootdir)/Test/termtables/tablecheck.py o$(N).txt o$(N).tbl 20

o%.tbl:
	$(PYTHON) -m CosmoSim.Roulettes.sietables $* --output $@

clean:
	rm -f o*.tbl

.PHONY: check clean
