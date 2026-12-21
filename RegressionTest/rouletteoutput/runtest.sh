#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette output regression test (issues #185, #262, #265).
#
# The roulette amplitudes exported for the systems of sampled.csv
# (local.config) must match the committed baseline (baseline.config
# names it) within bin/csvcompare.py's row-scaled tolerance: a
# byte-exact comparison could only pass on the very build that
# generated the baseline (issue #185), and the highest-order
# amplitudes are cancellation-noise residuals whose low digits -
# and, near zero, even signs - are compiler-dependent (issue #262).
# The source exactly behind the lens is not in the set: the
# roulette series cannot be anchored for it, and the
# reference-point fallback of issue #263 lets the roulette path
# emit infinities instead of refusing, so it was removed when the
# comparison went portable (issue #265).
#
# The test drives the shared bin/makeimages.sh and
# bin/comparetest.sh (which read local.config and baseline.config);
# the comparison details - mismatching cells, worst row-scaled
# deviation - are printed on stdout.  The verdict is written to
# rouletteoutput.status and the script exits non-zero on failure.
#
# This is the single entry point, used by hand, by the
# regressiontest.yml workflow, and by the cibuildwheel test driver
# (bin/cibw_test.py), on Linux, macOS, and Windows (Git Bash)
# alike.  Unlike the image tests there is no montage and no
# Makefile: the CSV comparison is the whole verdict, and the
# workflows treat every self-contained test the same way - no
# per-test special cases to keep in sync (issue #265).
#
# Usage:  sh runtest.sh

cd `dirname $0` || exit 1
. ../../bin/env.sh

rm -f rouletteoutput.status
result=0
if ../../bin/makeimages.sh && ../../bin/comparetest.sh
then
   echo Regression test succeeds > rouletteoutput.status
else
   echo Rouletteoutput discrepancy > rouletteoutput.status
   result=1
fi
cat rouletteoutput.status
exit $result
