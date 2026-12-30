#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Validation of the sampled-lens bounds check (issue #304): the
# SampledLens evaluation methods raise for off-map positions
# instead of reading out of bounds, the boundary is exact (the
# extent itself is the last valid pixel, half a pixel beyond it
# raises), and the in-map values are unchanged.  The exit status is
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

$PYTHON sampled-bounds.py > test.log 2>&1
status=$?
cat test.log
exit $status
