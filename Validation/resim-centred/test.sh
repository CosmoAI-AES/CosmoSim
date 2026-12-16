#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette resimulation validation, centred systems, xireference mode.
#
# This is the counterpart of resim-no-xireference/: the same
# comparison in the default (--xireference) mode, where the roulette
# amplitudes are evaluated at the apparent position and the
# resimulation draws around the reference point stored in the CSV
# (xiX/xiY).  The pipeline is validated against exact physics:
#
# 1. Exact raytracing of the same systems (Raytrace/).
# 2. One-step roulette simulation (xireference mode), exporting the
#    amplitudes to a CSV file (amps.csv).  The images drawn in this
#    step are not used as the reference; see the README.
# 3. Resimulation from the exported amplitudes (Resim/).
# 4. Masked comparison of the resimulated and raytraced images.
#
# The systems come from the shared centred dataset
# (../dataset-centred.csv): the lens is placed off-origin and the
# source position is chosen (eta = -grad psi(0)) so that the primary
# image - and hence the roulette reference point - coincides with the
# image centre.  See ../generate-centred.py.  For these systems the
# apparent position is the image centre, so the two reference
# conventions nearly coincide; the two tests together validate both
# amplitude export paths.
#
# As in resim-no-xireference/, the comparison is masked to the
# interior of the convergence ring around the reference point,
# radius R = |lens - nu| (nu = apparent position from the CSV), and
# the ring is marked on the difference images shown in the montage
# (Raytrace | diff | Resim).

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

rm -rf Raytrace Roulette Resim diff montage stats amps.csv
mkdir -p Raytrace Roulette Resim diff

# --- step 1: exact raytracing (centred images) -------------------------
echo "== Step 1: raytrace model =="
$PYTHON -m CosmoSim --model Raytrace -n 8 -Z 600 --csvfile $ds -D Raytrace || exit 1

# --- step 2: one-step roulette simulation with amplitude export --------
echo "== Step 2: one-step roulette simulation (xireference) =="
$PYTHON -m CosmoSim --model Roulette -n 8 -Z 600 --csvfile $ds \
        --outfile amps.csv -D Roulette || exit 2

# --- step 3: resimulation from the exported amplitudes -----------------
echo "== Step 3: resimulation from CSV (xireference) =="
$PYTHON -m CosmoSim -n 8 -Z 600 --roulette amps.csv -D Resim || exit 3

# --- step 4: masked comparison -----------------------------------------
echo "== Step 4: masked comparison (resim vs raytrace) =="
$PYTHON - <<'EOF'
import cv2 as cv
import numpy as np
import pandas as pd
import math, os, sys

THRESHOLD = 0.025     # max masked relnorm (norm/pixel count)

amps = pd.read_csv("amps.csv").set_index("filename")
inp = pd.read_csv("../dataset-centred.csv").set_index("filename")
fracs = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
bad = []
print("")
print(f"{'image':12s} {'R':>6s} {'masked':>9s} | "
      + " ".join(f"r<{f:.1f}R" for f in fracs))
for fn in inp.index:
    # apparent position (roulette reference point) from the export
    nu = (float(amps.loc[fn, "xiX"]), float(amps.loc[fn, "xiY"]))
    # lens position from the dataset cluster string
    p = str(inp.loc[fn, "cluster"]).split("/")
    lens = (float(p[1]), float(p[2]))
    # convergence ring radius: |lens - nu|
    R = math.hypot(lens[0] - nu[0], lens[1] - nu[1])

    a = cv.imread(f"Raytrace/{fn}", cv.IMREAD_GRAYSCALE).astype(np.float64)
    b = cv.imread(f"Resim/{fn}", cv.IMREAD_GRAYSCALE).astype(np.float64)
    if a is None or b is None or a.shape != b.shape:
        print(f"{fn:12s} MISSING OR INCOMPATIBLE")
        bad.append(fn)
        continue
    d = a - b
    h, w = d.shape
    ys, xs = np.mgrid[:h, :w]
    rr = np.sqrt((xs - w/2)**2 + (ys - h/2)**2)

    m = rr < R
    rel = float(np.linalg.norm(d[m])) / int(m.sum())
    prof = []
    for f in fracs:
        mf = rr < f * R
        prof.append(float(np.linalg.norm(d[mf])) / max(int(mf.sum()), 1))
    print(f"{fn:12s} {R:6.1f} {rel:9.2e} | "
          + " ".join(f"{v:6.1e}" for v in prof))
    if rel > THRESHOLD:
        bad.append(fn)

    # difference image with the convergence ring marked;
    # nu coincides with the image centre within the fix-point tolerance
    dif = np.clip((d + 255.0) / 2.0, 0, 255).astype(np.uint8)
    cv.circle(dif, (w // 2, h // 2), int(round(R)), 255, 1)
    cv.imwrite(os.path.join("diff", fn), dif)

print("")
if bad:
    print("TEST FAILED: masked relnorm exceeds", THRESHOLD, ":", bad)
    sys.exit(1)
print("TEST SUCCEEDED: resimulated images match exact raytracing "
      f"within the convergence ring (masked relnorm <= {THRESHOLD}).")
EOF
status=$?

# --- step 5: montage (Raytrace | diff | Resim) -------------------------
CONVERT=`command -v convert || true`
if test -z "$CONVERT" && command -v magick >/dev/null 2>&1
then
   CONVERT="magick convert"
fi
if test -n "$CONVERT"
then
   mkdir -p montage
   for f in Raytrace/*
   do
      ff=`basename $f`
      $CONVERT Raytrace/$ff diff/$ff Resim/$ff +append montage/$ff
   done
   echo "Montage written to montage/ (Raytrace | diff | Resim);"
   echo "the circle on the diff panel marks the convergence ring."
fi

echo ""
echo "Compared $(ls Raytrace | wc -l) images."
exit $status
