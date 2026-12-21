#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette resimulation test.
#
# 1. One-step roulette simulation, exporting the roulette amplitudes
#    to a CSV file.
# 2. Resimulation from the exported amplitudes (RouletteRegenerator).
# 3. Pixel-wise comparison of the two image sets.
#
# The two image sets should be identical, except that the amplitudes
# are round-tripped through a CSV file with limited float precision,
# so a few borderline pixels may flip.  The test therefore fails
# only if a pixel differs by more than 16 grey levels, or more than
# 0.01% of the pixels differ at all; the verdict is computed by
# bin/pixeldiff.py.
#
# The dataset (December 2026:  12 systems - SIS, Point Mass, and
# SIE lenses with a range of source types) previously included a
# second CSV with five cluster systems; the clusters were dropped
# when this test moved onto the shared driver, and likewise from
# the two resim-* variants - no resim test now covers cluster
# lenses (cluster superposition without resimulation is covered
# by ../cluster-raytrace/ and ../cluster-roulette/).
#
# Output: difference images in diff/, montages
# (actual | one-step / resim | diff) in montage/, and the final
# report on stdout and in test.log.
#
# The commands being compared and the criterion are stated in
# validation.conf; the skeleton (simulations, comparison, montage,
# report) is provided by bin/validation.sh.  The dataset can be
# limited to the first $MAXCOUNT systems (e.g. MAXCOUNT=6 for a
# quick check); by default all 12 systems are simulated.

cd `dirname $0` || exit 1
sh ../../bin/validation.sh validation.conf
