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

Windows wheels are built with `cibuildwheel` via the `wheels.yml` workflow
and the `[tool.cibuildwheel.windows]` section of `pyproject.toml`, which
disables OpenCV's ffmpeg/video support so the build avoids the flaky
from-source ffmpeg/libaom compile on MSVC.

`Setup/build.sh` sets up its own build environment (`.venv/build`, build
tooling only, from `requirements-build.txt`) and installs the compiled
python module into `src/`; the testing environment created by
`Setup/testvenv.sh` uses that build in editable mode (see
[README.md](README.md) and [Setup/README.md](Setup/README.md)).

## Building from Source

We have limited capacity to develop generic and robust build procedures,
but we shall be happy to incorporate contributions.

The following instructions are Linux specific.

### Using conan

The local build is driven by `Setup/build.sh`, which creates the build
environment if needed:
```sh
conan profile detect   # once, if conan has no default profile yet
sh Setup/build.sh
```
When rebuilding, only the last step has to be repeated.

Dependencies may vary between operating systems and distributions.
On a clean Ubuntu, the system packages required are approximately:
```sh
RUN apt-get install -y build-essential cmake pkg-config \
    libxcb-glx0-dev libxcb-cursor-dev libxcb-dri2-0-dev \
    libxcb-present-dev libxcb-composite0-dev libxcb-ewmh-dev \
    libxcb-res0-dev \
    libx11-dev libx11-xcb-dev libfontenc-dev libice-dev \
    libsm-dev libxau-dev libxaw7-dev \
    libva-dev libvdpau-dev xkb-data \
    libx11-dev libx11-xcb-dev libfontenc-dev libice-dev libsm-dev \
    libxau-dev libxaw7-dev libxcomposite-dev libxcursor-dev libxdamage-dev \
    libxfixes-dev libxi-dev libxinerama-dev libxkbfile-dev libxmuu-dev \
    libxrandr-dev libxrender-dev libxres-dev libxss-dev libxtst-dev libxv-dev \
    libxxf86vm-dev libxcb-xkb-dev libxcb-icccm4-dev libxcb-keysyms1-dev \
    libxcb-xinerama0-dev libxcb-dri3-dev uuid-dev libxcb-dri3-dev \
    libxcb-util-dev libglib2.0-0
```
The same set is installed by the CI build action
(`.github/actions/build/action.yml`).

### N.B: Installation without Dependency managers

If neither conan nor vcpkg can be used, OpenCV and SymEngine must be installed
on the system.  We have set up cmake not to use conan when the
hostname starts with `idun`, in which case the `Setup/idunbuild.sh`
script can be used for installation.  This has been designed
for the NTNU Idun cluster, but can be tweaked for other systems.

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
