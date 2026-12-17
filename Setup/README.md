# Setup scripts

These scripts set up the environments used to build and test
CosmoSim.  Both live under `.venv/` in the repository root
(git-ignored); the separate wiki runtime environment is described
at the bottom.

## The two local environments

+ **Build environment (`.venv/build`)** — created by `buildvenv.sh`
  from `requirements-build.txt`: the build-time tooling only
  (conan, pybind11, build, twine, cibuildwheel).  It installs
  neither CosmoSim nor any other artifact that is to be built.
+ **Testing environment (`.venv/test`)** — created by
  `testvenv.sh` from `requirements.txt` (the runtime dependencies)
  plus `jupytext jupyterlab`.  CosmoSim is used in **editable
  mode**: a `.pth` file links `src/` into the venv, where
  `build.sh` has installed both the Python package and the
  compiled extension, so edits and rebuilds are picked up without
  reinstalling.  This is the environment used by all the test
  scripts (`RegressionTest/bin/env.sh` selects its interpreter)
  and the one to point IDEs at for interactive work.

## Build scripts

+ `build.sh` - local build: creates the build environment via
  `buildvenv.sh`, then compiles the C++ libraries and installs
  the dynamic library for python into `src/`
+ `idunbuild.sh` - build for the NTNU HPC cluster (idun)
    + This is analogous to `build.sh`

## Auxiliary scripts

+ `buildvenv.sh` - (re)create the build environment (`.venv/build`)
+ `testvenv.sh` - (re)create or activate the testing environment
  (`.venv/test`); on first use it runs `build.sh` so the compiled
  extension exists before the venv is created
+ `idun.sh` - load the build environment for Idun, including the
  module packages

## The wiki runtime environment

Published versions of CosmoSim (usually the latest) are used only
by the cosmowiki runtime environment, `cosmowiki/.venv`, created
from `cosmowiki/requirements.txt` — separate from, and sharing
nothing with, the local build and testing environments.
