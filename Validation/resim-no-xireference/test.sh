#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette resimulation validation, centred images, no-xireference
# mode (the ML data-generation path).
#
# The --no-xireference mode evaluates the roulette amplitudes at
# the image centre instead of the apparent position.  For a lens at
# the origin the image centre is the lens singularity, where the
# series does not exist; the test therefore centres the image on
# the centre of light after simulation (--centred), so that in the
# centred frame the reference point is the centre of light c1 and
# the exported amplitudes are finite.  The pipeline:
#
# 1. One-step roulette with --no-xireference --centred
#    (preparation), exporting the amplitudes to amps-dataset.csv.
#    The images drawn in this step are not used; only the CSV
#    matters.
# 2. One-step roulette at the native (apparent-position) anchor,
#    uncentred (reference).  The one-step images provide the
#    series' own truncation error T.
# 3. Exact raytracing of the same systems (baseline, uncentred).
# 4. Resimulation from the exported amplitudes with
#    --no-xireference (test).
# 5. Masked comparison of the resimulated and raytraced images.
#
# The comparison is made by bin/maskedcompare.py (--mode noxi
# --centred), masked to the convergence ring (R = |lens - c1|),
# with the ring drawn on the difference image.  The test fails if
#
#     E > max(2*T, 0.025)
#
# inside the ring, where E is the resim-vs-raytrace error and T the
# one-step series' own error at its native anchor (in the same
# mask):  anchoring the series at the centre of light instead of
# the apparent position must degrade the representation by at most
# the factor - the property that makes the ML mode viable.  The
# floor catches gross misplacement (e.g. wrong source offsets) on
# weakly lensed systems where T is negligible.
#
# The dataset is the 12-system set of ../resim/ (see the README of
# that test).  Until December 2026 the test also ran on the cluster
# systems of ../resim/clusters.csv; the clusters were dropped when
# the test moved onto the shared driver, and no resim test now
# covers cluster lenses (cluster superposition without resimulation
# is covered by ../cluster-raytrace/ and ../cluster-roulette/).
#
# Output: masked difference images with the convergence ring marked
# in diff/, montages (actual | raytrace-centred / resim | diff) in montage/,
# and the final report on stdout and in test.log.
#
# The commands and the criterion are stated in validation.conf; the
# skeleton (simulations, comparison, montage, report) is provided by
# bin/validation.sh.  The dataset can be limited to the first
# $MAXCOUNT systems (e.g. MAXCOUNT=6 for a quick check); by default
# all 12 systems are simulated.

cd `dirname $0` || exit 1
sh ../../bin/validation.sh validation.conf
