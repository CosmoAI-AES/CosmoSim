#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Cluster superposition validation.
#
# A one-member cluster with the member at the origin must be
# mathematically identical to the corresponding plain lens:
#     psi_cluster(theta) = psi_member(theta - 0) = psi_lens(theta).
# The test simulates the same systems as a plain lens (reference.csv)
# and as a single-member cluster (singleton.csv), in both Raytrace and
# Roulette mode, and requires the images to be pixel-identical.
#
# This also validates that ClusterLens::calculateAlphaBeta() evaluates
# member amplitudes consistently with the member potential (the shift
# is zero here, so this exercises the bookkeeping rather than the shift
# itself; see RegressionTest/cluster-roulette for shifted members).
#
# Output: difference images in diff-ray/ and diff-rou/, montages
# (reference | diff | singleton) in montage-ray/ and montage-rou/, and
# the final report (comparison statistics and verdict) on stdout and
# in test.log.
#
# Modernised from Test/Cluster (v3.0 era).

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

rm -rf ref-ray sing-ray ref-rou sing-rou diff-ray diff-rou montage-ray montage-rou
rm -f test.log test.tmp
mkdir -p ref-ray sing-ray ref-rou sing-rou diff-ray diff-rou

echo "== Raytrace mode =="
$PYTHON -m CosmoSim --model Raytrace -Z 600 --csvfile reference.csv -D ref-ray  || exit 1
$PYTHON -m CosmoSim --model Raytrace -Z 600 --csvfile singleton.csv -D sing-ray || exit 1

echo "== Roulette mode =="
$PYTHON -m CosmoSim --model Roulette -n 5 -Z 600 --csvfile reference.csv -D ref-rou  || exit 2
$PYTHON -m CosmoSim --model Roulette -n 5 -Z 600 --csvfile singleton.csv -D sing-rou || exit 2

echo "== Comparison (singleton cluster vs plain lens) ==" | tee test.log
$PYTHON $rootdir/RegressionTest/bin/compare.py --diff diff-ray sing-ray ref-ray \
        > test.tmp
s1=$?
tee -a test.log < test.tmp
rm -f test.tmp
$PYTHON $rootdir/RegressionTest/bin/compare.py --diff diff-rou sing-rou ref-rou \
        > test.tmp
s2=$?
tee -a test.log < test.tmp
rm -f test.tmp

# --- montage (reference | diff | singleton) ------------------------------
echo "== Montage (reference | diff | singleton) ==" | tee -a test.log
CONVERT=`command -v convert || true`
if test -z "$CONVERT" && command -v magick >/dev/null 2>&1
then
   CONVERT="magick convert"
fi
if test -z "$CONVERT"
then
   echo "ImageMagick is not installed - skipping montage." | tee -a test.log
else
   rm -rf montage-ray montage-rou
   mkdir -p montage-ray montage-rou
   for f in ref-ray/*
   do
      ff=`basename $f`
      $CONVERT ref-ray/$ff diff-ray/$ff sing-ray/$ff +append montage-ray/$ff
   done
   for f in ref-rou/*
   do
      ff=`basename $f`
      $CONVERT ref-rou/$ff diff-rou/$ff sing-rou/$ff +append montage-rou/$ff
   done
   echo "Montages written to montage-ray/ and montage-rou/" \
        "(reference | diff | singleton)." | tee -a test.log
fi

echo "" | tee -a test.log
if test $s1 -eq 0 -a $s2 -eq 0
then
   echo "TEST SUCCEEDED: one-member clusters reproduce the plain lens." \
        | tee -a test.log
else
   echo "TEST FAILED: one-member clusters differ from the plain lens." \
        | tee -a test.log
fi
exit $(( s1 || s2 ))
