#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette vs. raytrace validation.
#
# The roulette formalism approximates the exact raytracing by a local
# series around the reference point.  This test validates the
# production setting of the Roulette model (nterms 8) against exact
# physics with the same criterion as ../resim-centred:  inside the
# convergence ring around the reference point, the error E of the
# candidate must not exceed max(2*T, 0.025), where T is the series'
# own truncation error - the error of the finest truncation
# (nterms=15) against the same raytraced baseline - and the floor
# catches gross errors where the truncation error is negligible.
# The raytraced images are the baseline for all errors.  nterms=15
# has no finer reference; it contributes only its ring-marked
# difference image to the montage.
#
# The comparison is made by RegressionTest/bin/maskedcompare.py,
# shared by all tests using the convergence-ring criterion.  The
# mean relative norms per nterms are reported as information.
#
# The coarser truncations (nterms 3 and 5) are explored, without a
# verdict, by Test/roulette-vs-raytrace/ (created December 2026).
#
# Output: per-image stats in stat<n>/, difference images with the
# convergence ring marked in diff<n>/, montages (actual | raytrace /
# roulette | diff per nterms) in montage/, and the final report on
# stdout and in test.log.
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

rm -rf Raytrace actual Roulette8 Roulette15 diff8 diff15 stat8 stat15 montage
rm -f test.log test.tmp amps-dataset.csv
mkdir -p Raytrace actual montage

echo "== Raytrace model =="
$PYTHON -m CosmoSim --model Raytrace -Z 600 --csvfile dataset.csv \
        --actual $opt -D Raytrace || exit 1
mv Raytrace/actual*png actual

for m in 8 15
do
   echo "== Roulette model, nterms=$m =="
   mkdir -p Roulette$m diff$m stat$m
   ampopt=""
   if test $m = 15
   then
      # Amplitude export: the apparent position recorded in the CSV
      # (independent of nterms) gives the convergence-ring geometry.
      ampopt="--outfile amps-dataset.csv"
   fi
   $PYTHON -m CosmoSim --model Roulette -n $m -Z 600 --csvfile dataset.csv \
           $opt $ampopt -D Roulette$m || exit 2
   $PYTHON $rootdir/RegressionTest/bin/compare.py -o stat$m --diff diff$m \
           Roulette$m Raytrace 2>/dev/null | tee stat$m/compare.log
done

# --- final report ---------------------------------------------------------
# The report is written to test.log in addition to stdout.  The mean
# relative norms are informational; the verdict comes from the masked
# (convergence-ring) criterion below.

echo "== Summary: unmasked relative norms per nterms (informational) ==" \
     | tee test.log
$PYTHON - > test.tmp <<'EOF'
import re

for m in (8, 15):
    vals = []
    for line in open(f"stat{m}/compare.log"):
        mt = re.search(r"or ([0-9.eE+-]+) per pizel", line)
        if mt:
            vals.append(float(mt.group(1)))
    if vals:
        print(f"  nterms={m:2d}: mean relnorm = {sum(vals)/len(vals):.3e}   "
              f"max = {max(vals):.3e}   (n = {len(vals)})")
EOF
tee -a test.log < test.tmp
rm -f test.tmp

echo "" | tee -a test.log
echo "== Masked comparison (convergence-ring criterion) ==" | tee -a test.log
$PYTHON $rootdir/RegressionTest/bin/maskedcompare.py \
        --mode xi --diff diff8 \
        --amps amps-dataset.csv --input dataset.csv \
        Raytrace Roulette8 Roulette15 > test.tmp
status=$?
tee -a test.log < test.tmp
rm -f test.tmp
# Ring-marked difference image for the finest truncation (montage
# panel); no criterion, as it has no finer reference.
echo "-- Roulette15: ring-marked difference images --" | tee -a test.log
$PYTHON $rootdir/RegressionTest/bin/maskedcompare.py --diff-only \
        --mode xi --diff diff15 \
        --amps amps-dataset.csv --input dataset.csv \
        Raytrace Roulette15 > test.tmp
s=$?
tee -a test.log < test.tmp
rm -f test.tmp
test $s -ne 0 && status=$s

# --- montage (actual | raytrace / roulette | diff per nterms) -------------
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
      $CONVERT \( actual/actual-$ff Raytrace/$ff +append \) \
                \( Roulette8/$ff diff8/$ff +append \) \
                \( Roulette15/$ff diff15/$ff +append \) \
                -append montage/$ff
   done
   echo "Montages written to montage/ (actual|raytrace / roulette|diff per nterms)." \
        | tee -a test.log
fi

echo "" | tee -a test.log
echo "Compared $(ls Raytrace | wc -l) images per model." | tee -a test.log
exit $status
