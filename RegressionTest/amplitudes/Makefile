# (C) 2023: Hans Georg Schaathun <georg@schaathun.net> 

# Amplitude regression test (issue #257): the generators
# (CosmoSim.Roulettes for PM and SIS, CosmoSim.Roulettes.sie for
# SIE, CosmoSim.Roulettes.fastsie for the fast SIE) must reproduce
# the committed baselines byte for byte, after sorting (below).
#
# Low orders only (issue #257), so that the test runs quickly:
# pm/sis at order 25 and SIE at order 5.  The whole test takes a
# few minutes, dominated by the slow SIE generator (order 5 runs
# about three minutes); the pm/sis and fastsie runs take seconds.
# High-order comparisons belong to the ad hoc cross-check in
# Test/amplitudes (issue #258).
#
# The comparison is a plain diff (issue #257): amplitude files
# change rarely, even in syntax, so a byte-exact test is both fast
# and absolute.  In the rare event that a generator's syntax
# changes within algebraic equivalence, the discrepancy is
# reviewed manually - Test/amplitudes compares algebraically with
# ampcompare, including against the published release tables - and
# the baseline is updated.
#
# The baselines are sorted copies: the slow SIE table is the
# published v3.3.0 fifth-order table (the current generator
# reproduces it byte for byte); pm25/sis25 are the published
# v3.4.0 tables truncated to m <= 25 (the current generators
# reproduce them byte for byte); sie05f is the output of the
# current fastsie (no published fastsie table exists at order 5).
# There is deliberately no rule to (re)create a baseline: a
# missing or outdated baseline must fail the test, not regenerate
# itself.  To update after a legitimate change: run the generator,
# sort its output, review, and commit.

# The python interpreter is the shared testing environment selected
# by bin/env.sh (see Validation/README.md).  Make
# runs recipes with $0 set to the shell itself, where env.sh's
# rootdir detection cannot work, so the root is computed here and
# passed on - env.sh keeps a rootdir that is already set.

rootdir := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)
export rootdir

all: sie05sie.status sie05fastsie.status sis25.status pm25.status

%.new: %.txt
	sort $< > $@
pm%.txt:
	echo $*
	. ../../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes --output $@ --lens PM $* 
sis%.txt:
	echo $*
	. ../../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes --output $@ --lens SIS $* 
sie%fastsie.txt:
	. ../../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes.fastsie --output $@ $* 
sie%sie.txt:
	. ../../bin/env.sh >/dev/null && $$PYTHON -m CosmoSim.Roulettes.sie --output $@ --lens SIE $* 
# The status rules compare the sorted generated table with the
# baseline byte for byte (issue #257): amplitude files change
# rarely, even in syntax, so plain diff is fast and absolute.
%.status: %.new %.baseline
	( diff -q $^ && echo Regression test succeeds || echo Amplitudes discrepancy ) > $@

clean:
	rm -f *.txt *.new *.status

alltests: all
