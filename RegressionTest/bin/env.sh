#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Shared test-environment setup, sourced (with dot) by the test
# scripts in Validation/ and Test/roulette-vs-raytrace/.
#
# The sourcing script must lie exactly two directories below the
# repository root (e.g. Validation/foo/test.sh); the repository root
# is located from the caller's own path ($0).
#
# Sets and exports:
#   rootdir    - the repository root
#   PYTHONPATH - $rootdir/src, so that `python -m CosmoSim` works
#   PYTHON     - the build venv interpreter (venv/build/bin/python3)
#                if it exists, else python3 from the PATH
# and echoes the interpreter used.

rootdir=`( cd \`dirname $0\`/../.. ; pwd )`
PYTHONPATH=$rootdir/src
export PYTHONPATH
if test -x $rootdir/venv/build/bin/python3
then
   PYTHON=$rootdir/venv/build/bin/python3
else
   PYTHON=python3
fi
echo "Python: $PYTHON"
