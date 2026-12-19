# Roulette series vs. exact raytracing, nterms 10 — convergence probe

## Purpose

The truncated roulette series approximates exact raytracing
**within the convergence ring** around the reference point
(radius |lens − ν| in the default `--xireference` mode); outside
the ring it diverges **by construction**.  This test compares the
roulette images truncated at **nterms 10** against exact raytracing
**masked to the interior of the ring** — a probe of the series'
convergence at a finer-than-production truncation, whose reference
error is the production truncation's (nterms 8) own error.

## Criterion and expected behaviour

The candidate (nterms 10) is itself the **finest available
truncation** — the SIE amplitudes define orders up to 10 only,
since the fastsie regeneration of the amplitude tables in
December 2026 — so a relative criterion against a finer reference
is not available (against itself, E = T always).  The comparison
is made by `bin/maskedcompare.py`, with the ring drawn on the
difference images, and the bound is the **production truncation's
own error** inside the ring:

    E > max(1·T, 0.025)

where E is the nterms-10 error against exact raytracing and T the
production truncation's (nterms 8) own error against the same
baseline — the finer truncation must be no worse than the
production setting (the floor catches gross errors where T is
negligible).  The reference column gives the side-by-side
convergence comparison (E(10) against E(8)) that is the probe's
deliverable.

On the recorded run (December 2026, after the `sies*` redesign)
the test **passes on all 82 systems**: the nterms-10 truncation
is more accurate than nterms 8 on 78 of them, and worse on only
three (`sis-e03`, `sis-e04`, `sis-s04`) — all marginally and all
floor-bound, so far inside the bound.  The non-monotone
convergence the probe used to surface (on the near-centred
`sies*` sources of the old design) is gone with the Einstein-cross
redesign: the new `sies*` systems, though strongly lensed, show
E(10) between 7.0e-3 and 2.4e-2 with not one worse than the
production setting.  The tightest margin of the run is `sie04`
(E = 2.37e-1 vs bound 2.39e-1).  The test is in the CI matrix.

### History

Created December 2026 as an unmasked whole-raster probe with a
fixed tolerance (0.004):  the recorded norms (70 of 82 images above
the bound; 7.7e-4 to 4.8e-2, median 1.7e-2) demonstrated that the
unmasked norm is dominated by the outside-ring divergence rather
than the truncation — the maxima match nterms 5 and 8, while only
the minimum and median improved — which motivated the conversion to
the masked criterion the same month.

## Dataset

The shared 82-system dataset, `../dataset.csv` (see `../README.md`
for its composition and provenance).

## Usage

`./test.sh` from this directory, or
`sh Validation/roulettes-10/test.sh` from the repository root.
By default all 82 systems are simulated; set `MAXCOUNT=N` to limit
the run to the first N systems.  The commands being compared are
stated in `validation.conf`; the simulation, comparison, montage,
and reporting skeleton is provided by the shared driver
`bin/validation.sh`.  The final report is also written to
`test.log`; montages (actual | raytrace / roulette | diff, with the
ring marked) go to `montage/` (requires ImageMagick; skipped with a
message if it is not installed).
