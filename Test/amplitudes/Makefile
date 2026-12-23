# (C) 2026: Hans Georg Schaathun <georg+professor@schaathun.net>
# See README for usage

rootdir := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)
export rootdir

# ampcompare reports its verdict as the exit status; the recipes
# stream its output through tee, whose exit status would otherwise
# mask a failing comparison (a red comparison must be a red make).
# pipefail needs bash; the default /bin/sh has no such option.
SHELL := /bin/bash
.SHELLFLAGS := -o pipefail -c

REF := $(rootdir)/src/CosmoSim/sie10.txt

all: sie05-v3.3.0.symbolic.status sie07sie.symbolic.status sie07fastsie.numeric.status sie10-v3.4.0.numeric.status 

# *** Comparisons ***

%.symbolic.status: %.txt $(REF)
	( . ../../bin/env.sh >/dev/null \
	    && $$PYTHON -m CosmoSim.Roulettes.ampcompare --nproc 16 $^ | tee $@ )
%.numeric.status: %.txt $(REF)
	( . ../../bin/env.sh >/dev/null \
	    && $$PYTHON -m CosmoSim.Roulettes.ampcompare --nproc 16 --numeric-only $^ | tee $@ )

fastsie.status: sie07sie.txt sie07fastsie.txt
	( . ../../bin/env.sh >/dev/null \
	    && $$PYTHON -m CosmoSim.Roulettes.ampcompare --nproc 16 --numeric-only $^ | tee $@ )

# *** Plumbing and housekeeping ***

clean:
	rm -f *.status

alltests: all

%.txt: %.txt.gz
	zcat $< > $@
