# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
# See README.md for usage.

rootdir := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)
export rootdir

SHELL := /bin/bash
.SHELLFLAGS := -o pipefail -c

PYTHON ?= python3
export PYTHONPATH := $(rootdir)/src

N ?= 7
NP ?= 4

check: o$(N).txt o$(N).tbl
	$(PYTHON) $(rootdir)/Test/termtables/tablecheck.py o$(N).txt o$(N).tbl 20

o%.txt:
	$(PYTHON) -m CosmoSim.Roulettes.fastsie $* $(NP) --output $@

o%.tbl:
	$(PYTHON) -m CosmoSim.Roulettes.sietables $* --output $@

clean:
	rm -f o*.txt o*.tbl

.PHONY: check clean
