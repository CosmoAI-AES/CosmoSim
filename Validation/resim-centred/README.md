# Roulette resimulation, centred images, xireference mode

## Purpose

This test validates the default (`--xireference`) roulette pipeline —
amplitudes evaluated at the **apparent position**, resimulation
drawing around the reference point stored in the CSV (`xiX`/`xiY`) —
against **exact raytracing**, in the same way as
`../resim-no-xireference/` validates the other mode:

1. **One-step roulette with `--centred`** (preparation), exporting
   the amplitudes (`amps-dataset.csv`); the images drawn in this
   step are *not* used, only the CSV.
2. **One-step roulette**, uncentred (reference) — provides the
   series' own truncation error T (see below).
3. **Raytrace** — exact images of the same systems (baseline,
   uncentred; the comparison shifts them by `-c1` in memory and
   writes colour copies of the shifted baselines to
   `Raytrace-centred/` for the montages — the baseline files
   themselves are never modified).
4. **Resimulation** from the CSV with the `RouletteRegenerator`
   (test).
5. **Masked comparison** of the resimulated and raytraced images.

Together the two tests (`resim-centred/` and
`resim-no-xireference/`) validate both amplitude export paths on the
same systems.  The export/import round trip itself — without
reference to exact physics — is validated by `../resim/`.

## The dataset and centring

The test uses the 12-system dataset of `../resim/` (`dataset.csv`):
plain lenses (at the origin, sources anywhere), covering SIS, Point
Mass, and SIE lenses and Gaussian, Sérsic, and triangle sources.
Until December 2026 it also ran on the cluster systems of
`../resim/clusters.csv`; the clusters were dropped when the test
moved onto the shared driver, and no resim test now covers cluster
lenses (cluster superposition without resimulation is covered by
`cluster-raytrace/` and `cluster-roulette/`).

The images are centred **after simulation** with `--centred`, which
shifts the raster so that the centre of light sits at the image
centre.  The centre of light `c1` is exported as `centreX`/
`centreY` (absolute planar coordinates) and the apparent position
relative to it as `xiX`/`xiY`, so the resimulator can draw the
centred image from the CSV alone; the comparison shifts the
raytraced image by `-c1` to the same frame — in memory, writing
colour copies of the shifted baselines to `Raytrace-centred/` for
the montages.  (Until December 2026 the comparison instead rewrote
the baseline files in place, from a greyscale copy — which greyed
out and shifted the stored baselines of the colour triangle
sources; the originals are now left untouched.)  Note that the
centre of light generally differs from the apparent position ν, so
after centring the convergence ring is *not* centred in the frame;
its position is read from the CSV.

## The convergence ring and masking

The roulette series around the reference point converges within the
distance to the nearest singularity of the lens potential — the
lens centre — i.e. within

    R = |lens − ν|     (the convergence ring)

where ν = `centreX/Y + xiX/Y` from the exported CSV and the lens
positions come from the dataset (plain lenses sit at the origin).
Outside the ring the truncated series produces artefacts by
construction, so the comparison is masked to the interior of the
ring.  The ring actually used is drawn on the difference image, so
the montage (actual | raytrace-centred / resim | diff) shows the
compared region at a glance.

## Criterion

Inside the ring, the difference between resimulation and exact
raytracing is dominated by the **truncation error of the n=8 series
itself**, which varies by orders of magnitude between systems.  A
single absolute bound would either fail honest systems or be too
loose to catch real defects.  The test therefore computes, for each
system, the one-step series' own error against raytracing, `T` (in
the same mask), and fails if the resim error `E` exceeds

    E > max(2·T, 0.025)

(norm of the difference divided by the pixel count, as in
`bin/compare.py`).  The floor catches gross misplacement (wrong
frame bookkeeping in the centred export) on weakly lensed systems
where `T` is negligible; the factor 2 allows for the different
sampling grid of the resimulated raster.  A radial profile (relnorm
within 0.5R … 1.0R) is printed in the test log and shows the
deterioration towards the ring boundary.

## Usage

`./test.sh` from this directory, or
`sh Validation/resim-centred/test.sh` from the repository root.
By default all 12 systems are simulated; set `MAXCOUNT=N` to limit
the run to the first N systems.  The commands being compared are
stated in `validation.conf` in this directory; the simulation,
comparison, montage, and reporting skeleton is provided by the
shared driver `bin/validation.sh` (the resimulation reads the
amplitudes file that the preparation step exports).  The final
report is also written to `test.log`; the -c1 shifted baseline
copies go to `Raytrace-centred/`, and montages (actual |
raytrace-centred / resim | diff, with the convergence ring marked)
go to `montage/` (requires ImageMagick; skipped with a message if
it is not installed).
