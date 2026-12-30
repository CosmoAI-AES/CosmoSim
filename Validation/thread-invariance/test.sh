#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Validation of the thread-invariance of the OpenMP-parallelised
# outputs (issue #308): the curve polygons, the drawn overlays,
# and the sampled maps must be bit-identical at OMP_NUM_THREADS
# 1, 4, and 25.  The check script computes the digest in a
# separate process per thread setting (the OpenMP runtime reads
# the environment at start-up; the bindings expose no setter) and
# compares.  A mismatch is a race or an order dependence in a
# parallel region - a violation of the design contract, not a
# tolerance question.  The exit status is nonzero if any check
# fails.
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

$PYTHON thread-invariance.py > test.log 2>&1
status=$?
cat test.log
exit $status
