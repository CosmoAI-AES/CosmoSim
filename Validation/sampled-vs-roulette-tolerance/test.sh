#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Sampled vs. non-sampled roulette validation, minimal variant with
# a fixed tolerance.
#
# This is the same comparison as ../sampled-vs-roulette - the
# roulette images made from amplitudes calculated from the sampled
# psi grid against the plain nterms-8 images - but with the minimal
# pattern of ../sampled-vs-raytrace: two simulations only (no exact
# raytracing reference) and a single fixed tolerance instead of the
# relative max(2T, 0.025) criterion.  It exists to review the
# minimal test pattern; the passing criterion for this comparison
# remains that of ../sampled-vs-roulette.
#
# EXPECTED TO FAIL on the present dataset: the amplitude
# discretisation perturbs the same (highest-order) series terms
# that make the series' own truncation error.  On the recorded run
# (December 2026, after the apparent-position guard in
# SampledLens::getXi) 2 of the 82 images exceed 0.0025: sis-t13
# (3.1e-3) and sis-t15 (2.9e-3).  Before the guard, the 28 sies*
# systems (sources within one psi-grid pixel of the lens) also
# failed, with E up to 0.035, because their apparent position
# collapsed onto the sampled singularity.  See README.md.
#
# The commands being compared and the criterion are stated in
# validation.conf; the skeleton (simulations, comparison, montage,
# report) is provided by bin/validation.sh.  The dataset can be
# limited to the first $MAXCOUNT systems (e.g. MAXCOUNT=12 for a
# quick check); by default all 82 systems are simulated.

cd `dirname $0` || exit 1
sh ../../bin/validation.sh validation.conf
