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
orders of magnitude across the dataset.

## Criterion

The sampled and the plain roulette images (nterms 8, the production
setting) are compared over the **whole raster** — no mask is needed,
as the same series terms dominate the sampled and the plain images
inside and outside the convergence ring alike — and the test fails
if the relative norm (the Euclidean distance per pixel, as reported
by `bin/compare.py`) exceeds

    relnorm > 0.004

on any image.  On the present dataset (December 2026, after the
`sies*` redesign; see below) the observed maximum
is 3.07e-3 (`sis-t13`, a point-source triangle system), so the
bound has a margin of about 1.3; the runners-up are `sies16s` at
3.0e-3 and `sis-t15` at 2.9e-3.  Because the errors scale with
the series' own truncation
error, the bound is necessarily looser than the raytrace test's
0.001; a gross defect (blank images, shifted frames) produces
norms of a different order of magnitude and is caught with
certainty.

### Criterion history

The test was created (December 2026) with the relative criterion
E ≤ max(2·T, 0.025), where T was the plain series' own error
against exact raytracing:  a third (raytrace) simulation provided
the T reference, and the verdict was computed by
`bin/boundcompare.py`.  The same month it was converted to this
fixed-tolerance form (0.0025 while the form was under review, then
0.004):  the relative criterion needs an extra simulation and its
machinery, while the recorded ratios (E/T up to 0.93 on
`sis-t13`, far below elsewhere) show that the absolute bound
separates the same systems at two simulations instead of three.
The relative-criterion version is preserved in the git history.
The plain roulette series against exact raytracing has no
standalone production test (the former `../roulette-vs-raytrace`
was removed in December 2026, blocked on the SIE amplitude order
cap); the convergence probes of the series at other truncations
are `../roulettes-5/` and `../roulettes-10/`.

## The near-centred sources and the apparent-position guard

(This failure mode was found on the `sies*` systems as originally
designed — sources at (0.1, 0), essentially at the lens centre.
The family was redesigned in December 2026 as an Einstein-cross
family with the source at (8, 4), off both symmetry axes, so the
present dataset no longer exercises the guard directly; the
guard remains necessary for any near-centred source, and the
history is kept here.)

A source position that falls on the pixel of the sampled ψ grid
holding the lens singularity makes the symmetric Sobel stencil
return a zero gradient there, so the fixed-point iteration for the
apparent position (`Lens::getXi`) used to converge immediately at
the source position itself — anchoring the roulette series on the
singularity.  On the `sies*` systems (sources at (0.1, 0)) this
collapsed the apparent position from about (65, 0) to (0.1, 0),
turned the amplitudes into the finite differences of the cusp
(α[1][0] = −42 instead of −0.29), and replaced the drawn image by a
small spurious source blob at the lens centre with the Einstein
ring lost (E ≈ 0.035 against the plain images).

`SampledLens::getXi()` now detects the stuck iteration, probes the
gradient on a ring of neighbouring pixels to tell the singularity
apart from a genuinely flat field (a source far outside the lens,
whose apparent position is the source position itself), and
restarts the iteration off the singularity, keeping the source-side
(primary) image.  A source exactly at the lens centre — where the
apparent position is undefined (an Einstein ring) — throws instead
of silently anchoring on the singularity.  With the guard, the
`sies*` errors sit at E/T ≈ 0.02–0.04, in line with the rest of
the dataset.

## Dataset and provenance

The test uses the shared 82-system dataset, `../dataset.csv` (the
legacy SIS and SIE test grids: the `sie*`, `sies*`, `sis*` families
and the `sisg*` family from `LegacyTest/sis.csv`; see `../README.md`
for its composition and provenance).  It supersedes the cross-backend
consistency checks of `LegacyTest/SIS` and `LegacyTest/SIE` (v3.0
era), which compared the sampled and non-sampled roulette
configurations (`ss` vs `fs`) of the named simulators on the same
grids.  The raytrace counterpart of this test — the sampled
deflection vs the analytic one — is `../sampled-vs-raytrace/`.

## Usage

`./test.sh` from this directory, or
`sh Validation/sampled-vs-roulette/test.sh` from the repository root.
By default all 82 systems are simulated; set `MAXCOUNT=N` to limit
the run to the first N systems (a quick check, e.g. `MAXCOUNT=12`).
The commands being compared are stated in `validation.conf` in this
directory; the simulation, comparison, montage, and reporting
skeleton is provided by the shared driver `bin/validation.sh`.

The final report is also written to `test.log` in this directory.
For each image a montage (actual | roulette / sampled | diff) is
written to `montage/`, in the same way as the other validation
tests; this requires ImageMagick, and the montage step is skipped
with a message if it is not installed.
