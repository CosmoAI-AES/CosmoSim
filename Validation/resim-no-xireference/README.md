# Roulette resimulation, no-xireference mode

## Purpose

The `--no-xireference` mode is the ML data-generation path: the
roulette amplitudes are evaluated at the **image centre** instead of
at the apparent position, so that a network can be trained from
amplitudes and offsets without a per-object reference point.  This
path is not covered by the regression tests.

This test validates the full pipeline — amplitude export and
resimulation from CSV — against **exact raytracing**:

1. **Raytrace** — exact images of the same systems (`Raytrace/`).
2. **One-step roulette** with `--no-xireference`, exporting the
   amplitudes (`amps.csv`); the images drawn in this step are *not*
   used as the reference (see below).
3. **Resimulation** from the CSV with `--no-xireference` (`Resim/`).
4. **Masked comparison** of the resimulated and raytraced images.

## The centred dataset

The test uses the shared centred dataset `../dataset-centred.csv`
(the same dataset as `../resim/`, so the two tests validate the same
systems in the two modes).  Each system is centred: the lens is
placed off-origin and the source position is chosen as
η = −∇ψ(0), which makes the origin — the image centre — a solution of
the lens equation.  The primary image and hence the roulette
reference point (ν) therefore coincides with the image centre, and
the (0,0)-referenced amplitudes exported in no-xireference mode
describe the drawn image.  `../generate-centred.py` re-derives and
verifies the construction.

The dataset covers SIS, Point Mass, and SIE lenses (several axis
ratios and orientations), placed off-origin through one-member
cluster strings (the only way to offset the lens centre in the CLI;
`../cluster-vs-singleton/` validates that one-member clusters are
pixel-identical to plain lenses).  There are no multi-lens clusters
in this dataset.  The sources are Gaussian spheres and ellipsoids,
Sérsic spheres and ellipsoids, and a triangle.

## The convergence ring and masking

The roulette series is expanded around the reference point ν (the
apparent position), which for this dataset coincides with the image
centre.  The series converges within the distance from the reference
point to the nearest singularity of the lens potential — the lens
centre — i.e. within radius

    R = |lens − ν|     (the convergence ring)

where ν is read from the exported CSV (`xiX`/`xiY`) and the lens
position from the dataset.  Outside the ring the truncated series
produces artefacts (relnorm up to 7e-2), so the comparison is masked
to the interior of the ring.  The ring actually used is drawn on the
difference image, so the montage (`Raytrace | diff | Resim`) shows
the compared region at a glance.

Within the ring, the difference between resimulation and exact
raytracing is the truncation error of the n=8 series (plus the ≤0.02
fix-point residual of ν).  Measured values (norm of the difference
divided by the pixel count, as in `RegressionTest/bin/compare.py`):
all images below 1e-2 except `sis02` at about 1.9e-2 near the ring
boundary.  The test fails if the masked relnorm exceeds **0.025**.
A radial profile (relnorm within 0.5R … 1.0R) is printed in the test
log and shows the deterioration towards the ring boundary.

## Why raytrace is the reference

The C++ backend always draws the one-step image with the apparent
position as reference (`SimulatorModel::updateApparentAbs()`
unconditionally calls `setNu`), regardless of `--no-xireference`.
For the centred systems ν ≈ (0,0), so this is *almost* consistent
with the exported amplitudes — but the reference differs by up to
0.02 (the fix-point threshold), and for general (uncentred) systems
the drawn image and the exported centre-referenced amplitudes are
mutually inconsistent (documented in the git history of this test
and in `Validation/README.md`).  Comparing against exact raytracing
instead makes the test a true validation of the exported data.

## Usage

`./test.sh` from this directory, or
`sh Validation/resim-no-xireference/test.sh` from the repository
root.  The script locates the repository root itself.  ImageMagick
is used for the montage if installed; the montage step is skipped
with a warning otherwise.
