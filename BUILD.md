# Building CosmoSim

The supported build approaches are:

+ github workflow `wheels.yml`, building python wheels (pip installable)
  using `cibuildwheel` (Linux, macOS, and Windows)
+ `python -m build` building the python library locally using `skbuild-conan`
+ `Setup/build.sh` building locally, including both python and C++ libraries,
  working on MacOS and Linux (Debian&Ubuntu)
    + the github workflow `regressiontest.yml` demonstrates the same build.
    + It depends on many preinstalled packages, but it (conan) will usually
      tell you which.
+ If OpenCV and symengine (C++ libraries) are preinstalled, it is possible
  to build with cmake, not using conan.
    + `Setup/idunbuild.sh` does this for the NTNU HPC cluster.
      It can be used as an example, but as written, it depends on their
      module system for preinstalled libraries.
+ A special case for IDUN (HPC cluster at NTNU) which installs without
  dependency managers.  See [IDUN](./IDUN.md) and `Setup/idunbuild.sh`.

Windows wheels are built with `cibuildwheel` via the `wheels.yml` workflow
and the `[tool.cibuildwheel.windows]` section of `pyproject.toml`, which
disables OpenCV's ffmpeg/video support so the build avoids the flaky
from-source ffmpeg/libaom compile on MSVC.

The C++ core parallelises with OpenMP (issue #133) and the build requires
it.  On Linux (`libgomp`, with gcc) and Windows (`vcomp`, with MSVC) the
runtime ships with the compiler; on macOS, Apple clang has none - install
it with `brew install libomp`, and note that CMake needs
`-DOpenMP_ROOT=$(brew --prefix libomp)` to find it (`Setup/build.sh`
passes this automatically; the `wheels.yml` workflow does the same in CI).

`Setup/build.sh` sets up its own build environment (`.venv/build`, build
tooling only, from `requirements-build.txt`) and installs the compiled
python module into `src/`; the testing environment created by
`Setup/testvenv.sh` uses that build in editable mode (see
[README.md](README.md) and [Setup/README.md](Setup/README.md)).

## Doxygen Documentation

The API documentation is generated with
[Doxygen](https://www.doxygen.nl) from docstrings in the C++ headers
and the Python modules.  The configuration (`docs/doxygen/Doxyfile`)
and the main page (`docs/doxygen/MainPage.md`) live in the
`docs/doxygen` directory, and the generated HTML is written to
`build/doxygen/html`.  Doxygen is required; graphviz (dot) is optional
and enables the class diagrams.

To build the documentation, run
```sh
docs/doxygen/build.sh
```
or configure CMake with `-DCOSMOSIM_BUILD_DOCS=ON` and build the
`docs` target.

The `doxygen.yml` workflow deploys the documentation to
[GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-site#publishing-with-a-custom-github-actions-workflow)
on every push to `master` and `develop`.  Note that GitHub Pages must be
configured to deploy from a GitHub Actions workflow, i.e.
Settings > Pages > Source: GitHub Actions.

## Troubleshooting

### ERROR: Compiler not defined for compiler.libcxx. Please define compiler value first too

This occurs when conan does not correctly set up the default profile.
Sometimes the compiler and version fields are missing.

Check the default profile:
```sh
conan profile show default
```
and fix the compiler settings if they are wrong (edit
`~/.conan2/profiles/default`; check your gcc version with `gcc --version`).
The details vary from system to system.
