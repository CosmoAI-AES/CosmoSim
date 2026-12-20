#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg+professor@schaathun.net>
#
# Dispatcher for the regression-test comparison step: runs the right
# comparator for the test directory it is executed in, based on what
# baseline.config names.
#
#   - a baseline directory  ->  bin/compareimages.sh
#                              (image comparison; exit status is the
#                              verdict)
#   - a baseline CSV stem   ->  bin/csvcompare.py
#                              (amplitude comparison with relative
#                              tolerance; the candidate CSV is the
#                              optional $1, default roulette.csv, cf.
#                              the --outfile in local.config)
#
# This is the single comparison entry point for the regressiontest
# workflow, the cibuildwheel test driver (bin/cibw_test.py), and the
# per-test Makefiles, so that every test is compared the same way
# everywhere.
#
# Everything else (repository root, interpreter, baseline name) is
# set up by bin/config.sh, exactly as for the other test scripts.

echo Running: $0
bindir=`dirname $0`

. $bindir/config.sh

if test -d "$baseline"
then
   exec "$bindir/compareimages.sh" "$@"
fi
if test -r "$baseline.csv"
then
   out=$1
   test "$out" || out=roulette.csv
   exec $PYTHON "$bindir/csvcompare.py" "$baseline.csv" "$out"
fi

echo "comparetest.sh: neither baseline directory nor baseline CSV" \
     "found for '$baseline'" >&2
exit 5
