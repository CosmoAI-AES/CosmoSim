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
# MAXCOUNT=12 for a quick check); by default ($MAXCOUNT unset, empty,
# or 0) all 82 systems are simulated.  The limit is implemented in
# this script (by truncating the dataset), as the simulator's
# --maxcount option applies to the resim path only.

# --- locate the repository root and the python interpreter -------------
. `dirname $0`/../../RegressionTest/bin/env.sh

cd `dirname $0` || exit 1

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
# From here on the output is the final test report, which is written
# to test.log in addition to stdout.  compare.py gives the per-image
# statistics and the difference images (its own threshold is
# disabled; the verdict comes from the E vs max(2T, 0.025) criterion
# below).
echo "== Unmasked relative norms (informational) ==" | tee test.log
$PYTHON $rootdir/RegressionTest/bin/compare.py -t 1 --diff diff \
        Sampled8 Roulette8 > test.tmp
tee -a test.log < test.tmp
rm -f test.tmp
$PYTHON $rootdir/RegressionTest/bin/compare.py -t 1 \
        Roulette8 Raytrace > test.tmp
tee -a test.log < test.tmp
rm -f test.tmp

# --- verdict (E vs max(2T, 0.025)) ----------------------------------------
echo "" | tee -a test.log
echo "== Verdict: sampled roulette vs plain roulette, E <= max(2T, 0.025) ==" \
     | tee -a test.log
$PYTHON - > test.tmp <<'EOF'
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
tee -a test.log < test.tmp
rm -f test.tmp

# --- montage (actual | roulette / sampled | diff) -------------------------
CONVERT=`command -v convert || true`
if test -z "$CONVERT" && command -v magick >/dev/null 2>&1
then
   CONVERT="magick convert"
fi
if test -z "$CONVERT"
then
   echo "ImageMagick is not installed - skipping montage." | tee -a test.log
else
   rm -rf montage
   mkdir -p montage
   for f in Roulette8/*
   do
      ff=`basename $f`
      $CONVERT \( actual/actual-$ff Roulette8/$ff +append \) \
                \( Sampled8/$ff diff/$ff +append \) \
                -append montage/$ff
   done
   echo "Montages written to montage/ (actual|roulette / sampled|diff)." \
        | tee -a test.log
fi

echo "" | tee -a test.log
echo "Compared $(ls Roulette8 | wc -l) images." | tee -a test.log
rm -f dataset.tmp
exit $status
