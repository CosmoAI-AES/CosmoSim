#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg+professor@schaathun.net>
#
# Amplitude regression test (issues #257 and #258).
#
# The amplitude generators (CosmoSim.Roulettes for PM and SIS,
# CosmoSim.Roulettes.sie for the SIE, CosmoSim.Roulettes.fastsie
# for the fast SIE) must reproduce the committed baselines byte
# for byte, after sorting: amplitude files change rarely, even in
# syntax, so a byte-exact plain diff is both fast and absolute
# (issue #257 discussion).  In the rare event that a generator's
# syntax changes within algebraic equivalence, the discrepancy is
# reviewed manually - Test/amplitudes compares algebraically,
# including against the published release tables - and the
# baseline is updated.  There is deliberately no way to regenerate
# a baseline here: a missing or outdated baseline must fail the
# test, not heal itself.  To update a baseline after review: run
# the generator, sort its output, and commit it as <stem>.baseline.
#
# Low orders only (issue #257), so the test runs quickly: pm/sis
# at order 25 and SIE at order 5, a few minutes in total,
# dominated by the slow SIE generator.  High-order comparisons
# belong to the ad hoc cross-check in Test/amplitudes (issue
# #258).  The baselines assume the printing of sympy 1.14; the
# test environments pin sympy accordingly (requirements.txt and
# cibuildwheel's test-requires in pyproject.toml).
#
# For each check <stem>: the verdict is written to <stem>.status
# ("Regression test succeeds" or "Amplitudes discrepancy"), the
# sorted generated table is kept as <stem>.new for inspection,
# and any difference is shown on stdout.  The script exits
# non-zero if any check fails.
#
# This is the single entry point, used by hand, by the
# regressiontest.yml workflow, and by the cibuildwheel test
# driver (bin/cibw_test.py), on Linux, macOS, and Windows
# (Git Bash) alike.
#
# Usage:  sh runtest.sh [stem ...]
#         (default: all four checks)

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
