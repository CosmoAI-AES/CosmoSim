# Roulette resimulation, centred images, no-xireference mode

## Purpose

The `--no-xireference` mode is the ML data-generation path: the
roulette amplitudes are evaluated at the **image centre** instead of
at the apparent position, so that a network can be trained from
amplitudes and offsets without a per-object reference point.  For a
lens at the origin the image centre is the lens singularity, where
the series does not exist.  The test therefore centres the image on
the **centre of light** after simulation (`--centred`):  in the
centred frame the reference point is the centre of light `c1`, the
lens has moved off the origin, and the exported amplitudes are
finite.  The full pipeline — amplitude export and resimulation from
CSV — is validated against **exact raytracing**:

1. **One-step roulette with `--no-xireference --centred`**
   (preparation), exporting the amplitudes
   (`amps-dataset.csv`); the images drawn in this step are *not*
   used, only the CSV.
2. **One-step roulette** at the native (apparent-position) anchor,
   uncentred (reference) — provides the series' own truncation
   error T (see below).
3. **Raytrace** — exact images of the same systems (baseline,
   uncentred; the comparison shifts them by `-c1` in memory and
   writes colour copies of the shifted baselines to
   `Raytrace-centred/` for the montages — the baseline files
   themselves are never modified).
4. **Resimulation** from the CSV with `--no-xireference` (test).
5. **Masked comparison** of the resimulated and raytraced images.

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
`centreY` (absolute planar coordinates).  In no-xireference mode the
amplitudes are anchored at `c1`; the exported `offsetX`/`offsetY` is
the offset of the actual source from the source point corresponding
to `c1` — `c1 − ∇ψ(c1) − η` — which the resimulator needs to place
the source (`Resim.initSim`).  (Before this was fixed, the offset
was evaluated at the apparent position, where it is identically
zero, and the resimulated images were displaced by up to tens of
pixels.)

The resimulator draws around the origin in the centred frame, so
the comparison shifts the raytraced image by `-c1` to the same
frame — in memory, writing colour copies of the shifted baselines
to `Raytrace-centred/` for the montages (the baseline files
themselves are never modified; until December 2026 the comparison
rewrote them in place from a greyscale copy, which greyed out the
colour triangle sources).  Note that the centre of light generally
differs from the apparent position ν, so the convergence ring is
*not* centred in the frame in the companion test
`../resim-centred/`; here the reference point `c1` is the frame
centre by construction.

## The convergence ring and masking

The roulette series around the reference point `c1` converges within
the distance to the nearest singularity of the lens potential — the
lens centre — i.e. within radius

    R = |lens − c1|     (the convergence ring)

where `c1` is read from the exported CSV and the lens positions
come from the dataset (plain lenses sit at the origin).  Outside
the ring the truncated series produces artefacts by construction,
so the comparison is masked to the interior of the ring.  The ring
actually used is drawn on the difference image, so the montage
(actual | raytrace-centred / resim | diff) shows the compared
region at a glance.

## Criterion

Inside the ring, the difference between resimulation and exact
raytracing is dominated by the **truncation error of the n=8
series**, which varies by orders of magnitude between systems.  A
single absolute bound would either fail honest systems or be too
loose to catch real defects.  The test therefore computes, for each
system, the one-step series' own error against raytracing at its
native (apparent-position) anchor, `T` (in the same mask), and
fails if the resim error `E` exceeds

    E > max(2·T, 0.025)

(norm of the difference divided by the pixel count, as in
`bin/compare.py`).  Anchoring the series at the centre of light
instead of the apparent position changes the truncation error by
less than the factor 2 on the present dataset — this is precisely
the property that makes the ML mode viable.  The floor catches gross
misplacement (e.g. wrong source offsets, as produced by the offset
bug described above) on weakly lensed systems where `T` is
negligible.  A radial profile (relnorm within 0.5R … 1.0R) is
printed in the test log.

## Why raytrace is the reference

The C++ backend always draws the one-step image with the apparent
position as reference (`SimulatorModel::updateApparentAbs()`
unconditionally calls `setNu`), regardless of `--no-xireference`;
for uncentred systems the drawn image and the exported
centre-referenced amplitudes are therefore mutually inconsistent
(an architectural gap, documented in `Validation/README.md`).
Comparing against exact raytracing — with the resimulator doing
the drawing from the exported data — makes the test a true
validation of the exported data.

## Usage

`./test.sh` from this directory, or
`sh Validation/resim-no-xireference/test.sh` from the repository
root.  By default all 12 systems are simulated; set `MAXCOUNT=N`
to limit the run to the first N systems.  The commands being
compared are stated in `validation.conf` in this directory; the
simulation, comparison, montage, and reporting skeleton is
provided by the shared driver `bin/validation.sh` (the resimulation
reads the amplitudes file that the preparation step exports).  The
final report is also written to `test.log`; the -c1 shifted baseline
copies go to `Raytrace-centred/`, and montages (actual |
raytrace-centred / resim | diff, with the convergence ring marked)
go to `montage/` (requires ImageMagick; skipped with a message if
it is not installed).
