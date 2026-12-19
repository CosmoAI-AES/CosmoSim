#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette resimulation validation, centred images, xireference mode.
#
# The default (--xireference) pipeline is validated against exact
# physics on the same systems as ../resim/ (arbitrary lens and
# source positions), with the images centred on the centre of light
# after simulation (--centred) instead of by construction:
#
# 1. One-step roulette simulation with --centred (preparation),
#    exporting the amplitudes to amps-dataset.csv.  The exported
#    centreX/centreY is the centre of light c1, and xiX/xiY is the
#    apparent position nu relative to c1.  The images drawn in this
#    step are not used; only the CSV matters.
# 2. One-step roulette simulation, uncentred (reference).  The
#    one-step images provide the series' own truncation error T.
# 3. Exact raytracing of the same systems (baseline, uncentred).
# 4. Resimulation from the exported amplitudes (test).  The
#    resimulator draws around the reference point stored in the
#    CSV, so the raster is exactly the image centred on c1.
# 5. Masked comparison of the resimulated and raytraced images.
#
# Frame conventions.  The raytraced image is shifted by -c1 (read from
# the CSV) so that both images live in the centred frame.  The shift is
# applied in memory by the comparison; the baseline files are never
# modified, and colour copies of the shifted baselines are written to
# Raytrace-centred/ for the montages.  Planar
# coordinates map to pixels as (col,row) = (w/2 + x, h/2 - y).
#
# The roulette series around the reference point converges within the
# distance to the nearest lens singularity, R = |lens - nu| (the
# convergence ring); the comparison is masked to the interior of the
# ring and the ring is drawn on the difference image.  Outside the
# ring the truncated series produces artefacts by construction.
#
# Criterion.  The residual inside the ring is dominated by the n=8
# truncation error of the series itself, which varies strongly
# between systems.  The test therefore bounds the resim-vs-raytrace
# error E by the same system's one-step vs-raytrace error T (the
# series' own truncation error, computed in the same mask):  the
# test fails if  E > max(2*T, 0.025)  (norm of the difference
# divided by the pixel count).  The floor catches gross
# misplacement on weakly lensed systems where T is negligible.
#
# The dataset is the 12-system set of ../resim/ (see the README of
# that test).  Until December 2026 the test also ran on the cluster
# systems of ../resim/clusters.csv; the clusters were dropped when
# the test moved onto the shared driver, and no resim test now
# covers cluster lenses (cluster superposition without resimulation
# is covered by ../cluster-raytrace/ and ../cluster-roulette/).
#
# Output: masked difference images with the convergence ring marked
# in diff/, colour copies of the -c1 shifted baselines in
# Raytrace-centred/, montages
# (actual | raytrace-centred / resim | diff) in montage/,
# and the final report on stdout and in test.log.
#
# The commands and the criterion are stated in validation.conf; the
# skeleton (simulations, comparison, montage, report) is provided by
# bin/validation.sh.  The dataset can be limited to the first
# $MAXCOUNT systems (e.g. MAXCOUNT=6 for a quick check); by default
# all 12 systems are simulated.

cd `dirname $0` || exit 1
sh ../../bin/validation.sh validation.conf
