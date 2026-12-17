# (C) 2023: Hans Georg Schaathun <georg@schaathun.net> 

all: sie05.status sis50.status pm50.status

sie05.new sis50.new:
sie05.baseline:
sis50.baseline:

# The python interpreter is the shared testing environment selected
# by RegressionTest/bin/env.sh (see Validation/README.md).  Make
# runs recipes with $0 set to the shell itself, where env.sh's
# rootdir detection cannot work, so the root is computed here and
# passed on - env.sh keeps a rootdir that is already set.

rootdir := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)
export rootdir

%.baseline: ../../src/CosmoSim/%.txt
	sort $< > $@
%.new: %.txt
	sort $< > $@
pm%.txt:
	echo $*
	. ../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes --output $@ --lens PM $* 
sis%.txt:
	echo $*
	. ../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes --output $@ --lens SIS $* 
sie%.txt:
	. ../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes.sie --output $@ --lens SIE $* 
%.status: %.new %.baseline
	( diff $^ && echo Regression test succeeds || echo Amplitudes discrepancy ) > $@

clean:
	rm -f 50.* *.txt *.new
	rm -f *.status

alltests: all
