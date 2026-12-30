#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Validation of the central cut-out of the sampled lenses (issue
# #303): the tabulated det A near the centre is garbage, and the
# curve machinery cuts out a disc of five sampling steps to keep
# it from tracing spurious curves.  This pins the justification
# for that multiplier: the spurious sign changes of the sampled
# det A must stay well inside the cut-out.  The exit status is
# nonzero if any check fails.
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

$PYTHON criticalcurves-cutout.py > test.log 2>&1
status=$?
cat test.log
exit $status
