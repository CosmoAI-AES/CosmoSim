# Roulette series vs. exact raytracing, nterms 10 — convergence probe

## Purpose

The truncated roulette series approximates exact raytracing
**within the convergence ring** around the reference point
(radius |lens − ν| in the default `--xireference` mode); outside
the ring it diverges **by construction**.  This test compares the
roulette images truncated at **nterms 10** against exact raytracing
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
built-in divergence outside it.  The finer truncation reduces the
inside-ring error but not the outside-ring divergence — the
highest-order terms dominate far from the reference point, and
nterms 10 has more of them than nterms 8 — so whether the
whole-raster norm improves over the recorded nterms-8 errors
(8.4e-4–4.8e-2) is an empirical question that this probe answers.

On the recorded run (December 2026) the bound is exceeded on **70
of the 82 images**; the whole-raster norms span 7.7e-4 to 4.8e-2
(median 1.7e-2).  The minimum and median improve on the nterms-5
probe (1.1e-3 / 2.0e-2), but the maximum is unchanged and matches
nterms 8:  the outside-ring divergence, not the truncation, sets
the whole-raster norm on the strongly lensed systems.  The
production setting (nterms 8) is validated with the meaningful
(masked) criterion by `../roulette-vs-raytrace/`; the masked
exploratory comparison of several truncations is
`Test/roulette-vs-raytrace/`.

## Dataset

The 82-system dataset of `../roulette-vs-raytrace/` (see the
README of that test).

## Usage

`./test.sh` from this directory, or
`sh Validation/roulettes-10/test.sh` from the repository root.
By default all 82 systems are simulated; set `MAXCOUNT=N` to limit
the run to the first N systems.  The commands being compared are
stated in `validation.conf`; the simulation, comparison, montage,
and reporting skeleton is provided by the shared driver
`bin/validation.sh`.  The final report is also written to
`test.log`; montages (actual | raytrace / roulette | diff) go to
`montage/` (requires ImageMagick; skipped with a message if it is
not installed).
