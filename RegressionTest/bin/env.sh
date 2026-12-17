#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Shared test-environment setup, sourced (with dot) by the test
# scripts in Validation/ and Test/roulette-vs-raytrace/, and by
# RegressionTest/bin/config.sh for the regression-test scripts.
#
# Sets and exports:
#   rootdir    - the repository root, located by walking up from the
#                calling script's directory until .git is found; if
#                rootdir is already set (e.g. by config.sh), the
#                existing value is kept
#   PYTHONPATH - $rootdir/src, so that `python -m CosmoSim` finds the
#                package with the compiled module in src/CosmoSim
#   PYTHON     - the build venv interpreter (venv/build/bin/python3)
#                if it exists, else python3 from the PATH
# and echoes the interpreter used.

test -n "$rootdir" || rootdir=`( cd \`dirname $0\` && \
        while test ! -d .git -a "\`pwd\`" != "/" ; do cd .. ; done ; \
        pwd )`
PYTHONPATH=$rootdir/src
export PYTHONPATH
if test -x $rootdir/venv/build/bin/python3
then
   PYTHON=$rootdir/venv/build/bin/python3
else
   PYTHON=python3
fi
echo "Python: $PYTHON"
