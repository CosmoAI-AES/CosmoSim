#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Validation comparing the caustics of the sampled lenses against
# their analytic counterparts (issues #166, #168, #223).
#
# The caustic machinery is generic - the critical point found on
# the lens's own det A, mapped through the lens equation with the
# lens's own gradient values - so for a sampled lens the caustic
# inherits the O(h) accuracy of the sampled critical curve.  The
# test compares the pointwise caustic over a full turn of rays and
# the complete caustic curves as point sets (nearest-point
# distance, both directions), for SIS and the point mass (the
# degenerate point caustic at the origin) and SIE (the tilted
# astroid).  Each check prints a pass/fail line; the exit status
# is nonzero if any check fails.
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

$PYTHON caustics-sampling.py > test.log 2>&1
status=$?
cat test.log
exit $status
