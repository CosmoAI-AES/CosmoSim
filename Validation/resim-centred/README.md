# Roulette resimulation, centred systems, xireference mode

## Purpose

This test validates the default (`--xireference`) roulette pipeline —
amplitudes evaluated at the **apparent position**, resimulation
drawing around the reference point stored in the CSV (`xiX`/`xiY`) —
against **exact raytracing**, in the same way as
`../resim-no-xireference/` validates the other mode:

1. **Raytrace** — exact images of the same systems (`Raytrace/`).
2. **One-step roulette** (xireference mode), exporting the
   amplitudes (`amps.csv`); the images drawn in this step are *not*
   used as the reference.
3. **Resimulation** from the CSV with the `RouletteRegenerator`
   (`Resim/`).
4. **Masked comparison** of the resimulated and raytraced images.

Together the two tests (`resim-centred/` and
`resim-no-xireference/`) validate both amplitude export paths on the
same systems.  The export/import round trip itself — without
reference to exact physics — is validated by `../resim/`.

## The centred dataset

The test uses the shared centred dataset `../dataset-centred.csv`:
each lens is placed off-origin and the source position is chosen as
η = −∇ψ(0), which makes the image centre a solution of the lens
equation, so that the primary image and hence the roulette reference
point (ν) coincides with the image centre (see
`../generate-centred.py`).  For these systems the two reference
conventions (apparent position and image centre) nearly coincide,
which is what makes the no-xireference export meaningful.

The dataset covers SIS, Point Mass, and SIE lenses (several axis
ratios and orientations), placed off-origin through one-member
cluster strings (the only way to offset the lens centre in the CLI;
`../cluster-vs-singleton/` validates that one-member clusters are
pixel-identical to plain lenses).  There are no multi-lens clusters.
The sources are Gaussian spheres and ellipsoids, Sérsic spheres and
ellipsoids, and a triangle.

## The convergence ring and masking

As in `../resim-no-xireference/`, the roulette series around the
reference point converges within the distance to the nearest
singularity of the lens potential — the lens centre — i.e. within

    R = |lens − ν|     (the convergence ring)

where ν is read from the exported CSV and the lens position from the
dataset.  The comparison is masked to the interior of the ring; the
ring is drawn on the difference image, so the montage
(`Raytrace | diff | Resim`) shows the compared region at a glance.
Within the ring, the difference is the truncation error of the n=8
series.  The test fails if the masked relnorm (norm of the
difference divided by the pixel count, as in
`RegressionTest/bin/compare.py`) exceeds **0.025**; a radial profile
(relnorm within 0.5R … 1.0R) is printed in the test log.

## Usage

`./test.sh` from this directory, or
`sh Validation/resim-centred/test.sh` from the repository root.
The script locates the repository root itself.  ImageMagick is used
for the montage if installed; the montage step is skipped with a
warning otherwise.
