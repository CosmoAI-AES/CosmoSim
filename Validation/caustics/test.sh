#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Validation of the caustic extraction (phase 2 of the
# critical-curves/caustics cleanup; issues #166, #168, #225, #223).
#
# caustics.py checks the generic caustic machinery against closed
# forms and independent references: the closed-form SIE caustic
# (incl. orientation), the degenerate point caustics of SIS and the
# point mass, the cluster caustics verified vertex by vertex against
# the lens-equation image of the critical curves through the exposed
# psiXvalue()/psiYvalue(), the error semantics for rays without a
# crossing, the sampled lens computing caustic() and causticCurves()
# from its own maps within the sampling step, and pixel-level
# drawing checks (red, continuous, bounded; the degenerate point
# caustic marked as a visible pixel).  Each check prints a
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

$PYTHON caustics.py > test.log 2>&1
status=$?
cat test.log
exit $status
