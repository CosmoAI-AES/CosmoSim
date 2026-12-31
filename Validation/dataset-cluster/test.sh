#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Validation of the cluster dataset generation: the constituent
# placement knob (maxrelativelocation, issue #321 context), the
# mixed-mode member draws, and the source-position factor
# r-relativemax read from the [position] section.  The exit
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

$PYTHON dataset-cluster.py > test.log 2>&1
status=$?
cat test.log
exit $status
