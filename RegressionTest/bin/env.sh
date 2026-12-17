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
#   CONVERT    - the ImageMagick command ("convert", or
#                "magick convert" where only ImageMagick 7 is
#                installed; empty if ImageMagick is missing), used
#                by the test scripts for the montages - the same
#                detection that config.sh used to do for itself and
#                every test script did inline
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

# ImageMagick for the montages.  A CONVERT already set by the caller
# (or the OS) is kept.  On Cygwin/MSYS, "magick convert" is preferred
# when available (as in the old config.sh); elsewhere plain convert
# is preferred and "magick convert" is the fallback.
if test -z "$CONVERT"
then
   case $OSTYPE in
      cygwin*|msys*)
         command -v magick >/dev/null 2>&1 && CONVERT="magick convert"
         ;;
   esac
   if test -z "$CONVERT" && command -v convert >/dev/null 2>&1
   then
      CONVERT=convert
   elif test -z "$CONVERT" && command -v magick >/dev/null 2>&1
   then
      CONVERT="magick convert"
   fi
fi
export CONVERT

echo "Python: $PYTHON"
