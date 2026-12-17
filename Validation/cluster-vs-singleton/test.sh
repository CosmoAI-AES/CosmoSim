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
# (reference | diff | singleton) in montage-ray/ and montage-rou/,
# and the final report (comparison statistics and verdict) on stdout
# and in test.log.
#
# Modernised from LegacyTest/Cluster (v3.0 era).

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

rm -rf ref-ray sing-ray ref-rou sing-rou diff-ray diff-rou montage-ray montage-rou
rm -f test.log test.tmp
mkdir -p ref-ray sing-ray ref-rou sing-rou diff-ray diff-rou

echo "== Raytrace mode =="
$PYTHON -m CosmoSim --model Raytrace -Z 600 --csvfile reference.csv -D ref-ray  || exit 1
$PYTHON -m CosmoSim --model Raytrace -Z 600 --csvfile singleton.csv -D sing-ray || exit 1

echo "== Roulette mode =="
$PYTHON -m CosmoSim --model Roulette -n 5 -Z 600 --csvfile reference.csv -D ref-rou  || exit 2
$PYTHON -m CosmoSim --model Roulette -n 5 -Z 600 --csvfile singleton.csv -D sing-rou || exit 2

# --- comparison (singleton cluster vs plain lens) -------------------------
echo "== Comparison (singleton cluster vs plain lens) ==" | tee test.log
capture $PYTHON $rootdir/RegressionTest/bin/compare.py \
        --diff diff-ray sing-ray ref-ray
s1=$?
capture $PYTHON $rootdir/RegressionTest/bin/compare.py \
        --diff diff-rou sing-rou ref-rou
s2=$?

# --- montage (reference | diff | singleton) ------------------------------
log "== Montage (reference | diff | singleton) =="
if test -z "$CONVERT"
then
   log "ImageMagick is not installed - skipping montage."
else
   rm -rf montage-ray montage-rou
   mkdir -p montage-ray montage-rou
   for f in ref-ray/*
   do
      ff=`basename $f`
      $rootdir/RegressionTest/bin/montage.sh 3 montage-ray/$ff \
              ref-ray/$ff diff-ray/$ff sing-ray/$ff
   done
   for f in ref-rou/*
   do
      ff=`basename $f`
      $rootdir/RegressionTest/bin/montage.sh 3 montage-rou/$ff \
              ref-rou/$ff diff-rou/$ff sing-rou/$ff
   done
   log "Montages written to montage-ray/ and montage-rou/ (reference | diff | singleton)."
fi

log ""
if test $s1 -eq 0 -a $s2 -eq 0
then
   log "TEST SUCCEEDED: one-member clusters reproduce the plain lens."
else
   log "TEST FAILED: one-member clusters differ from the plain lens."
fi
exit $(( s1 || s2 ))
