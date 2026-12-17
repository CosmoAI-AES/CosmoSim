# CosmoSim — Simulator of Gravitational Lenses {#mainpage}

CosmoSim simulates gravitational lensing based on Chris Clarkson's
Roulettes framework.  It is written in C++ with Python bindings and a
Python package on top, and is intended as an experimental research tool.

## Architecture

CosmoSim comprises three layers:

1. **The C++ core** (`src/simlib`) implements the lens models
   (cosmosim::Lens and its subclasses), the light sources
   (cosmosim::Source and its subclasses), and the simulation models
   (cosmosim::SimulatorModel, cosmosim::RouletteModel, and
   cosmosim::RaytraceModel) which combine a source and a lens to
   produce the gravitationally distorted image.
2. **The Python bindings** (`CosmoSimPy`, see src/CosmoSim/bindings.cpp)
   expose the C++ classes to Python via pybind11.
3. **The Python package** (`src/CosmoSim`) adds a streamlined Python API,
   a command line interface, a GUI, and code to generate the Roulette
   amplitude files used by the C++ core.

## The lens equation

Throughout the code, \f$\xi\f$ denotes a position in the lens plane and
\f$\eta\f$ a position in the source plane.  They are related by the
lens equation

\f[ \eta = \xi - \nabla\psi(\xi) , \f]

where \f$\psi\f$ is the lensing potential of the gravitational lens.
The Roulettes framework expands the distorted image in Roulettes
polynomials around a reference point \f$\xi\f$, with amplitudes
\f$\alpha_{m,s}\f$ and \f$\beta_{m,s}\f$ determined by the lens;
see the LaTeX notes in the `docs/` directory for the mathematical
background.

## Building this documentation

The documentation is generated with [Doxygen](https://www.doxygen.nl):

```sh
docs/doxygen/build.sh
```

This writes the HTML documentation to `build/doxygen/html/`.
Alternatively, configure CMake with `-DCOSMOSIM_BUILD_DOCS=ON` and
build the `docs` target.  Graphviz (dot) is optional and enables the
class diagrams.

## More information

+ The [project web site](https://cosmoai-aes.github.io/)
+ `README.md` and `BUILD.md` in the repository root
+ `CHANGELOG.md` for release history
