#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette resimulation test.
#
# 1. One-step roulette simulation, exporting the roulette amplitudes
#    to a CSV file (--outfile).
# 2. Resimulation from the exported amplitudes (RouletteRegenerator).
# 3. Pixel-wise comparison of the two image sets, and montage.
#
# The test uses the shared centred dataset (../dataset-centred.csv),
# the same dataset as resim-no-xireference/, so that the two tests
# validate the same systems in the two different modes.
# See the README and ../generate-centred.py.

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

ds=../dataset-centred.csv

rm -rf Original Resim diff stats montage amps.csv
mkdir -p Original Resim diff stats

# --- step 1: one-step roulette simulation with amplitude export --------
echo "== Step 1: one-step roulette simulation =="
$PYTHON -m CosmoSim --model Roulette -n 8 -Z 600 --csvfile $ds \
        --outfile amps.csv -D Original || exit 1

# --- step 2: resimulation from the exported amplitudes -----------------
echo "== Step 2: resimulation from CSV =="
$PYTHON -m CosmoSim -n 8 -Z 600 --roulette amps.csv -D Resim || exit 2

# --- step 3: compare the image outputs ---------------------------------
echo "== Step 3: image comparison =="
$PYTHON - <<'EOF'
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

    # difference image for the montage
    dif = np.clip((d + 255.0) / 2.0, 0, 255).astype(np.uint8)
    cv.imwrite(os.path.join("diff", fn), dif)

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

# --- step 4: montage images (Original | diff | Resim) ------------------
echo "== Step 4: montage =="
CONVERT=`command -v convert || true`
if test -z "$CONVERT" && command -v magick >/dev/null 2>&1
then
   CONVERT="magick convert"
fi
if test -z "$CONVERT"
then
   echo "ImageMagick is not installed - skipping montage."
else
   mkdir -p montage
   for f in Original/*
   do
      ff=`basename $f`
      $CONVERT Original/$ff diff/$ff Resim/$ff +append montage/$ff
   done
   echo "Montage written to montage/ (Original | diff | Resim)."
fi

echo ""
echo "Compared $(ls Original | wc -l) images."
exit $status
