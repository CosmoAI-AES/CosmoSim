#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Sampled vs. non-sampled raytrace validation.
#
# The --sampled option replaces the analytic lens potential by a
# sampling of psi on the image raster (SampledPsiFunctionLens): the
# deflection (psiX, psiY) is computed by discrete Sobel gradients of
# the sampled grid instead of the analytic derivative.  In Raytrace
# mode the sampled candidate is therefore exact physics up to the
# discretisation error of the sampling grid, which is O(h^2) in the
# grid spacing h and affects the whole raster uniformly.
#
# This test validates that the discretisation leaves the images
# essentially unchanged: the sampled and the analytic raytraced
# images are compared over the whole raster - no mask is needed,
# as there is no series that diverges anywhere - and the test fails
# if the relative norm (Euclidean distance per pixel, as reported by
# compare.py) exceeds 0.001 on any image.  On the present dataset
# the observed maximum is 5.8e-4 (sis-t15), so the bound has a
# margin of about 1.7; a gross error (wrong gradient sign or
# scaling, shifted frame) produces norms of a different order of
# magnitude.
#
# The dataset is the shared 82-system set of ../dataset.csv
# (the legacy SIS and SIE test grids; see ../README.md for its
# composition and provenance); this test supersedes LegacyTest/SIS and LegacyTest/SIE
# (v3.0 era), which cross-compared the sampled and non-sampled
# raytracing configurations (`pss` vs `rs`) of the named simulators.
#
# Output: difference images in diff/, montages
# (actual | analytic / sampled | diff) in montage/, and the final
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
