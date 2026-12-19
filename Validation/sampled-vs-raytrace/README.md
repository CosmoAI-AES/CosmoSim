# Sampled vs. non-sampled raytrace

## Purpose

The `--sampled` option replaces the analytic lens potential by a
**sampling of ψ on the image raster** (`SampledPsiFunctionLens`):
ψ is evaluated on the `--imagesize`² grid, and the deflection
(ψX, ψY) is computed by discrete Sobel gradients of the sampled grid
instead of the analytic derivative.  This is the path taken for
sampled input data (e.g. simulated or observed ψ maps) and is
exercised by the `RegressionTest/sampled-raytrace` regression test.

In **Raytrace** mode the sampled candidate is exact physics up to the
discretisation error of the sampling grid, which is O(h²) in the grid
spacing h and is uniformly distributed over the raster.  This test
therefore validates that the discretisation leaves the images
essentially unchanged: the sampled and the analytic raytraced images
must agree over the **whole raster** — no mask is needed, since
there is no series that diverges anywhere.

## Criterion

The test fails if the relative norm — the Euclidean distance
divided by the pixel count, as reported by
`bin/compare.py` — exceeds

    relnorm > 0.001

on any image.  On the present dataset (see below) the observed
maximum is 5.8e-4 (`sis-t15`, a point-source triangle system; the
near-centred sources of the `sies*` family, which probe the steep
potential at the lens centre, follow at 4.5e-4).  The bound
therefore has a margin of about 1.7.  A gross defect — a wrong
gradient sign or scaling, or a shifted frame — produces norms of a
different order of magnitude and is caught with certainty.

## Dataset and provenance

The test uses the shared 82-system dataset, `../dataset.csv` (the
legacy SIS and SIE test grids: the `sie*`, `sies*`, `sis*` families
and the `sisg*` family from `LegacyTest/sis.csv`; see `../README.md`
for its composition and provenance).  It supersedes the cross-backend
consistency checks of `LegacyTest/SIS` and `LegacyTest/SIE` (v3.0
era), which compared the sampled and non-sampled raytracing
configurations (`pss` vs `rs`) of the named simulators on the same
grids.  The roulette counterpart of this test — the sampled
amplitudes vs the analytic ones — is `../sampled-vs-roulette/`.

## Usage

`./test.sh` from this directory, or
`sh Validation/sampled-vs-raytrace/test.sh` from the repository root.
The script locates the repository root itself.  By default all 82
systems are simulated; set `MAXCOUNT=N` to limit the run to the first
N systems (a quick check, e.g. `MAXCOUNT=12`).  The limit is
implemented by the script itself (the simulator's `--maxcount`
option applies to the resim path only).

The final report is also written to `test.log` in this directory.
The commands being compared are stated in `validation.conf` in this
directory; the simulation, comparison, montage, and reporting
skeleton is provided by the shared driver `bin/validation.sh`.
For each image a montage (actual | analytic / sampled | diff) is
written to `montage/`, in the same way as the other validation
tests; this requires ImageMagick, and the montage step is skipped
with a message if it is not installed.
