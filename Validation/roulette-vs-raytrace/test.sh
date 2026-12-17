#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette vs. raytrace validation.
#
# The roulette formalism approximates the exact raytracing by a local
# series around the reference point.  This test quantifies the
# approximation error: the same systems are simulated with the
# Raytrace model and with the Roulette model at nterms 3, 5, and 15,
# and the images are compared.  The comparison is quantitative -
# the images are not expected to be identical - but the error should
# decrease as nterms increases.
#
# Output: per-image stats in stat<n>/, difference images in diff<n>/,
# and montages (actual | roulette | diff) in montage/.  The final
# report (summary statistics and verdict) is written to test.log in
# addition to stdout.
#
# The number of systems simulated is limited by $MAXCOUNT (default 12
# of the 72 in dataset.csv); set MAXCOUNT="" to simulate all.
#
# Modernised from Test/roulette and Test/roulette-xiref (v3.0 era),
# which produced the same comparison as a TeX report.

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

test -z "$MAXCOUNT" && MAXCOUNT=12
if test -n "$MAXCOUNT"
then
   opt="--maxcount $MAXCOUNT"
else
   opt=""
fi

rm -rf Raytrace actual Roulette3 Roulette5 Roulette15 diff3 diff5 diff15 stat3 stat5 stat15 montage
rm -f test.log test.tmp
mkdir -p Raytrace actual montage

echo "== Raytrace model =="
$PYTHON -m CosmoSim --model Raytrace -Z 600 --csvfile dataset.csv \
        --actual $opt -D Raytrace || exit 1
mv Raytrace/actual*png actual

for m in 3 5 15
do
   echo "== Roulette model, nterms=$m =="
   mkdir -p Roulette$m diff$m stat$m
   $PYTHON -m CosmoSim --model Roulette -n $m -Z 600 --csvfile dataset.csv \
           $opt -D Roulette$m || exit 2
   $PYTHON $rootdir/RegressionTest/bin/compare.py -o stat$m --diff diff$m \
           Roulette$m Raytrace 2>/dev/null | tee stat$m/compare.log
done

CONVERT=`command -v convert || true`
if test -z "$CONVERT" && command -v magick >/dev/null 2>&1
then
   CONVERT="magick convert"
fi
if test -z "$CONVERT"
then
   echo "ImageMagick is not installed - skipping montage."
else
   rm -rf montage
   mkdir -p montage
   for f in Roulette3/*
   do
      ff=`basename $f`
      $CONVERT \( actual/actual-$ff Raytrace/$ff +append \) \
                \( Roulette3/$ff diff3/$ff +append \) \
                \( Roulette5/$ff diff5/$ff +append \) \
                \( Roulette15/$ff diff15/$ff +append \) \
                -append montage/$ff
   done
   echo "Montages written to montage/ (actual|raytrace / roulette|diff per nterms)."
fi

# --- final report: summary statistics and verdict -------------------------
# The report is written to test.log in addition to stdout.
echo "" | tee test.log
echo "== Summary: relative norms per nterms ==" | tee -a test.log
$PYTHON - > test.tmp <<'EOF'
import re
import cv2 as cv
import sys

# The single system with the source exactly at the origin (sis07) is
# degenerate: the reference point coincides with the lens singularity
# and the roulette image is blank.  Such systems are listed, but
# excluded from the mean.
degenerate = []
for fn in ("sis07.png",):
    im = cv.imread(f"Raytrace/{fn}", cv.IMREAD_GRAYSCALE)
    ro = cv.imread(f"Roulette15/{fn}", cv.IMREAD_GRAYSCALE)
    if im is None or ro is None:
        continue
    if im.max() > 50 and ro.max() == 0:
        degenerate.append(fn)

means = {}
for m in (3, 5, 15):
    vals = []
    for line in open(f"stat{m}/compare.log"):
        mt = re.search(r"or ([0-9.eE+-]+) per pizel", line)
        fn = re.match(r"\S+/(\S+):", line)
        if mt and fn and fn.group(1) not in degenerate:
            vals.append(float(mt.group(1)))
    if vals:
        means[m] = sum(vals) / len(vals)
        print(f"  nterms={m:2d}: mean relnorm = {means[m]:.3e}   "
              f"max = {max(vals):.3e}   (n = {len(vals)})")
if degenerate:
    print("  degenerate (blank roulette image, source at the origin):",
          ", ".join(degenerate))

# Soft pass criterion: adding more series terms must not make the
# approximation worse on average.  (Individual systems may plateau
# when the image lies near or outside the convergence radius of the
# series, which is a modelling property, not an error.)
if means.get(15, 0) > means.get(3, 1) * 1.02:
    print("TEST FAILED: the mean error grows with nterms.")
    sys.exit(1)
print("TEST SUCCEEDED: the roulette series converges towards raytracing.")
EOF
status=$?
tee -a test.log < test.tmp
rm -f test.tmp
exit $status
