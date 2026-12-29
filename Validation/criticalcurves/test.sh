#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Validation of the critical-curve extraction (phase 1 of the
# critical-curves/caustics cleanup; issues #167, #168, #223).
#
# criticalcurves.py checks the complete-curve API against closed
# forms and independent references: SIE (incl. orientation), the
# Einstein circles of SIS and the point mass, disjoint cluster
# curves lying on det A = 0, the sampled lens computing criticalXi()
# and criticalCurves() from its own maps within the sampling step,
# the refinement at coarse drawing defaults, the sampled cut-out
# cases, and pixel-level drawing checks.  Each check prints a
# pass/fail line; the exit status is nonzero if any check fails.
#
# The Python environment (repository root, PYTHONPATH, interpreter)
# is set up by bin/env.sh.  The final report is also written to
# test.log in this directory.

cd `dirname $0` || exit 1
# bin/env.sh keeps an existing rootdir; set it explicitly so the
# driver works regardless of how (and from where) test.sh was
# invoked.
rootdir=`( cd ../.. && pwd )`
. ../../bin/env.sh

$PYTHON criticalcurves.py > test.log 2>&1
status=$?
cat test.log
exit $status
