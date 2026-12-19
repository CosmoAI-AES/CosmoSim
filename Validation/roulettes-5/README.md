# Roulette series vs. exact raytracing, nterms 5 — convergence probe

## Purpose

The truncated roulette series approximates exact raytracing
**within the convergence ring** around the reference point
(radius |lens − ν| in the default `--xireference` mode); outside
the ring it diverges **by construction**.  This test compares the
roulette images truncated at **nterms 5** against exact raytracing
over the **whole raster, unmasked**, with a fixed tolerance — a
deliberately simple sibling of the masked production validation
(`../roulette-vs-raytrace/`, nterms 8).

## Criterion and expected behaviour

The test fails if the relative norm (Euclidean distance per pixel,
as reported by `bin/compare.py`) exceeds

    relnorm > 0.004

(the bound of `../sampled-vs-roulette/`, chosen so the unmasked
roulette-vs-raytrace comparisons stay comparable) on any image.
The norm measures the sum of two very different contributions: the
series' truncation error inside the convergence ring, and the
built-in divergence outside it.  A coarse series is expected to
exceed the bound on many systems — that is what convergence means —
so the verdict is expected to fail; the run is a probe of the
series' convergence, and the recorded numbers (in `test.log`) are
the deliverable.

On the recorded run (December 2026) the bound is exceeded on **77
of the 82 images**; the whole-raster norms span 1.1e-3 to 4.8e-2
(median 2.0e-2), the maxima set by the outside-ring divergence
rather than the truncation.  The production setting (nterms 8) is
validated with the meaningful (masked) criterion by
`../roulette-vs-raytrace/`; the masked exploratory comparison of
several truncations is `Test/roulette-vs-raytrace/`.

## Dataset

The 82-system dataset of `../roulette-vs-raytrace/` (see the
README of that test).

## Usage

`./test.sh` from this directory, or
`sh Validation/roulettes-5/test.sh` from the repository root.
By default all 82 systems are simulated; set `MAXCOUNT=N` to limit
the run to the first N systems.  The commands being compared are
stated in `validation.conf`; the simulation, comparison, montage,
and reporting skeleton is provided by the shared driver
`bin/validation.sh`.  The final report is also written to
`test.log`; montages (actual | raytrace / roulette | diff) go to
`montage/` (requires ImageMagick; skipped with a message if it is
not installed).
