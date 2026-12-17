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
# The dataset can be limited to the first $MAXCOUNT systems (e.g.
# MAXCOUNT=12 for a quick check); by default all 82 systems are
# simulated.  The limit is implemented in this script (by
# truncating the dataset), as the simulator's --maxcount option
# applies to the resim path only.
#
# Modernised from LegacyTest/roulette and LegacyTest/roulette-xiref (v3.0 era),
# which produced the same comparison as a TeX report.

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
rm -f dataset.tmp
dss=dataset.csv
if test -n "$MAXCOUNT" && test "$MAXCOUNT" != 0
then
   head -n $((MAXCOUNT + 1)) $dss > dataset.tmp
   dss=dataset.tmp
fi

rm -rf Raytrace actual Roulette8 Roulette15 diff8 diff15 stat8 stat15 montage
rm -f test.log test.tmp amps-dataset.csv
mkdir -p Raytrace actual montage

echo "== Raytrace model =="
$PYTHON -m CosmoSim --model Raytrace -Z 600 --csvfile $dss \
        --actual -D Raytrace || exit 1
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
   $PYTHON -m CosmoSim --model Roulette -n $m -Z 600 --csvfile $dss \
           $ampopt -D Roulette$m || exit 2
   $PYTHON $rootdir/RegressionTest/bin/compare.py -o stat$m --diff diff$m \
           Roulette$m Raytrace 2>/dev/null | tee stat$m/compare.log
done

# --- final report ---------------------------------------------------------
# The report is written to test.log in addition to stdout.  The mean
# relative norms are informational; the verdict comes from the masked
# (convergence-ring) criterion below.

log "== Summary: unmasked relative norms per nterms (informational) =="
capture $PYTHON <<'EOF'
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

log ""
log "== Masked comparison (convergence-ring criterion) =="
capture $PYTHON $rootdir/RegressionTest/bin/maskedcompare.py \
        --mode xi --diff diff8 \
        --amps amps-dataset.csv --input $dss \
        Raytrace Roulette8 Roulette15
status=$?

# Ring-marked difference image for the finest truncation (montage
# panel); no criterion, as it has no finer reference.
log "-- Roulette15: ring-marked difference images --"
capture $PYTHON $rootdir/RegressionTest/bin/maskedcompare.py --diff-only \
        --mode xi --diff diff15 \
        --amps amps-dataset.csv --input $dss \
        Raytrace Roulette15
s=$?
test $s -ne 0 && status=$s

# --- montage (actual | raytrace / roulette | diff per nterms) -------------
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
              actual/actual-$ff Raytrace/$ff \
              Roulette8/$ff diff8/$ff \
              Roulette15/$ff diff15/$ff
   done
   log "Montages written to montage/ (actual|raytrace / roulette|diff per nterms)."
fi

log ""
log "Compared $(ls Raytrace | wc -l) images per model."
rm -f dataset.tmp
exit $status
