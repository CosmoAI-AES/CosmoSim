# (C) 2026: Hans Georg Schaathun <georg+professor@schaathun.net>
# See README for usage

rootdir := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)
export rootdir

# Release reference tables (committed), see README.md
SIE05 := sie05-v3.3.0.txt
SIE10 := sie10-v3.4.0.txt

# Order-7 tables placed in this directory by the maintainer
SIE07    := sie07fastsie.txt
SIE07OLD := sie07sie.txt

all: sie05.status sie05old.status sie10.status sie07.status

# *** Generators (same invocations as RegressionTest/amplitudes) ***

# fastsie: order 5 in seconds, order 10 in tens of minutes
sie05.txt:
	. ../../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes.fastsie --output $@ 5
sie10.txt:
	. ../../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes.fastsie --output $@ 10

# The slow generator: order 5 in minutes, order 10 in hours
sie05old.txt:
	. ../../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes.sie --output $@ --lens SIE 5
sie10old.txt:
	. ../../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes.sie --output $@ --lens SIE 10

# *** Comparisons ***

sie05.status: sie05.txt $(SIE05)
	( . ../../bin/env.sh >/dev/null \
	    && $$PYTHON -m CosmoSim.Roulettes.ampcompare $^ \
	    && echo "SIE order 5: fastsie matches the v3.3.0 release table" \
	    || echo "SIE order 5: fastsie discrepancy vs the v3.3.0 release table" ) > $@

sie05old.status: sie05old.txt $(SIE05)
	( . ../../bin/env.sh >/dev/null \
	    && $$PYTHON -m CosmoSim.Roulettes.ampcompare $^ \
	    && echo "SIE order 5: sie matches the v3.3.0 release table" \
	    || echo "SIE order 5: sie discrepancy vs the v3.3.0 release table" ) > $@

sie10.status: sie10.txt $(SIE10)
	( . ../../bin/env.sh >/dev/null \
	    && $$PYTHON -m CosmoSim.Roulettes.ampcompare $^ \
	    && echo "SIE order 10: fastsie matches the v3.4.0 release table" \
	    || echo "SIE order 10: fastsie discrepancy vs the v3.4.0 release table" ) > $@

# The slow generator at order 10 takes hours; not part of `all`.
sie10old.status: sie10old.txt $(SIE10)
	( . ../../bin/env.sh >/dev/null \
	    && $$PYTHON -m CosmoSim.Roulettes.ampcompare $^ \
	    && echo "SIE order 10: sie matches the v3.4.0 release table" \
	    || echo "SIE order 10: sie discrepancy vs the v3.4.0 release table" ) > $@

sie07.status: $(SIE07) $(SIE07OLD)
	( . ../../bin/env.sh >/dev/null \
	    && $$PYTHON -m CosmoSim.Roulettes.ampcompare $(SIE07) $(SIE07OLD) \
	    && echo "SIE order 7: fastsie and sie amplitudes agree" \
	    || echo "SIE order 7: amplitudes discrepancy" ) > $@

status:
	cat *.status

clean:
	rm -f *.status

# Remove the generated tables too - the committed release
# references are named with the version they come from and survive.
distclean: clean
	rm -f sie05.txt sie05old.txt sie10.txt sie10old.txt

alltests: all
