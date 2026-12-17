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
# so a few borderline pixels may flip.  The test therefore fails only
# if the differences exceed a small tolerance; see the README.
#
# Output: per-image difference images in diff/, montages
# (Original | diff | Resim) in montage/, and the final report
# (comparison statistics and verdict) on stdout and in test.log.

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

opts="--model Roulette -n 8 -Z 600"

rm -rf Original Resim diff stats
rm -f test.log test.tmp
mkdir -p Original Resim diff stats

# --- step 1: one-step roulette simulation with amplitude export ----------
echo "== Step 1: one-step roulette simulation =="
$PYTHON -m CosmoSim $opts --csvfile dataset.csv  --outfile amps-single.csv  -D Original || exit 1
$PYTHON -m CosmoSim $opts --csvfile clusters.csv --outfile amps-cluster.csv -D Original || exit 1

# --- step 2: resimulation from the exported amplitudes -------------------
echo "== Step 2: resimulation from CSV =="
$PYTHON -m CosmoSim -n 8 -Z 600 --roulette amps-single.csv  -D Resim || exit 2
$PYTHON -m CosmoSim -n 8 -Z 600 --roulette amps-cluster.csv -D Resim || exit 2

# --- step 3: compare the image outputs ------------------------------------
# From here on the output is the final test report, which is written
# to test.log in addition to stdout.
echo "== Step 3: image comparison ==" | tee test.log

# Detailed per-image stats and diff images (informational; compare.py
# exits 1 on any difference at all).
capture $PYTHON $rootdir/RegressionTest/bin/compare.py --diff diff/ Original Resim

# Pass/fail decision with tolerance for CSV float round-trip:
log ""
log "Verdict (tolerance: max grey-level difference 16 on at most 0.01% of the pixels):"
capture $PYTHON <<'EOF'
import cv2 as cv
import numpy as np
import os, sys

MAXDIFF = 16        # max grey-level difference on any pixel
MAXFRAC = 1e-4      # max fraction of pixels that may differ

d1, d2 = "Original", "Resim"
names = sorted(os.listdir(d1))
bad = []
print(f"{'image':14s} {'pixels differing':>16s} {'max |diff|':>10s} {'rel. norm':>10s}")
for fn in names:
    a = cv.imread(os.path.join(d1, fn), cv.IMREAD_GRAYSCALE)
    b = cv.imread(os.path.join(d2, fn), cv.IMREAD_GRAYSCALE)
    if a is None or b is None or a.shape != b.shape:
        print(f"{fn:14s} MISSING OR INCOMPATIBLE")
        bad.append((fn, np.inf, np.inf))
        continue
    d = np.abs(a.astype(int) - b.astype(int))
    n = int((d > 0).sum())
    mx = int(d.max()) if n else 0
    nrm = float(np.linalg.norm(d)) / d.size
    print(f"{fn:14s} {n:16d} {mx:10d} {nrm:10.2e}")
    if mx > MAXDIFF or n > MAXFRAC * d.size:
        bad.append((fn, mx, n))

print("")
if bad:
    print("TEST FAILED: differences exceed tolerance:", bad)
    sys.exit(1)
else:
    print("TEST SUCCEEDED: resimulation reproduces the original images "
          "within tolerance "
          f"(max |diff| <= {MAXDIFF}, differing pixels <= {MAXFRAC:.0%}).")
EOF
status=$?

# --- step 4: montage images (Original | diff | Resim) ---------------------
log "== Step 4: montage =="
if test -z "$CONVERT"
then
   log "ImageMagick is not installed - skipping montage."
else
   rm -rf montage
   mkdir -p montage
   for f in Original/*
   do
      ff=`basename $f`
      $rootdir/RegressionTest/bin/montage.sh 3 montage/$ff \
              Original/$ff diff/$ff Resim/$ff
   done
   log "Montage written to montage/ (Original | diff | Resim)."
fi

log ""
log "Compared $(ls Original | wc -l) images."
exit $status
