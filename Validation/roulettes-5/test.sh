#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette series vs. exact raytracing, nterms=5 - convergence
# probe, masked to the convergence ring.
#
# The truncated roulette series approximates exact raytracing
# within the convergence ring around the reference point; outside
# the ring it diverges by construction - an unmasked whole-raster
# comparison is therefore dominated by the built-in divergence
# regardless of the truncation (the unmasked probe of December 2026
# recorded norms of 1.1e-3 to 4.8e-2 at nterms 5, matching
# nterms 8 and 10; see the git history and README.md).
#
# The comparison is hence masked to the interior of the ring, with
# the ring drawn on the difference images, by bin/maskedcompare.py:
# the test fails if
#
#     E > max(2*T, 0.028)
#
# (the floor was raised from 0.025 with the sub-pixel addressing
# campaign, December 2026 - see validation.conf for the recorded
# assessment)
#
# inside the ring, where E is the nterms=5 error against exact
# raytracing and T the finest available truncation's (nterms=10)
# own error against the same baseline - the SIE amplitudes define
# orders up to 10 only, since the fastsie regeneration of the
# amplitude tables (December 2026).  A coarse series is expected
# to exceed the bound on many systems - that is what convergence
# means - so the verdict is expected to fail and the masked table
# (E, T, bound, radial profile) is the deliverable.  The production
# setting (nterms 8) has no standalone validation against exact
# raytracing (the former ../roulette-vs-raytrace was removed in
# December 2026, blocked on the SIE amplitude order cap); the
# nearest check is ../roulettes-10, whose reference error is the
# production truncation's own error.
#
# The dataset is the shared 82-system set of ../dataset.csv
# (the legacy SIS and SIE test grids; see ../README.md for its
# composition and provenance).
#
# Output: ring-marked difference images in diff/, montages
# (actual | raytrace / roulette | diff) in montage/, and the final
# report on stdout and in test.log.
#
# The commands being compared and the criterion are stated in
# validation.conf; the skeleton (simulations, comparison, montage,
# report) is provided by bin/validation.sh.  The dataset can be
# limited to the first $MAXCOUNT systems (e.g. MAXCOUNT=12 for a
# quick check); by default all 82 systems are simulated.

cd `dirname $0` || exit 1
sh ../../bin/validation.sh validation.conf
