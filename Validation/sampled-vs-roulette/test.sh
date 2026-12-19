#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Sampled vs. non-sampled roulette validation.
#
# In Roulette mode, --sampled replaces the analytic roulette
# amplitudes by amplitudes calculated from the sampled psi grid
# (SampledLens::calculateAlphaBeta): the alpha and beta coefficient
# grids are obtained by repeated discrete Sobel gradients of the
# sampled potential and read off at the reference point.  The
# discretisation perturbs the series coefficients, dominated by the
# highest-order terms - the same terms that dominate the series' own
# truncation error.  The perturbation therefore scales with the
# truncation error, which varies by two orders of magnitude across
# the dataset, and no single absolute bound is meaningful.
#
# The test hence applies the same criterion as ../resim-centred and
# ../roulette-vs-raytrace, but without the convergence-ring mask:
# both errors below are dominated by the same series terms inside
# and outside the ring alike, so the mask is not needed for
# validation.
#
#    fail if  E > max(2*T, 0.025)
#
# where E is the error of the sampled roulette images against the
# plain roulette images (n=8, the production setting) and T is the
# plain series' own error against exact raytracing, both measured
# over the whole raster as the norm of the difference divided by
# the pixel count (as reported by compare.py).  The floor catches
# gross errors (blank images, shifted frames) on weakly lensed
# systems where T is negligible.  The raytraced images are the
# baseline for both errors; the verdict is computed by
# bin/boundcompare.py.
#
# The dataset is the 82-system set of ../roulette-vs-raytrace/,
# which carries the legacy SIS and SIE test grids (see the README of
# that test); this test supersedes LegacyTest/SIS and LegacyTest/SIE
# (v3.0 era), which cross-compared the sampled and non-sampled
# roulette configurations (`ss` vs `fs`) of the named simulators.
#
# Output: difference images in diff/, montages
# (actual | roulette / sampled | diff) in montage/, and the final
# report on stdout and in test.log.
#
# The commands being compared and the criterion are stated in
# validation.conf; the skeleton (simulations, comparison, montage,
# report) is provided by bin/validation.sh.  The dataset can be
# limited to the first $MAXCOUNT systems (e.g. MAXCOUNT=12 for a
# quick check); by default all 82 systems are simulated.  The limit
# is implemented in the driver (by truncating the dataset), as the
# simulator's --maxcount option applies to the resim path only.
#
# A minimal variant of this test with a fixed tolerance instead of
# the relative criterion is ../sampled-vs-roulette-tolerance/.

cd `dirname $0` || exit 1
sh ../../bin/validation.sh validation.conf
