#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Validation of the det A machinery and the pointwise critical
# radius (issues #168, #223, #233).
#
# criticalxi.py checks det A against finite differences of the
# deflection for SIS, SIE, the point mass, and ClusterLens; the
# closed-form and generic criticalXi() roots against independent
# references (including the sampled lens, which computes the root
# from its own maps within the sampling step); and the error
# semantics for rays without a crossing.  Each check prints a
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

$PYTHON criticalxi.py > test.log 2>&1
status=$?
cat test.log
exit $status
