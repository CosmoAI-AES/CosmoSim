#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Environment setup for the regression-test scripts, sourced by
# makeimages.sh, compareimages.sh, and montageimages.sh.  Everything
# is set up by bin/env.sh, which is sourced first so
# that $rootdir is available below:  the repository root (rootdir),
# the Python environment (PYTHONPATH, PYTHON), and the ImageMagick
# command (CONVERT).

# env.sh lives in the same directory as the scripts that source
# this file (makeimages.sh et al.), so normally it is found next to
# the calling script.  Local override scripts (e.g. roulettegen's
# makeimages.sh) are exec'd as ./makeimages.sh from the test
# directory, though, in which case $0 does not point at bin/.  Then
# walk up from the current directory until bin/env.sh is found -
# this works from any depth inside the repository.
if test -r "`dirname $0`/env.sh"
then
   . "`dirname $0`/env.sh"
else
   d=`pwd`
   while test ! -r "$d/bin/env.sh" -a "$d" != "/" ; do d=`dirname $d` ; done
   if test -r "$d/bin/env.sh"
   then
      . "$d/bin/env.sh"
   else
      echo "config.sh: cannot locate bin/env.sh - " \
           "run from a directory inside the repository" >&2
      exit 1
   fi
fi

export PATH=$rootdir/bin/:$PATH

echo rootdir: $rootdir
echo "ImageMagick command is: ${CONVERT:-none}"
test -n "$CONVERT" && $CONVERT --version

if test x$COSMOSIM_DEVELOPING = xyes
then
   # Rebuild AND reinstall into src/:  the test environment imports
   # the compiled module from src/, while cmake --build alone only
   # refreshes build/lib/.  Without the install step the tests
   # would silently run against the previously installed module.
   ( cd $rootdir && cmake --build build \
     && cmake --install build --prefix src ) || exit 10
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
