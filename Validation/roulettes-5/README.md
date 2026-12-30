# Roulette series vs. exact raytracing, nterms 5 — convergence probe

## Purpose

The truncated roulette series approximates exact raytracing
**within the convergence ring** around the reference point
(radius |lens − ν| in the default `--xireference` mode); outside
the ring it diverges **by construction**.  This test compares the
roulette images truncated at **nterms 5** against exact raytracing
**masked to the interior of the ring** — a probe of the series'
convergence at a coarse truncation, with the same criterion as the
sibling probe `../roulettes-10/` (whose reference error is the
production truncation's, nterms 8).

## Criterion and expected behaviour

The comparison is made by `bin/maskedcompare.py`, with the ring
drawn on the difference images.  The test fails if

    E > max(2·T, 0.028)

inside the ring, where E is the nterms-5 error against exact
raytracing and T the finest available truncation's (nterms 10)
own error against the same baseline; the floor catches gross
errors on weakly lensed systems where T is negligible.  The
floor was raised from 0.025 with the sub-pixel addressing
campaign (December 2026): sies01s, at 99.6% of the old floor on
v3.6.0, moved +7% - reviewed and accepted, and the new floor
kept tight (~95% of it) so any further change re-trips the gate.
(The SIE
amplitudes define orders up to 10 only, since the fastsie
regeneration of the amplitude tables in December 2026, so
nterms 10 is the finest available reference.)

A coarse series is expected to exceed the bound on many systems —
that is what convergence means — so the verdict is expected to
fail; the masked table (E, T, bound, and the radial error profile
per system) is the deliverable.  On the recorded run (December
2026, after the `sies*` redesign) the bound is exceeded on **23 of
the 82 images** — 16 of the 28 redesigned `sies*` Einstein-cross
systems (E(5) up to 1.95 times the bound: the coarse series
struggles most on the strongly lensed crosses) and the same seven
systems as always (`sie14`, `sie21`–`sie24`, `sis01`, `sisg01`) —
with whole-ring errors E(5) spanning 2.7e-4 to 2.2e-1.  The test
is not in the CI matrix while it fails.

### History

Created December 2026 as an unmasked whole-raster probe with a
fixed tolerance (0.004):  the recorded norms (77 of 82 images above
the bound; 1.1e-3 to 4.8e-2, median 2.0e-2) demonstrated that the
unmasked norm is dominated by the outside-ring divergence rather
than the truncation — the maxima match nterms 8 and 10 — which
motivated the conversion to the masked criterion the same month.

## Dataset

The shared 82-system dataset, `../dataset.csv` (see `../README.md`
for its composition and provenance).

## Usage

`./test.sh` from this directory, or
`sh Validation/roulettes-5/test.sh` from the repository root.
By default all 82 systems are simulated; set `MAXCOUNT=N` to limit
the run to the first N systems.  The commands being compared are
stated in `validation.conf`; the simulation, comparison, montage,
and reporting skeleton is provided by the shared driver
`bin/validation.sh`.  The final report is also written to
`test.log`; montages (actual | raytrace / roulette | diff, with the
ring marked) go to `montage/` (requires ImageMagick; skipped with a
message if it is not installed).
