#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Shared test-environment setup, sourced (with dot) by the test
# scripts in Validation/ and Test/roulette-vs-raytrace/, and by
# bin/config.sh for the regression-test scripts.
#
# Sets and exports:
#   rootdir    - the repository root, located by walking up from the
#                calling script's directory until .git is found (a
#                .git file, as in a linked worktree, counts); if
#                rootdir is already set (e.g. by an earlier sourcing),
#                the existing value is kept
#   PYTHONPATH - $rootdir/src, so that `python -m CosmoSim` finds the
#                package with the compiled module in src/CosmoSim
#   PYTHON     - the testing environment interpreter
#                (.venv/test/bin/python3) if it exists, else python3
#                from the PATH (with a warning - see below)
#   CONVERT    - the ImageMagick command ("convert", or
#                "magick convert" where only ImageMagick 7 is
#                installed; empty if ImageMagick is missing), used
#                by the test scripts for the montages - the same
#                detection that config.sh used to do for itself and
#                every test script did inline
# and echoes the interpreter used.
#
# If the environment variable COSMOSIM_TEST_INSTALLED is set (by the
# cibuildwheel test driver bin/cibw_test.py), PYTHONPATH is not
# touched and the interpreter is taken from the PATH, so that the
# tests run against the installed wheel instead of the source tree
# in src/.
#
# The tests are meant to run against the local build via the testing
# environment created by Setup/testvenv.sh.  If that environment is
# missing, a warning is printed and python3 from the PATH is used as
# a fallback - the CI workflows (regressiontest.yml) rely on this,
# as they install the requirements into the runner's interpreter
# instead of creating a venv.

test -n "$rootdir" || rootdir=`( cd \`dirname $0\` && \
        while test ! -e .git -a "\`pwd\`" != "/" ; do cd .. ; done ; \
        pwd )`
if test -n "$COSMOSIM_TEST_INSTALLED"
then
   # Wheel-testing mode (cibuildwheel, see bin/cibw_test.py): the
   # package under test is the installed wheel, so PYTHONPATH is left
   # alone - $rootdir/src must NOT be prepended because it would
   # shadow the installed package with the source tree (which may
   # even hold a CosmoSimPy module built for a different Python).
   # The interpreter is the one cibuildwheel installed the wheel for,
   # i.e. python3/python from the PATH.
   if command -v python3 >/dev/null 2>&1
   then
      PYTHON=python3
   else
      PYTHON=python
   fi
else
   PYTHONPATH=$rootdir/src
   export PYTHONPATH
   if test -x $rootdir/.venv/test/bin/python3
   then
      PYTHON=$rootdir/.venv/test/bin/python3
   else
      echo "Warning: testing environment not found at $rootdir/.venv/test" >&2
      echo "         - falling back to python3 from the PATH." >&2
      echo "Create it with:  sh Setup/testvenv.sh" >&2
      PYTHON=python3
   fi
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
if test -n "$COSMOSIM_TEST_INSTALLED"
then
   # Report where the installed package actually resolves from, so the
   # test log records that the wheel (not the source tree) was tested.
   $PYTHON -c "import CosmoSim; print('CosmoSim imported from:', CosmoSim.__file__)"
fi
