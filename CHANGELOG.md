# CosmoSim Change Log

## 3.6.0 - 2026-12-XX  Unreleased

### Added

- `Lens::criticalCurves(extent, resolution)`: the complete critical
  curve(s) as closed polygons - the boundary of the region where
  det A < 0 is traced on a grid and every vertex is refined to the
  zero of det A by radial bisection.  Unlike `criticalXi()`, which
  returns a single radius per direction, this captures curves
  crossed more than once per ray and disjoint curves, as produced
  by ClusterLens; exposed to Python.  The construction runs its
  evaluation stages under `parallel for` (`schedule(static)`): the
  det A grid scan by rows, and every contour vertex refined
  independently from a flattened buffer - each cell and each
  buffer slot is written by exactly one thread, and the contour
  extraction and the assembly stay serial, so the curves are
  identical for every thread count (issues #167, #223, #280).
- `Lens::psiSampleStep()`/`psiSampleExtent()`: the grid step and
  the extent of the sampled potential map (zero for analytic
  lenses); the critical-curve machinery uses them to stay inside
  the map and out of the noise of the tabulated potential.
- `Lens::causticCurves(extent, resolution)`: the complete caustic
  curve(s) as closed polygons, the image of the critical curve(s)
  under the lens equation, `eta = xi - grad psi (xi)`.  The
  definition is generic over every lens model with potential
  derivatives, so the point mass and ClusterLens have caustics for
  the first time; exposed to Python.  The vertex mapping runs
  under `parallel for` like the critical-curve stages (issues
  #166, #225, #223; the caustic half of #168.)
- Validation test for the caustic extraction (`Validation/caustics/`).
- Validation tests comparing the critical curves and the caustics
  of the sampled lenses against their analytic counterparts
  (`Validation/criticalcurves-sampling/`,
  `Validation/caustics-sampling/`): the pointwise roots and the
  complete curves as point sets, for SIS, the point mass, and SIE.
- `SimulatorModel::getCaustics()`: an image highlighting the
  caustics of the lens - the twin of `getCritical()`, drawn from
  the generic `causticCurves()` machinery; exposed to Python
  (issue #227).
- `GenericSim.getActualImage(caustics=...)`: the source image of
  the notebook API can be annotated with the caustics in a colour
  of choice - the twin of the critical-curve overlay that
  `getAnnotated()` draws on the distorted image.  The caustics
  live in the source plane, so they belong on the source image;
  passing a colour draws them, `None` (the default) leaves the
  output unchanged (issue #227).
- Validation test for the source-image annotation
  (`Validation/source-annotation/`).
- Validation test for the thread-invariance of the
  OpenMP-parallelised outputs (`Validation/thread-invariance/`):
  a digest over the curve polygons, the drawn overlays, and the
  sampled maps, computed at `OMP_NUM_THREADS` 1, 4, and 25 in
  separate processes, must be bit-identical (issue #308).
- Validation test for the critical-curve extraction
  (`Validation/criticalcurves/`), including the coarse-grid
  refinement and the sampled cut-out cases.
- `Test/criticalxi.py` moves to `Validation/criticalxi/`: it is a
  deterministic invariant check with a pass/fail verdict and now
  gates PRs with the other validation tests, per the Test
  directories policy in CONTRIBUTING.md.

### Changed

- The Roulette amplitude tables are allocated dynamically, sized
  to the orders actually used, instead of the fixed 201 x 202
  arrays hardcoded in the headers (issue #81: the size was "now
  increased from 50 to 200" by editing the headers).  A small
  shared table type (`XiTable` in Lens.h) grows on write and
  reads zero outside the stored range, exactly as the unset
  slots of the fixed arrays always did; `Amplitudes` sizes its
  tables to the orders found in the file at load time.  The
  visible payoff is in `Amplitudes`: a file load no longer
  default-constructs 81,204 SymEngine lambda visitors (201 x 202
  x 2) regardless of content - a 50-order file now builds about
  5,300, a 10-order file about 250.  Two robustness improvements
  come along: the expression-file loader rejects negative
  indices (previously unchecked out-of-bounds writes), and
  `isDefined()` is no longer capped at order 200.
- `SampledPsiFunctionLens` computes `criticalXi()` generically from
  its own sampled maps (the delegation to the wrapped analytic
  lens is removed); the ray search starts beyond the noise of the
  tabulated potential and is bounded to the sampled map.  The
  accuracy is about one sampling step.  (Issue #168, the
  critical-curve half.)
- `Lens::caustic(phi)` has a generic base implementation (the
  critical radius from `criticalXi()`, mapped through the lens
  equation) instead of throwing `NotImplemented`: every lens model
  has the pointwise caustic.  (Issue #166.)
- `SampledPsiFunctionLens` computes `caustic(phi)` from its own
  sampled maps through the generic base implementation (the
  delegation to the wrapped analytic lens, which contradicted the
  method's documentation, is removed); the accuracy is about one
  sampling step, as for `criticalXi()`.  (Issue #168.)

- The C++ core's manual `std::thread` parallelisation is
  replaced by OpenMP (issue #133): the `drawSource`
  implementations and the two `distort` implementations run
  their row loops under `parallel for` (`schedule(static)`,
  the runtime owns the row partition).  The
  `drawSource(int begin, int end, ...)` and
  `distort(int begin, int end, ...)` range parameters of
  the `std::thread` era are gone - drawing hooks take the
  image and cover it whole, and the distortion entry points
  compute their own row window (the mask window) - and the
  `drawParallel()` and `parallelDistort()` wrapper layers
  are gone with them: `getImage()` calls `drawSource()`
  directly, `updateInner()` calls `distort()` directly, and
  the `EllipsoidSource` rotation runs at the end of its
  `drawSource()`, after the parallel loop.  The runtime
  ships with the
  compiler on Linux (libgomp) and Windows (vcomp; the code
  stays within the OpenMP 2.0 pragma subset); macOS needs
  `brew install libomp` (CI installs it and passes
  `-DOpenMP_ROOT`, as does `Setup/build.sh` locally).  The
  Windows cibuildwheel test phase runs with
  `OMP_NUM_THREADS=1`: the tests validate correctness, not
  speed, and MSVC's vcomp runtime spin-waits after every
  parallel region (the record on #133), while the shipped
  wheel keeps the full parallelism - `OMP_NUM_THREADS` is read
  at run time.

- `SampledPsiFunctionLens::updatePsi()` now runs its row loop
  over the 512x512 (262,144-cell) psi sampling grid under
  `parallel for` (`schedule(static)`); each grid cell is
  written by exactly one thread, and the `gradient()` and
  `updateDerivatives()` steps stay serial after the region
  (issue #282).

### Fixed

- `SampledLens` map access is bounds-checked: the evaluation
  methods (`psiValue()`, the first and second derivative
  accessors) throw `std::out_of_range` - an `IndexError` in
  Python - when the position lies outside the sampled map, instead
  of the undefined behaviour of the unchecked `Mat::at()` read
  (observed: segfault).  The one-pixel margin of
  `psiSampleExtent()` accounts for the pixel rounding, so the
  lens's own machinery (the `criticalXi()` walk, the
  `criticalCurves()` grid) stays inside the map; the full
  validation battery and the sampled-raytrace byte identity are
  unchanged.  The second-derivative accessors and
  `psiSampleStep()`/`psiSampleExtent()` are now exposed to
  Python.  (Issue #304.)
- `SimulatorModel::drawCaustics()` draws the caustics from
  `causticCurves()` as continuous, anti-aliased polylines, in red
  on colour images.  This fixes the same comma-operator bug as the
  critical curve (white instead of red), the swapped row/column
  indices with their out-of-bounds writes, and the abort at the
  first ray without a crossing; the point caustics of the
  axisymmetric lenses (SIS, point mass) are marked as a visible
  pixel instead of collapsing to nothing.  The GUI's caustics
  overlay (`getActualImage(caustics=True)`) now draws for every
  lens model.  (Issue #225.)
- `SimulatorModel::drawCritical()` draws the critical curve from
  `criticalCurves()` as continuous, anti-aliased polylines.  This
  fixes the comma-operator bug that rendered white instead of red
  on colour images, the swapped row/column indices with their
  writes out of image bounds, and unconnected single pixels; rays
  without a crossing no longer abort the drawing.  (Issues #167,
  #223.)
- `drawParallel()` partitioned the source image with integer
  division, which silently left the bottom rows undrawn
  whenever the image height was not divisible by the thread
  count (issue #279).  The drawing hooks (`drawSource`) now
  run their row loop under `parallel for`, which distributes
  every row, so the full image is drawn for every thread
  count.

### Removed

- The drafted `undistort()` (both the `SimulatorModel` stub and
  the `RaytraceModel` implementation) is retired: drafted May
  2024 ("compiles, not tested"), it was never wired to anything -
  no callers, not exposed to Python, and the actual (undistorted)
  source image is `getActual()`'s translation of the apparent
  image.  The caustics machinery evaluates `caustic()` pointwise
  and has no use for an image remap (issue #281).
- The SIE expression generators `CosmoSim.Roulettes.sie` and
  `CosmoSim.Roulettes.fastsie` are retired, as announced by the
  3.5.0 deprecation (issue #287).  SIE amplitude data is
  generated by the term-table module
  `CosmoSim.Roulettes.sietables`; the shipped `sie15.tbl` (loaded
  natively by the C++ `Amplitudes` class) and the retained
  expression fallback `sie10.txt` are static data files, no
  longer regenerable.
- `CosmoSim.Roulettes.ampcompare` (deprecated in 3.5.0) is
  retired with them; its only consumer was the comparison
  machinery under `Test/amplitudes`, which is retired as well.
  The published reference tables there are retained as historical
  data.  The SIE data is now regression-tested by
  `RegressionTest/sietables`; the format equivalence filters
  under `Test/termtables` compare against the frozen expression
  reference `o7.txt` (the last validated output of the retired
  generator).
- `bin/simplify_amp.py` (post-processing for generated
  expression files) is retired with the workflow it served.
- `RouletteManager` and the SIE-specific plumbing of
  `libamplitudes.py` (`psiSIE`, `cfunc`, `sfunc`) are gone with
  the generators; the PM/SIS generator
  (`python -m CosmoSim.Roulettes`) is unaffected, and its
  regression checks (`pm25`, `sis25`) remain.
- The SIE regeneration rules of `src/CosmoSim/Makefile` and the
  SIE TeX targets under `Test/TeX` are gone with the generators.

### Fixed

- A `.gitattributes` pins all text files to their repository
  bytes, preventing the mangling of the SIE table files on
  Windows checkouts (issue #294).

## 3.5.0 - 2026-12-28

### Added

- Second derivatives of the lensing potential
  (`psiXXvalue()`, `psiXYvalue()`, `psiYYvalue()`) and the
  determinant of the amplification matrix (`detA()`) for every lens
  model: closed forms for SIS, SIE, PointMass, and ClusterLens, and
  Sobel-filtered maps for the sampled lenses.  `detA()` is exposed
  to Python.  (Issue #233.)
- Validation test for the critical curve (`Test/criticalxi.py`).
- **SIE amplitudes at order 15: the term-table format.**  The C++
  `Amplitudes` class loads SIE amplitude data as compact
  coefficient/exponent term tables, without parsing or compiling
  any expression - the shipped order-15 tables (`sie15.tbl`,
  3.2 MB) load in milliseconds where an order-15 expression file
  would take about 46 minutes (issue #283).  The tables are
  generated by the new `CosmoSim.Roulettes.sietables` module, and
  the shipped `sie15.tbl` provides the SIE roulette amplitudes
  through order 15, resolving the missing high-order amplitudes
  that blocked roulette simulation at m=15 (issues #248, #288).
  `getSIEAmplitudes()` prefers the term tables, falling back to
  the shipped `sie10.txt` expression file.
- Term-table validation and regression tooling: the equivalence
  filter and the high-precision truth anchor under
  `Test/termtables`, and the regression test for the generator and
  the shipped tables under `RegressionTest/sietables` (issues
  #288, #289).  The number semantics of the format are documented
  in the `sietables` module (issue #284).
- Tag-driven release pipeline: wheels are built for release tags
  (with a smoke wheel built on merges), the upload conditions are
  evaluated correctly when the build is skipped, and a manual
  dispatch path can republish built artifacts (issues #271, #286).
- API documentation (doxygen).
- Several new validation test suites.
- Algebraic equivalence test for roulette amplitude tables
  (`CosmoSim.Roulettes.ampcompare`), used by the amplitudes
  regression test in place of the syntactic diff.
- Amplitudes regression test for the fast SIE generator
  (`sie05fastsie`) against the published SIE table.
- Windows build.

### Changed

- `CosmoSim.Roulettes.fastsie` computes the roulette amplitudes
  with a closed-form sum instead of symbolic integration of the
  trigonometric coefficients - a huge speedup of the amplitude
  stage (from minutes to seconds at order 5).
- The resimulator (`Resim`) honours a configured `nterms` below
  the order count deduced from the amplitude columns of the
  dataset: the resimulation then uses only the first `nterms`
  orders.

### Deprecated

- The SIE expression generators `CosmoSim.Roulettes.sie` and
  `CosmoSim.Roulettes.fastsie` are deprecated and will be retired
  in v3.6.0 (issue #287).  SIE amplitude data is generated by the
  term-table module `CosmoSim.Roulettes.sietables`
  (`python -m CosmoSim.Roulettes.sietables N --output FILE`), the
  format loaded natively by the C++ `Amplitudes` class.
- `CosmoSim.Roulettes.ampcompare` (the algebraic equivalence tool
  for expression-format amplitude tables) is deprecated with them
  and retires in v3.6.0; its comparisons apply to the expression
  format only.

### Fixed

- The generic `Lens::criticalXi()` solved $\|\alpha\| = \|\theta\|$
  (the fixed point of the deflection), which coincides with the
  critical-curve condition $\det\mathcal{A}=0$ only for circular
  lenses.  It now finds the innermost zero of $\det\mathcal{A}$ on
  the ray by a geometric bracket search and bisection, and is
  correct for every lens model, including `ClusterLens`.  Rays that
  do not cross the critical curve raise `std::runtime_error`
  instead of returning a bogus radius (issue #233).
- `SimulatorModel::update()` releases the GIL around `updateInner()`
  with pybind11's RAII guard (`py::gil_scoped_release`) instead of
  the `Py_BEGIN/END_ALLOW_THREADS` macros.  The macros are not
  exception safe: when `updateInner()` threw (e.g. a lens without
  amplitudes, or `nterms` beyond the loaded amplitude order), the
  GIL was never re-acquired and pybind11's error translation
  segfaulted the interpreter (issue #245).  The errors now surface
  as proper Python exceptions.
- `SimulatorModel::setSource()`/`setLens()`, `RouletteModel::setLens()`,
  `SourceConstellation::addSource()`, `ClusterLens::addLens()`, and
  `PsiFunctionLens::setAmplitudes()` store the raw pointer of the
  Python argument without taking ownership; when the argument was an
  inline temporary, CPython could free it immediately after the call
  and the simulator/lens/cluster was left with a dangling pointer,
  segfaulting on later use (issue #246).  The bindings now carry a
  `py::keep_alive<1, 2>()` call guard, which keeps the argument alive
  as long as the receiving object lives, and the docstrings state
  this.
- The amplitude generators (`CosmoSim.Roulettes`, `sie`,
  `fastsie`) pin the `fork` start method explicitly.  Python 3.14
  changed the default on Linux (forkserver) and macOS (spawn),
  where the pool workers cannot resolve the `__main__`-qualified
  callables and the pool deadlocks.
- The roulette amplitudes are compared with a row-scaled absolute
  tolerance (csvcompare); cancellation noise at the higher orders
  made a relative tolerance fail spuriously in the rouletteoutput
  test on clang/MSVC builds (issue #262).
- The roulette amplitude arrays of `RouletteModel`
  (`alphas_val`/`betas_val`) are zero-initialised; reading an order
  that was never set now yields zero instead of indeterminate
  memory.
- The resimulator (`Resim`) deduces the number of roulette orders
  from the amplitude columns of the dataset; the columns are
  authoritative, where the stored `nterms` count could exceed the
  highest order and abort the roulettegen regression tests with
  "nterms exceeds the highest order".
- Bug in the CosmoSim.Roulettes module where the resulting
  amplitude file was incomplete for SIE.
- The SIE amplitudes file `sie10.txt` was incomplete (missing
  five amplitudes of orders 9 and 10); it has been regenerated
  with the fast generator and is complete through order 10.
- Thorough AI supported review, fixing a number of hidden bugs
  and inconsistencies; some dead code was removed.

## 3.4.0 - 2026-11-14

### Added

+ SIE amplitudes up to order 10, with faster calculation of formulas.

## 3.3.0 - 2026-07-23

### Added

+ Added a new `resimulation.drawmode` option, where `"xi"` avoids 
  post-processing which has caused a discrepancy between resimulation
  and original roulette simulation.

## 3.2.4 - 2026-07-18

### Changed

+ Reduced diagnostic messages

### Fixed

+ Fixed memory leak crashing bulk generation.  There is probably still
  a memory leak, but as long as Amplitudes files are instantiated sparingly, 
  it is not a problem.
+ Draw critical curve for GUI in python, resolving a memory leak.
+ include zeroth order amplitudes in roulette CSV output

## 3.2.3 - 2026-07-11

### Fixed

+ GUI removes the critical curve when the checkbox is unticked.

### Added

+ Annotation of actual source position

## 3.2.2 - 2026-07-11

### Fixed

+ Fixed parameterisation of sersic ellipsoids for the notebook API
+ Fixed bug in GUI with premature garbage collection for sampled lenses.
+ Fixed binding of SIE::getXI to correct namespace
+ Bugfix, binding the drawCaustics function.
+ Fixed failure to load amplitudes file for point mass
+ Fixed exception showing critical curves in GUI
+ Match startup parameters in the GUI display and the simulator. 
+ Fixed failure to run SIE lens in GUI.
+ Fixed segmentation vialation in GUI arising from garbage collection.

## 3.2.1 - 2026-07-09

### Fixed

+ Bugfix, binding the drawCritical function.

## 3.2.0 - 2026-07-09

### Changed

+ Refactored to instantiate objects in python and simplify API.
  Removed the CosmoSim class implemented in C++.
+ Parameterised the Sersic profile for ellipsoid sources and made
  it analogous to the Spherical one.
+ Removed the closed form simulators for point mass lenses, 
  leaving only the modular model.

### Fixed

+ Fixed the memory leak arising from multiple instances of the
  backend simulator.
+ Fixed the definition of offset in the CSV output.

Fixed a bug to allow image generation from a TOML file without a CSV file
to store the parameters. E.g.
```
python -m CosmoSim --rnd --toml dataset.toml 
```

## 3.1.2 - 2026-07-01

## Fixed

+ Possible to run `--rnd` without `--csvfile`

## 3.1.1 - 2026-07-01

Fixed a bug to have dataset work with model/lens specification instead of
config.

## 3.1.0 - 2026-06-30

### Fixed

+ Fixed bug in the lens potential of Point Mass in 
  libamplitudes.py

### Added

+ SimImage.getRoulette() to evaluate roulette amplitudes from python
  in arbitrary precision.
+ Alternative calculation of amplitude formulæ, based on the SIE calculation
  but exploiting the symmetry of circular lenses.

## 3.0.5 - 2026-06-25

Version 3.0 will be the last version using the old amplitudes.py
script which accidentally introduce floating point numbers prematurely
into the roulettes amplitudes.

### Changed

+ CosmoSim.Roulettes uses rational numbers instead of floating point.
  The generated amplitudes formulæ have not been changed.

### Fixed

+ Forcing version numbers, hoping to make it run on MacOS.

## 3.0.4 - 2026-06-24


### Added

+ Amplitudes scripts as part of the package
+ Roulette amplitudes for the pointmass lens, allowing modular roulette simulation.

### Fixed

+ Build on Windows with precompiled distribution on PyPi

## 3.0.3 - 2026-06-19

### Fixed

+ Cluster lens generation

## 3.0.2 - 2026-06-18

### Added

+ Image utility functions

## 3.0.1 - 2026-06-17 

### Added

+ Added relative bound on source r for random dataset generation

### Fixed

+ Fixed inconsistencies to make it work with droulette.

## 3.0.0 - 2026-06-15

### Added

+ Made random dataset generation available as API functions.
    + New function `CosmoSim.dataset.readtoml` to read the config 
+ Random generation of datasets with cluster lenses 
+ Better control of verbosity level, including runtim suppression of debug messages from C++
  modules.

### Changed

+ Interpret images in the lens plane, removing CHI as a parameter. 
+ Unified the scripts into the main module.  All command line features are
  now run as `python -m CosmoSim`, except random dataset generation.

### Fixed

+ Made `--sampled` option optional, defaulting to `None`.
+ Removed analytic but flawed calculation of apparent source position for SIE.
  It now falls back on fix-point iteration which works.

## 2.9.0 - 2026-05-08

### Added

+ Parameterised sersic profile

### Changed

+ Removed redundant CLI arguments

### Fixed

+ Removed analytic but flawed calculation of apparent source position for SIE.
  It now falls back on fix-point iteration which works.

## [2.8.1] - 2026-04-13

### Added

+ The `Parameters` class is now available as `CosmoSim.Parameters`
  (not `CosmoSim.Parameters.Parameters`).
+ reflines option to `getImage()` methods

### Fixed

+ Reduced the amount of diagnostic debug information.
+ Preserve original image in `GenericSim`, by copying the image before
  reference lines are added,

## [2.8.0] - 2026-04-13

### Added

+ `CosmoSim.roulettegen.Resimm()` is now intended to be used as an API feature
  in the same way as `CosmoSim.datagen.SimImage()`.

### Fixed

+ the `row` passed to `CosmoSim.SimImage` can now be a pandas Series where
  the filename is used as row index, or Series name.

## [2.7.0] - 2026-XX-XX

### Added

+ `CosmoSim.datagen.SimImage()` is now intended to be used as an API feature, including
  new API methods to add annotations to the image.

## [2.6.8] - 2026-03-25

### Added

+ `CosmoSim.datagen.makeSingle()` can now be used as a library function to 
  generate images

### Fixed

+ refactored to avoid global parameter `args` in datagen.py

## [2.6.7] - 2026-03-15

### Fixed

+ `datagen` takes image size from TOML file

## [2.6.6] - 2026-03-08

### Fixed

+ Undefined reference in roulettegent is fixed.

## [2.6.5] - 2026-03-05

### Added

- New API for roulette resimulation from other programs.

## [2.6.4] - 2026-03-01

### Added

+ Support for SIE in dataset module.

### Fixed

+ Allow missing amplitudes in roulettegen, using zero as default.
  This is because some amplitudes are always zero and may be
  ommitted from ML output.

## [2.6.3] - 2026-02-23

### Fixed

+ Removed `--lightprofile` option, whose default was overriding other
  settings.

## [2.6.2] - 2026-02-23

### Changed

+ Use continuous uniform distribution in dataset generation, instead of 
  integers.

### Added

+ `datasetgen()` now returns a dataframe and filename is optional.

## [2.6.1] - 2026-02-22

### Added

+ Extended getMSheaders() to take both a minm and maxm parameter 

### Fixed

+ Fixed bug which made every source elliptical and Gaussian. 

## [2.6.0] - 2026-02-19

### Added

+ `CosmoSim.datagen` takes the --mldata option which drops superfluous columns
  from the roulette CSV output.
+ Sersic light profiles for source models

## [2.5.3] - 2025-08-05

### Added

+ PyPI packing for installation with pip.

### Changed

+ Most scripts are moved inside the module, to be run via `python -m`

## [2.5.2] - 2025-01-16

### Fixed

+ Fixed roulette CSV output from datagen.py
+ Fixed bug in PointMass lens.  It now works correctly with Raytrace.
  (Minor visible discrepancy against PointMassExact, probably numerical error.)

## [2.5.1] - 2024-10-27

### Added

+ Source constellations.  Multiple sources can be view through the same
  lens (cluster).  (Not supported in GUI.)

### Changed

+ Refactoring.  Simplified, restructured, and commented the CosmoSim object code.
+ Refactoring.  Removed the RouletteSim class, calling RouletteRegenerator
  directly from python code.
+ Refactoring.  Moved source instantiation to Python.  This reduces coupling and
  simplifies parameter passing when a wider range of source models is supported.

## [2.5.0] - 2024-10-20

### Added

+ Support for SIE
+ Support for clusterlenses with several lenses in the same lens plane
+ Allow masking with explicit radius in `roulettegen.py`
+ New tests to compare and analyse models.
+ Python bindings for lens classes

### Fixed

+ More consistent application of masking
    + Raytrace never masks during computation
    + All models allow postprocessing mask with the same radius
      (except roulette resimulation which requires explicit radius)
+ Refactoring, moving features from superclasses to subclasses to simplify API

### Changed

- `--xireference` is now default.  It can be turned off with `--no-xireference`,
  but only the default is tested.

### Caveats

- The Roulette Regenerator needs debugging and documentation.
- SIE is slow and irresponsive in the GUI, probably due to the computational
  complexity of the distortion function

## [2.4.3] - 2024-05-16

### Fixed

+ removed erroneous factor of one half in the critical curve for SIS
+ fixed caustic for SIS so that it matches SIE when it tends towards SIS.

## [2.4.2] - 2024-05-15 

### Added

+ Draw Caustics for SIE/SIS lenses when critical curves are drawn in GUI
+ Exception handling to avoid unimplemented critical curves crashing
  the simulator in the GUI.
+ Workflows build for python 3.12 on Windows and MacOS

## [2.4.1] - 2024-05-09 

### Added

+ Draw Critical Curves for SIE and SIS lenses
+ New workflows for new OS versions, including MacOS 12 and 14.

### Changed

+ Updated workflows to use Node 20 actions.
+ Added workflows to build on MacOS, including arm64.

## [2.4.0] - 2024-04-18 

### Added

+ Installation instructions using vcpkg
+ SIE lens model

### Changed

+ Use fractional pixels when centring the image (centreImage function).
  The old behaviour, using only integer translation is still supported as
  an option (newbehaviour=False)


## [2.3.1] - 2023-08-03 

### Added

- New source class for demonstration, using a photo of Einstein.
  This is supported in the GUI, but not tested in the CLI.

### Fixed

- removed rotatedsis from workflow regression test as it is no
  longer available.

## [2.3.0] - 2023-08-02

This version is the reference version for the paper submitted
to NIK 2023.

### Added

- Regression Tests for the RouletteRegnerator model.
- To avoid some cropping artifacts, datagen.py can compute the larger images
  which are cropped to the desired size after centring.
- Command line option to generate only a subset of the images from roulettegen.py
- New variant of RouletteRegenerator, using xi as reference point.

### Changed

- Separated Point Mass Models as subclasses of RotatedModel and created a Point Mass
  Lens model to hold the Einstein Radius.
- Removed the superfluous SphereLens class.
- Renamed some classes for consistency.

### Fixed

- In LensModel::distort(), fixed the sign of the polar angle theta
  when Cartesian x=0.  This removes an artifact in images from
  RouletteGenerator.
- Python scripts made more tolerant with missing input.
- Centring no longer rounds to integer pixel positions.

## [2.2.2] - 2023-07-06

### Added

- Non-zero exit codes from the compare script to suggest discrepancies.
  These are used in the regression test script so that it gives a non-zero
  exit code upon regression errors.
- Automated and more flexible regression test workflow.

### Changed

- Reviewed the Dockerfile and merged both images into one, running the GUI.

### Fixed

- Fixed distort() functions which swapped x/y co-ordinates causing errors
  for non-spherical sources.

## [2.2.1] - 2023-07-04

### Added

- New github workflow for regression test.

### Changed

- Simplified workflows using actions.

### Fixed

- Fixed image artifacts caused by losing remaining rows in parallelDistort().
- Bugfixes to make it work on Windows and MacOS.
  This includes making destructors virtual.

## [2.2.0] - 2023-07-03

### Added

- Added options to generate data set with roulette amplitudes from datagen.py
- New lens model and python script allowing the specification of the lens only
  in terms of roulette amplitudes.
- New github workflows, including a release workflow.

### Changed

- Refactored to decouple the simulation model (roulette and ray trace)
  from the Lens model (currently just SIS and a sampled version).
- Removed the unused centreMode code in the C++ library.

### Fixed

- Speeded up image centring.
- Fixed an image artifact caused by drawing light from a fractional pixel
  just outside the boundary of the source image.
  This seems to remove non-deterministic effects as well.


## [2.1.0] - 2023-03-28

### Added

- Support for sampled lens models both using the Roulette formalism
  and calculating pixel for pixel.
- New PsiFunctionLens defining the lens in terms of computational 
  definitions of the lensing potential (psi) and its derivatives.
- New test suite to compare different implementations of 
  similar models, such as eact and roulette point mass,
  sampled and functional SIS, and SIS with and without rotation
- Export of psi and kappa maps for some lens models.
  The python script makes 3D surface plot of these maps.

### Changed

- Cleaned up code to make variable names more consistent with 
  mathematical papers
- Refactoring, using a Lens class separate from the LensModel

### Fixed

- Several unfortunate uses of integers and single-precision floats
  have been changed to double for the sake of precision.
- Fixed centring of image for coloured sources

## [2.0.3] - 2023-03-20

### Added

- Test framework to compare output images.

### Fixed

- Integer division in c_p/c_m in SphereLens changed to floating point. 

## [2.0.2] - 2023-02-22

### Added

- Support for more than 50 terms (nterms>50).

### Changed

- Removed the superfluous variable GAMMA (= einsteinR/2) in C++;
  the variable g in the amplitudes is now equal to einsteinR.

### Fixed

- More comments in the amplitudes.py script (previously Amplitudes_gen.py)

## [2.0.1] - 2023-02-08

### Added

- Github actions to build library for MacOS, Linux, and Windows. 

### Changed

### Fixed

- Polar Co-ordinates in CLI tool.
- Cleaned up build configuration to work on Windows and MacOS.

## [2.0.0] - 2022-12-19

New release prepared for u/g project Spring 2023.
This is the release logged.
Notably, it introduces the CLI and GUI tools implemented in Python.

