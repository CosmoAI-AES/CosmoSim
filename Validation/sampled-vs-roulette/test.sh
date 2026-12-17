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
# baseline for both errors.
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
# The dataset can be limited to the first $MAXCOUNT systems (e.g.
# MAXCOUNT=12 for a quick check); by default all 82 systems are
# simulated.  The limit is implemented in this script (by
# truncating the dataset), as the simulator's --maxcount option
# applies to the resim path only.

# --- locate the repository root and the python interpreter -------------
. `dirname $0`/../../RegressionTest/bin/env.sh

cd `dirname $0` || exit 1

# --- report helpers -------------------------------------------------------
# The report goes to stdout and test.log.  log appends a message;
# capture appends a command's output and returns the command's exit
# status (POSIX pipes would lose it).
log() { echo "$*" | tee -a test.log; }
capture() {
   "$@" > test.tmp
   s=$?
   tee -a test.log < test.tmp
   rm -f test.tmp
   return $s
}

# --- optional limit on the number of systems ------------------------------
dss=../roulette-vs-raytrace/dataset.csv
rm -f dataset.tmp
if test -n "$MAXCOUNT" && test "$MAXCOUNT" != 0
then
   head -n $((MAXCOUNT + 1)) $dss > dataset.tmp
   dss=dataset.tmp
fi

rm -rf Raytrace Roulette8 Sampled8 actual diff montage
rm -f test.log test.tmp
mkdir -p Raytrace Roulette8 Sampled8 actual diff

echo "== Raytrace model (exact baseline) =="
$PYTHON -m CosmoSim --model Raytrace -Z 600 --csvfile $dss \
        --actual -D Raytrace || exit 1
mv Raytrace/actual*png actual

echo "== Roulette model, nterms=8 (analytic amplitudes) =="
$PYTHON -m CosmoSim --model Roulette -n 8 -Z 600 --csvfile $dss \
        -D Roulette8 || exit 2

echo "== Roulette model, nterms=8 (sampled amplitudes) =="
$PYTHON -m CosmoSim --model Roulette -n 8 -Z 600 --sampled --csvfile $dss \
        -D Sampled8 || exit 3

# --- comparison ----------------------------------------------------------
# compare.py gives the per-image statistics and the difference
# images (its own threshold is disabled; the verdict comes from the
# E vs max(2T, 0.025) criterion below).
echo "== Unmasked relative norms (informational) ==" | tee test.log
capture $PYTHON $rootdir/RegressionTest/bin/compare.py -t 1 --diff diff \
        Sampled8 Roulette8
capture $PYTHON $rootdir/RegressionTest/bin/compare.py -t 1 \
        Roulette8 Raytrace

# --- verdict (E vs max(2T, 0.025)) ----------------------------------------
log ""
log "== Verdict: sampled roulette vs plain roulette, E <= max(2T, 0.025) =="
capture $PYTHON <<'EOF'
import cv2 as cv
import numpy as np
import os, sys

FACTOR, FLOOR = 2.0, 0.025
dirs = {"raytrace": "Raytrace", "plain": "Roulette8", "sampled": "Sampled8"}

def relnorm(d1, d2, fn):
    """Relative norm as in compare.py: Euclidean distance divided by
    the pixel count (colour images), whole raster, no mask."""
    im1 = cv.imread(os.path.join(d1, fn)).astype(np.float64)
    im2 = cv.imread(os.path.join(d2, fn)).astype(np.float64)
    d = im1 - im2
    return float(cv.norm(d)) / d.size

names = sorted(os.listdir(dirs["plain"]))
print(f"{'image':14s} {'E':>9s} {'T':>9s} {'bound':>9s} {'E/T':>6s}")
bad, missing = [], []
for fn in names:
    if not all(os.path.isfile(os.path.join(d, fn)) for d in dirs.values()):
        print(f"{fn:14s} MISSING")
        missing.append(fn)
        continue
    E = relnorm(dirs["sampled"], dirs["plain"], fn)
    T = relnorm(dirs["plain"], dirs["raytrace"], fn)
    bound = max(FACTOR * T, FLOOR)
    print(f"{fn:14s} {E:9.2e} {T:9.2e} {bound:9.2e} "
          + (f"{E/T:6.2f}" if T > 0 else "    -"))
    if E > bound:
        bad.append(fn)
print("")
if missing:
    print("TEST FAILED: missing images:", missing)
    sys.exit(1)
if bad:
    print("TEST FAILED: sampled error exceeds max(2T, 0.025) for:", bad)
    sys.exit(1)
print("TEST SUCCEEDED: sampling the amplitudes perturbs the roulette "
      "images by no more than twice the series' own error "
      f"(E <= max({FACTOR:g}*T, {FLOOR:g}) on all {len(names)} images).")
EOF
status=$?

# --- montage (actual | roulette / sampled | diff) -------------------------
if test -z "$CONVERT"
then
   log "ImageMagick is not installed - skipping montage."
else
   rm -rf montage
   mkdir -p montage
   for f in Roulette8/*
   do
      ff=`basename $f`
      $rootdir/RegressionTest/bin/montage.sh 2 montage/$ff \
              actual/actual-$ff Roulette8/$ff Sampled8/$ff diff/$ff
   done
   log "Montages written to montage/ (actual|roulette / sampled|diff)."
fi

log ""
log "Compared $(ls Roulette8 | wc -l) images."
rm -f dataset.tmp
exit $status
