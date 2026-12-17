# (C) 2025: Hans Georg Schaathun <hg@schaathun.net>

# Set up the testing environment (.venv/test):  the runtime
# dependencies plus the jupyter tooling, with CosmoSim in editable
# mode via a .pth file pointing at src/ (where Setup/build.sh
# installs the compiled extension).
#
# Can be run from anywhere; the repository root is derived from the
# script's own location.


D=.venv/test

if test -r $D/bin/activate
then
   . $D/bin/activate
else
   # First use:  build the C++ extension into src/ first (this
   # creates its own build environment, .venv/build), then create
   # the testing environment.

   rootdir=`( cd \`dirname $0\`/.. && pwd )`
   cd $rootdir

   sh Setup/build.sh

   python -m venv $D
   . $D/bin/activate
   pip install -r requirements.txt

   pip install jupytext jupyterlab

   # Warn if the compiled extension is missing.  The venv will import
   # the Python code from src/, but simulations need the C++ module.
   if ! ls src/CosmoSim/CosmoSimPy.* >/dev/null 2>&1
   then
      echo "Warning: no compiled CosmoSimPy module in src/CosmoSim." >&2
      echo "Run sh Setup/build.sh to build it." >&2
   fi

   # Install CosmoSim in editable mode.
   # The C++ extension has already been built and installed into src/
   # by Setup/build.sh, so it suffices to put src/ on the venv's path.
   # (pip install -e . does not work with the classic scikit-build /
   # skbuild-conan build backend.)
   SITEDIR=$(python -c "import sysconfig; print(sysconfig.get_path('purelib'))")
   echo "$rootdir/src" > $SITEDIR/CosmoSim-dev.pth

fi
