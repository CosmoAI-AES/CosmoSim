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
# highest-order terms - the same terms that dominate the series'
# own truncation error - so the sampled-vs-plain errors scale with
# the truncation error, which varies by two orders of magnitude
# across the dataset.
#
# The test compares the sampled and the plain roulette images
# (nterms=8, the production setting) over the whole raster - no
# mask is needed, as the same series terms dominate both images
# inside and outside the convergence ring alike - and fails if the
# relative norm (Euclidean distance per pixel, as reported by
# compare.py) exceeds 0.004 on any image.  On the present dataset
# (December 2026, with the apparent-position guard; see README.md)
# the observed maximum is 3.07e-3 (sis-t13), so the bound has a
# margin of about 1.3; a gross error (blank images, shifted
# frames) produces norms of a different order of magnitude.
#
# History: created December 2026 with the relative criterion
# E <= max(2*T, 0.025) against an exact-raytracing reference
# (superseded; preserved in the git history), then converted to
# this fixed-tolerance form (0.0025 while under review, then
# 0.004).  The plain roulette series against exact raytracing
# has no standalone production test (the former
# ../roulette-vs-raytrace was removed in December 2026).
#
# The dataset is the shared 82-system set of ../dataset.csv
# (the legacy SIS and SIE test grids; see ../README.md for its
# composition and provenance); this test supersedes LegacyTest/SIS and LegacyTest/SIE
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

cd `dirname $0` || exit 1
sh ../../bin/validation.sh validation.conf
