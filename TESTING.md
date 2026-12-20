# Testing

## Testing tools

+ compareimages.sh - regression-test driver: compares today's images
  (date-named directory) against a stored baseline using compare.py,
  writing difference images to diff/.  Exit status is the verdict.
+ comparetest.sh - dispatcher for the regression-test comparison
  step: compareimages.sh for image-based tests, csvcompare.py for
  CSV-output tests (rouletteoutput), decided by what baseline.config
  names.  Used by the regressiontest workflow, the cibuildwheel test
  driver, and the per-test Makefiles alike.
+ csvcompare.py - comparison of two CSV files (roulette amplitudes):
  a numeric cell matches if it agrees with the baseline within a
  tolerance (1e-12) of the row's largest amplitude - the physical
  scale of the system.  A byte-exact comparison could only pass on
  the build that generated the baseline (compilers round the same
  computation differently in the last ulp, issue #185), and a
  relative tolerance is defeated by the ill-conditioned high-order
  amplitudes, whose cancellation-noise residuals (e.g. 0.0 vs
  1.4e-14) are relatively arbitrary across compilers (issue #262).
+ compare.py - pixel comparison of two images or two image directories;
  fails when the relative norm (Euclidean distance per pixel) exceeds a
  tolerance (-t).  Writes difference images and, optionally, per-image
  statistics.  Used by the Validation tests.
+ config.sh - environment setup for the regression-test scripts
  (makeimages, compareimages, montageimages): sources env.sh, rebuilds
  and reinstalls the binaries when COSMOSIM_DEVELOPING=yes, and reads
  baseline.config / local.config.
+ env.sh - shared setup sourced by the Validation/Test scripts and by
  config.sh: locates the repository root, sets PYTHONPATH and the
  interpreter (testing venv, or a PATH fallback with a warning), and
  detects the ImageMagick command (CONVERT).
+ makeimages.sh - generate the regression-test images into a date-named
  directory by running the simulator (default -Z 400); a
  ./makeimages.sh in the test directory overrides the default run.
+ maskedcompare.py - comparison of a candidate image set against exact
  raytracing, masked to the interior of the convergence ring; fails if
  the candidate error exceeds max(factor*T, floor), T being the series'
  own truncation error against the same baseline.  Draws the ring on
  the difference images.
+ montage.sh - compose image panels into a row-major grid with
  ImageMagick's +append/-append; the building block for one montage.
+ montageimages.sh - regression-test montages (baseline | diff | new)
  for every image in diff/, via montage.sh.
+ runtest.sh - the single entry point of the self-contained
  (non-image) regression tests, amplitudes and rouletteoutput: one
  invocation whose exit status is the verdict, with *.status files
  as the evidence.  Used by hand, by the regressiontest workflow,
  and by the cibuildwheel test driver alike, on Linux, macOS, and
  Windows (Git Bash) - so no test needs per-test special cases in
  the workflows (issue #265).

## Test suits

There are three sets of tests included with the source.

- Validation directory.  Validation tests check internal consistency, 
  usually by comparing two different simulation modes against each other.
- RegressionTest directory.  The regression test compare output to stored
  output from previous versions and check for changes.
- Test directory with exploratory tests which require manual validation. 

## Wheel testing (cibuildwheel)

Every wheel built by cibuildwheel (the `cibuildwheel` workflow) is
tested after it is built: cibuildwheel installs the wheel with all
its dependencies into a fresh virtual environment and runs
`bin/cibw_test.py` as the test command (see `pyproject.toml`).
This runs on Linux, macOS and Windows, so the tests are applied to
every artifact, as called for in issue #185.

+ cibw_test.py - test driver: a smoke check (import and tiny render
  against the installed wheel), then the validation tests
  (Validation/) and the regression tests (RegressionTest/) via the
  same shell scripts as the `regressiontest` workflow.  On Windows
  the scripts run under Git Bash.  Per-wheel results (summaries,
  logs, difference images) are written to cibw-test-results/.

A smoke or validation failure fails the wheel build and therefore
blocks deployment; regression failures do too by default
(`COSMOSIM_TEST_REGRESSION=hard`).  `soft` and `off` are available
as temporary overrides while debugging.  `COSMOSIM_TEST_DIRS` can
restrict the run to named test directories, and
`COSMOSIM_TEST_EXCLUDE` skips named ones (default: none).

The scripts test the installed wheel rather than the source tree
when `COSMOSIM_TEST_INSTALLED` is set; `cibw_test.py` sets this for
all child processes, and `bin/env.sh` then leaves `PYTHONPATH` alone
so `src/` does not shadow the installed package.  Free-threaded and
i686 wheels are built but not tested (see `pyproject.toml`).

To test one wheel locally, e.g.:

    CIBW_BUILD=cp313-manylinux_x86_64 python -m cibuildwheel --output-dir wheelhouse

(requires Docker; see the cibuildwheel documentation). 

