# Sampled vs. non-sampled roulette

## Purpose

In **Roulette** mode, `--sampled` replaces the analytic roulette
amplitudes by **amplitudes calculated from the sampled ψ grid**
(`SampledLens::calculateAlphaBeta`): the α and β coefficient grids
are obtained by repeated discrete Sobel gradients of the sampled
potential and read off at the reference point.  This is the path
taken for sampled input data and is exercised by the
`RegressionTest/sampled-roulette` regression test.

The discretisation perturbs the series coefficients.  The
perturbation is dominated by the highest-order terms — the same
terms that dominate the series' own truncation error — and
therefore scales with the truncation error, which varies by two
orders of magnitude across the dataset.  A single absolute bound is
not meaningful, so the test uses the relative criterion of
`../resim-centred` and `../roulette-vs-raytrace` — but **without the
convergence-ring mask**: both errors below are dominated by the
same series terms inside and outside the ring alike, so no mask is
needed for validation.

## Criterion

Let E be the error of the **sampled** roulette images against the
plain roulette images (nterms 8, the production setting), and T the
plain series' own error against **exact raytracing**, both measured
over the whole raster as the norm of the difference divided by the
pixel count (as reported by `bin/compare.py`).
The raytraced images are the baseline for both errors.  The test
fails if

    E > max(2·T, 0.025)

on any image.  The floor catches gross errors (blank images, shifted
frames) on weakly lensed systems where T is negligible.

On the present dataset the largest error ratios (E/T ≈ 0.9) occur
on the near-centred sources of the `sies*` family, where the series
is used to the limit of its convergence and the discretisation
perturbs the images by up to 0.9·T — within the factor two that the
2·T part of the criterion allows (margin 2.2×, the tightest in the
dataset).  Similar ratios occur on the point-source triangle
systems (`sis-t1*`), but there the 0.025 floor dominates the bound
and the margin is eight-fold.  The remaining systems are far inside
the bound.

## Dataset and provenance

The test uses the 82-system dataset of `../roulette-vs-raytrace/`,
which carries the legacy SIS and SIE test grids (`sie*`, `sies*`,
`sis*` families and the `sisg*` family from `LegacyTest/sis.csv`; see
the README of that test).  It supersedes the cross-backend
consistency checks of `LegacyTest/SIS` and `LegacyTest/SIE` (v3.0
era), which compared the sampled and non-sampled roulette
configurations (`ss` vs `fs`) of the named simulators on the same
grids.  The raytrace counterpart of this test — the sampled
deflection vs the analytic one — is `../sampled-vs-raytrace/`.

## Usage

`./test.sh` from this directory, or
`sh Validation/sampled-vs-roulette/test.sh` from the repository root.
The script locates the repository root itself.  By default all 82
systems are simulated; set `MAXCOUNT=N` to limit the run to the first
N systems (a quick check, e.g. `MAXCOUNT=12`).  The limit is
implemented by the script itself (the simulator's `--maxcount`
option applies to the resim path only).

The final report is also written to `test.log` in this directory.
The commands being compared are stated in `validation.conf` in this
directory; the simulation, comparison, montage, and reporting
skeleton is provided by the shared driver `bin/validation.sh`.
A minimal variant of this test with a fixed tolerance instead of
the relative criterion is `../sampled-vs-roulette-tolerance/`
(expected to fail; see its README).
For each image a montage (actual | roulette / sampled | diff) is
written to `montage/`, in the same way as the other validation
tests; this requires ImageMagick, and the montage step is skipped
with a message if it is not installed.
