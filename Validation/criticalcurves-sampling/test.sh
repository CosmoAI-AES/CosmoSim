#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Validation comparing the critical curves of the sampled lenses
# against their analytic counterparts (issues #168, #223).
#
# The sampled lens computes criticalXi() and criticalCurves() from
# its own tabulated maps; the deviation from the analytic lens is
# bounded by about one sampling step (O(h), the accuracy of
# locating the zero of a piecewise-constant det A - coarser than
# the O(h^2) image errors of sampled-vs-raytrace).  The test
# compares the pointwise radius over a full turn of rays and the
# complete curves as point sets (nearest-point distance, both
# directions), for SIS, the point mass (Einstein circle), and SIE
# (tilted ellipse).  Each check prints a pass/fail line; the exit
# status is nonzero if any check fails.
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

$PYTHON criticalcurves-sampling.py > test.log 2>&1
status=$?
cat test.log
exit $status
