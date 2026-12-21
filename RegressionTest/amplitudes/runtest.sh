#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg+professor@schaathun.net>

"""
Regression test for roulettes amplitude generators.

Validates the s CosmoSim.Roulettes module, with scripts
+ CosmoSim.Roulettes for PM and SIS
+ CosmoSim.Roulettes.sie for SIE (legacy)
+ CosmoSim.Roulettes.fastsie for SIE (current)

The generator output is required to match the baseline byte
for byte.  Accidental regression is presumed to be extremely
rare, and can be handled manually.

Algebraic equivalence testing is provided under Test/amplitudes.

This is the single entry point for all use of the test.
Usage:  sh runtest.sh [stem ...]
        (default: all four checks)

For each check <stem>: the verdict is written to <stem>.status
("Regression test succeeds" or "Amplitudes discrepancy"), the
sorted generated table is kept as <stem>.new for inspection,
and any difference is shown on stdout.  The script exits
non-zero if any check fails.
"""

cd `dirname $0` || exit 1
. ../../bin/env.sh

# Byte-exact comparison requires a machine-independent sort order:
# collation varies with the locale (the pm/sis baselines order
# differently under a UTF-8 locale than under the C locale), and
# cibuildwheel's manylinux containers and Git Bash run under C
# while other runners do not.  The baselines are sorted in the C
# locale, and so is everything here.
export LC_ALL=C

result=0

# check <stem> <generator> [generator args ...]
# Generates <stem>.txt with the generator, sorts it into
# <stem>.new, and compares it byte for byte with <stem>.baseline.
check () {
   stem=$1 ; shift
   base=$stem.baseline
   rm -f $stem.txt $stem.new
   if test ! -r $base
   then
      echo "$stem: MISSING BASELINE $base" >&2
      echo Amplitudes discrepancy > $stem.status
      result=1
   elif "$@" --output $stem.txt && sort $stem.txt > $stem.new \
        && diff -q $stem.new $base
   then
      echo Regression test succeeds > $stem.status
   else
      echo Amplitudes discrepancy > $stem.status
      test -r $stem.new && diff $stem.new $base
      result=1
   fi
   cat $stem.status
}

# The four checks; $PYTHON comes from bin/env.sh.
run_pm25 () {
   check pm25 $PYTHON -m CosmoSim.Roulettes --lens PM 25
}
run_sis25 () {
   check sis25 $PYTHON -m CosmoSim.Roulettes --lens SIS 25
}
run_sie05fastsie () {
   check sie05fastsie $PYTHON -m CosmoSim.Roulettes.fastsie 5
}
run_sie05sie () {
   check sie05sie $PYTHON -m CosmoSim.Roulettes.sie --lens SIE 5
}

test $# -gt 0 || set -- pm25 sis25 sie05fastsie sie05sie
for stem
do
   case $stem in
   pm25)          run_pm25 ;;
   sis25)         run_sis25 ;;
   sie05fastsie)  run_sie05fastsie ;;
   sie05sie)      run_sie05sie ;;
   *) echo "runtest.sh: unknown check $stem" >&2 ; result=1 ;;
   esac
done

test $result -eq 0 || echo "Amplitudes regression test FAILED" >&2
exit $result
