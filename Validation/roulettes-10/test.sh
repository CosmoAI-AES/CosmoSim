#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette series vs. exact raytracing, nterms=10 - convergence
# probe, masked to the convergence ring.
#
# The truncated roulette series approximates exact raytracing
# within the convergence ring around the reference point; outside
# the ring it diverges by construction - an unmasked whole-raster
# comparison is therefore dominated by the built-in divergence
# regardless of the truncation (the unmasked probe of December 2026
# recorded norms of 7.7e-4 to 4.8e-2 at nterms 10, the maxima
# matching nterms 5 and 8; see the git history and README.md).
#
# The comparison is hence masked to the interior of the ring, with
# the ring drawn on the difference images, by bin/maskedcompare.py.
# The candidate (nterms=10) is itself the finest available
# truncation - the SIE amplitudes define orders up to 10 only,
# since the fastsie regeneration of the amplitude tables
# (December 2026) - so a relative criterion against a finer
# reference is not available.  The bound is instead the production
# truncation's own error (FACTOR=1):  inside the ring,
#
#     E > max(T, 0.025)
#
# where E is the nterms=10 error against exact raytracing and T
# the production truncation's (nterms=8) own error against the
# same baseline - finer must be no worse - and the reference
# column gives the side-by-side convergence comparison that is
# the probe's deliverable.  On the near-centred sources of the
# sies* family the convergence is not monotone (the recorded run
# has nterms=10 marginally worse than nterms=8 on sies10s and
# sies28s), so the test is expected to fail there; the recorded
# table (E, T, bound, radial profile) is the deliverable.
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
