#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Cluster superposition validation, Roulette mode.
#
# A one-member cluster with the member at the origin must be
# mathematically identical to the corresponding plain lens:
#     psi_cluster(theta) = psi_member(theta - 0) = psi_lens(theta).
# The test simulates the same systems as a plain lens (reference.csv)
# and as a single-member cluster (singleton.csv) in Roulette mode
# and fails if any pixel differs at all; the verdict is computed by
# bin/pixeldiff.py with zero tolerance.
#
# This also validates that ClusterLens::calculateAlphaBeta()
# evaluates member amplitudes consistently with the member
# potential:  the shift is zero here, so this exercises the
# bookkeeping rather than the shift itself (see
# RegressionTest/cluster-roulette for shifted members).
#
# The Raytrace counterpart of this test is ../cluster-raytrace/,
# which checks the potential identity without the amplitude
# bookkeeping.  Modernised from LegacyTest/Cluster (v3.0 era),
# which ran both modes in one script.
#
# Output: difference images in diff/, montages
# (actual | plain lens / singleton cluster | diff) in montage/, and
# the final report on stdout and in test.log.
#
# The commands being compared and the criterion are stated in
# validation.conf; the skeleton (simulations, comparison, montage,
# report) is provided by bin/validation.sh.

cd `dirname $0` || exit 1
sh ../../bin/validation.sh validation.conf
