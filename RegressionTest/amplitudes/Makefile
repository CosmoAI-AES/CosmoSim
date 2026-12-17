# (C) 2023: Hans Georg Schaathun <georg@schaathun.net> 

# Amplitude regression test:  the legacy generators
# (CosmoSim.Roulettes for PM and SIS, CosmoSim.Roulettes.sie for
# SIE) must reproduce the amplitude tables published with CosmoSim.
# The baselines are committed sorted copies of the published tables:
# pm50 and sis50 from v3.4.0, sie05 from v3.3.0 (the last release
# shipping a fifth-order SIE table; its content is identical in
# v3.0-v3.3).

all: sie05.status sis50.status pm50.status

# The python interpreter is the shared testing environment selected
# by bin/env.sh (see Validation/README.md).  Make
# runs recipes with $0 set to the shell itself, where env.sh's
# rootdir detection cannot work, so the root is computed here and
# passed on - env.sh keeps a rootdir that is already set.

rootdir := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)
export rootdir

%.new: %.txt
	sort $< > $@
pm%.txt:
	echo $*
	. ../../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes --output $@ --lens PM $* 
sis%.txt:
	echo $*
	. ../../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes --output $@ --lens SIS $* 
sie%f.txt:
	. ../../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes.fastsie --output $@ $* 
sie%.txt:
	. ../../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes.sie --output $@ --lens SIE $* 
%.status: %.new %.baseline
	( diff $^ && echo Regression test succeeds || echo Amplitudes discrepancy ) > $@

clean:
	rm -f 50.* *.txt *.new
	rm -f *.status

alltests: all
