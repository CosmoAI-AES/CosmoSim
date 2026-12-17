#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Environment setup for the regression-test scripts, sourced by
# makeimages.sh, compareimages.sh, and montageimages.sh.  Everything
# is set up by RegressionTest/bin/env.sh, which is sourced first so
# that $rootdir is available below:  the repository root (rootdir),
# the Python environment (PYTHONPATH, PYTHON), and the ImageMagick
# command (CONVERT).

# env.sh lives in the same directory as the scripts that source
# this file (makeimages.sh et al.), so normally it is found next to
# the calling script.  Local override scripts (e.g. roulettegen's
# makeimages.sh) are exec'd as ./makeimages.sh from the test
# directory, though, in which case $0 does not point at bin/ - then
# fall back to the bin directory relative to the current directory.
if test -r "`dirname $0`/env.sh"
then
   . "`dirname $0`/env.sh"
else
   . ../bin/env.sh
fi

export PATH=$rootdir/RegressionTest/bin/:$PATH

echo rootdir: $rootdir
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
