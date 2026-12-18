# Testing

## Testing tools

+ compareimages.sh - regression-test driver: compares today's images
  (date-named directory) against a stored baseline using compare.py,
  writing difference images to diff/.  Exit status is the verdict.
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

## Test suits

There are three sets of tests included with the source.

- Validation directory.  Validation tests check internal consistency, 
  usually by comparing two different simulation modes against each other.
- RegressionTest directory.  The regression test compare output to stored
  output from previous versions and check for changes.
- Test directory with exploratory tests which require manual validation.  

