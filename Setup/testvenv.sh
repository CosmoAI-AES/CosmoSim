# (C) 2025: Hans Georg Schaathun <hg@schaathun.net>

D=.venv/test

mkdir -p $D

if test -r $D/bin/activate
then
   . $D/bin/activate
else
   sh Setup/build.sh

   python -m venv $D
   . $D/bin/activate
   pip install -r requirements.txt

   pip install jupytext jupyterlab
fi

# Install CosmoSim in editable mode.
# The C++ extension has already been built and installed into src/
# by Setup/build.sh, so it suffices to put src/ on the venv's path.
# (pip install -e . does not work with the classic scikit-build /
# skbuild-conan build backend.)
SITEDIR=$(python -c "import sysconfig; print(sysconfig.get_path('purelib'))")
echo "$(pwd)/src" > $SITEDIR/CosmoSim-dev.pth
