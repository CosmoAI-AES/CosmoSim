#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Environment setup for the regression-test scripts, sourced by
# makeimages.sh and compareimages.sh.  The Python environment and
# the ImageMagick command (PYTHONPATH, PYTHON, CONVERT) are shared
# with the validation tests via env.sh.

rootdir=`( while test ! -d .git ; do cd .. ; done ; pwd )`
export PATH=$rootdir/RegressionTest/bin/:$PATH

echo rootdir: $rootdir

# Python environment and ImageMagick (PYTHONPATH, PYTHON, CONVERT)
. $rootdir/RegressionTest/bin/env.sh
echo "ImageMagick command is: ${CONVERT:-none}"
test -n "$CONVERT" && $CONVERT --version

if test x$COSMOSIM_DEVELOPING = xyes
then
   ( cd $rootdir && cmake --build build ) || exit 10
else
   echo Warning!  Binaries are not recompiled and may be obsolete.
fi

if test -f baseline.config
then
   baseline=`cat baseline.config`
fi
if test -r local.config
then
   pwd
   . ./local.config
fi
