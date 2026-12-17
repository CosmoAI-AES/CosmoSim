# Roulette resimulation, centred images, xireference mode

## Purpose

This test validates the default (`--xireference`) roulette pipeline —
amplitudes evaluated at the **apparent position**, resimulation
drawing around the reference point stored in the CSV (`xiX`/`xiY`) —
against **exact raytracing**, in the same way as
`../resim-no-xireference/` validates the other mode:

1. **Raytrace** — exact images of the same systems (`Raytrace/`,
   uncentred; centred in step 5).
2. **One-step roulette** (`Onestep/`), uncentred — provides the
   series' own truncation error (see below).
3. **One-step roulette with `--centred`**, exporting the amplitudes
   (`amps-single.csv`, `amps-cluster.csv`); the images drawn in this
   step are *not* used as the reference.
4. **Resimulation** from the CSV with the `RouletteRegenerator`
   (`Resim/`).
5. **Masked comparison** of the resimulated and raytraced images.

Together the two tests (`resim-centred/` and
`resim-no-xireference/`) validate both amplitude export paths on the
same systems.  The export/import round trip itself — without
reference to exact physics — is validated by `../resim/`.

## The dataset and centring

The test uses the dataset of `../resim/` (`dataset.csv` and
`clusters.csv`): 17 systems with arbitrary lens and source
positions — plain lenses (at the origin, sources anywhere) and
multi-lens clusters — covering SIS, Point Mass, and SIE lenses and
Gaussian, Sérsic, and triangle sources.  The images are centred
**after simulation** with `--centred`, which shifts the raster so
that the centre of light sits at the image centre.  The centre of
light `c1` is exported as `centreX`/`centreY` (absolute planar
coordinates) and the apparent position relative to it as
`xiX`/`xiY`, so the resimulator can draw the centred image from the
CSV alone; the comparison shifts the raytraced image by `-c1` to
the same frame.  Note that the centre of light generally differs
from the apparent position ν, so after centring the convergence
ring is *not* centred in the frame; its position is read from the
CSV.

## The convergence ring and masking

The roulette series around the reference point converges within the
distance to the nearest singularity of the lens potential — the
lens centre — i.e. within

    R = |lens − ν|     (the convergence ring)

where ν = `centreX/Y + xiX/Y` from the exported CSV and the lens
positions come from the dataset (plain lenses sit at the origin;
cluster members are listed in the cluster string).  Outside the
ring the truncated series produces artefacts by construction, so
the comparison is masked to the interior of the ring.  The ring
actually used is drawn on the difference image, so the montage
(`Raytrace | diff | Resim`) shows the compared region at a glance.

## Criterion

Inside the ring, the difference between resimulation and exact
raytracing is dominated by the **truncation error of the n=8 series
itself**, which varies by two orders of magnitude between systems
(about 2e-3 for `cl04` to 3.4e-1 for `dbl02`, whose images lie near
the convergence boundary).  A single absolute bound would either
fail honest systems or be too loose to catch real defects.  The
test therefore computes, for each system, the one-step series'
own error against raytracing, `T` (in the same mask), and fails if
the resim error `E` exceeds

    E > max(2·T, 0.025)

(norm of the difference divided by the pixel count, as in
`RegressionTest/bin/compare.py`).  The floor catches gross
misplacement (wrong frame bookkeeping in the centred export) on
weakly lensed systems where `T` is negligible; the factor 2 allows
for the different sampling grid of the resimulated raster.  A
radial profile (relnorm within 0.5R … 1.0R) is printed in the test
log and shows the deterioration towards the ring boundary.

## Usage

`./test.sh` from this directory, or
`sh Validation/resim-centred/test.sh` from the repository root.
The script locates the repository root itself.  The final report is
also written to `test.log` in this directory.  ImageMagick is used
for the montage if installed; the montage step is skipped with a
warning otherwise.
