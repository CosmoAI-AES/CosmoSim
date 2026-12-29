#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Validation of the source-image annotation of the notebook API
# (issue #227): the caustics overlay of getActualImage().
#
# getActualImage(caustics=colour) draws the caustic curves on the
# source image - the twin of the critical-curve overlay that
# getAnnotated() draws on the distorted image - using the generic
# drawCaustics() machinery.  The test pins the plumbing through
# SimImage: without a colour the output is unchanged, the SIE
# astroid appears in the requested colour and every changed pixel
# lies on the analytic caustic, and the SIS point caustic is marked
# as exactly one pixel.  The exit status is nonzero if any check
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

$PYTHON source-annotation.py > test.log 2>&1
status=$?
cat test.log
exit $status
