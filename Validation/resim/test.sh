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
rootdir=`( cd \`dirname $0\`/../.. ; pwd )`
PYTHONPATH=$rootdir/src
export PYTHONPATH
if test -x $rootdir/venv/build/bin/python3
then
   PYTHON=$rootdir/venv/build/bin/python3
else
   PYTHON=python3
fi
echo "Python: $PYTHON"

cd `dirname $0` || exit 1

opts="--model Roulette -n 8 -Z 600"

rm -rf Original Resim diff stats
rm -f test.log test.tmp
mkdir -p Original Resim diff stats

# --- step 1: one-step roulette simulation with amplitude export --------
echo "== Step 1: one-step roulette simulation =="
$PYTHON -m CosmoSim $opts --csvfile dataset.csv  --outfile amps-single.csv  -D Original || exit 1
$PYTHON -m CosmoSim $opts --csvfile clusters.csv --outfile amps-cluster.csv -D Original || exit 1

# --- step 2: resimulation from the exported amplitudes ----------------
echo "== Step 2: resimulation from CSV =="
$PYTHON -m CosmoSim -n 8 -Z 600 --roulette amps-single.csv  -D Resim || exit 2
$PYTHON -m CosmoSim -n 8 -Z 600 --roulette amps-cluster.csv -D Resim || exit 2

# --- step 3: compare the image outputs ---------------------------------
# From here on the output is the final test report, which is written
# to test.log in addition to stdout.
echo "== Step 3: image comparison ==" | tee test.log
# Detailed per-image stats and diff images (informational; exits 1 on
# any difference at all):
$PYTHON $rootdir/RegressionTest/bin/compare.py --diff diff/ Original Resim \
        | tee -a test.log

# Pass/fail decision with tolerance for CSV float round-trip:
$PYTHON - > test.tmp <<'EOF'
import cv2 as cv
import numpy as np
import os, sys

MAXDIFF = 16        # max grey-level difference on any pixel
MAXFRAC = 1e-4      # max fraction of pixels that may differ

d1, d2 = "Original", "Resim"
names = sorted(os.listdir(d1))
bad = []
print("")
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
tee -a test.log < test.tmp
rm -f test.tmp

# --- step 4: montage images (Original | diff | Resim) ------------------
echo "== Step 4: montage ==" | tee -a test.log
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
   for f in Original/*
   do
      ff=`basename $f`
      $CONVERT Original/$ff diff/$ff Resim/$ff +append montage/$ff
   done
   echo "Montage written to montage/ (Original | diff | Resim)." \
        | tee -a test.log
fi

echo "" | tee -a test.log
echo "Compared $(ls Original | wc -l) images." | tee -a test.log
exit $status
