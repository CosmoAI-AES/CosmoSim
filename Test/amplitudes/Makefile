# (C) 2026: Hans Georg Schaathun <georg+professor@schaathun.net>
# See README for usage

rootdir := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)
export rootdir

REF := sie10-v3.4.0.txt

all: sie05-v3.3.0.status sie07sie.status sie07fastsie.status

# *** Generators (same invocations as RegressionTest/amplitudes) ***


# *** Comparisons ***

%.status: %.txt $(REF)
	( . ../../bin/env.sh >/dev/null \
	    && $$PYTHON -m CosmoSim.Roulettes.ampcompare $^ | tee $@ )

bonus.status: sie05-v3.3.0.txt sie07fastsie.txt
	( . ../../bin/env.sh >/dev/null \
	    && $$PYTHON -m CosmoSim.Roulettes.ampcompare $^ | tee $@ )

clean:
	rm -f *.status

# Remove the generated tables too - the committed release
# references are named with the version they come from and survive.
distclean: clean
	rm -f sie05.txt sie05old.txt sie10.txt sie10old.txt

alltests: all
