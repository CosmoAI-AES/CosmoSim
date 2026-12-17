# Module groups {#groups}

The CosmoSim code base is organised in the module groups below,
mirroring the three-layer architecture described on the
[main page](@ref mainpage).

\defgroup simlib_core C++ core (simlib)
\brief The C++ core library implementing lenses, sources, and simulation models.

The `simlib` library and the public headers in `include/cosmosim`
implement the gravitational lens models (Lens and its subclasses),
the light sources (Source and its subclasses), and the simulation
models (SimulatorModel, RouletteModel, RaytraceModel, and
RouletteRegenerator) which combine a source and a lens to produce
the gravitationally distorted image.

\defgroup pybindings Python bindings (CosmoSimPy)
\brief pybind11 bindings exposing the C++ core to Python.

The `CosmoSimPy` module (src/CosmoSim/bindings.cpp) exposes the
classes of the C++ core to Python via pybind11.  Images are passed
as numpy-compatible buffers (cv::Mat wrapped as `Image` objects).

\defgroup python_package Python package
\brief Streamlined Python API on top of the CosmoSimPy bindings.

The `CosmoSim` package adds a streamlined Python API on top of the
bindings: factory functions for lenses, sources, and simulators,
parameter handling, image post-processing helpers, and the batch
generation scripts.

\defgroup cli Command line interface
\brief Scripts and support code for the command line interface.

The `CosmoSim.CLI` submodule provides the argument parser shared by
the command line scripts, the parameter cascade system (`Parameters`),
and the image simulation drivers used for bulk generation of
synthetic lensing datasets.

\defgroup gui Graphical user interface
\brief The Tk desktop application for interactive simulation.

The `CosmoSim.GUI` submodule is a desktop application to explore
gravitational lensing interactively.  It is run with
`python3 -m CosmoSim.GUI`.

\defgroup roulettes Roulettes amplitude generation
\brief Symbolic generation of the Roulette amplitude files.

The `CosmoSim.Roulettes` submodule generates the symbolic expressions
for the Roulette amplitudes \f$\alpha_{m,s}\f$ and \f$\beta_{m,s}\f$
used by the C++ core (see Amplitudes).  The expressions are obtained
by symbolic differentiation (sympy) of the lensing potential and are
written to text files which the simulator loads and compiles with
SymEngine.  This submodule is independent of the C++ code.
