#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette series vs. exact raytracing, nterms=5 - convergence
# probe.
#
# The truncated roulette series approximates exact raytracing
# within the convergence ring around the reference point; outside
# the ring it diverges by construction.  This test compares the
# whole raster unmasked with a fixed tolerance (0.004, the same
# bound as ../sampled-vs-roulette/), so it measures the sum of the
# truncation error (inside the ring) and the built-in divergence
# (outside):  a coarse series is expected to exceed the bound on
# many systems - that is what convergence means - and the outcome is
# reported as information for the review of the series' convergence.
# The production setting (nterms 8) is validated inside the
# convergence ring by ../roulette-vs-raytrace/; the masked
# exploratory comparison of several truncations is
# ../../../Test/roulette-vs-raytrace/.
#
# The dataset is the 82-system set of ../roulette-vs-raytrace/,
# which carries the legacy SIS and SIE test grids (see the README of
# that test).
#
# Output: difference images in diff/, montages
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
