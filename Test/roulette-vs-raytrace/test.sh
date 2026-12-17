#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette convergence - exploratory test for human inspection.
#
# Created December 2026, when Validation/roulette-vs-raytrace adopted
# the masked convergence-ring criterion on the production setting
# (nterms 8 validated against the finest truncation, nterms 15).
# The coarser truncations (nterms 3 and 5) are explored here
# instead:  the same systems are raytraced and simulated with the
# Roulette model at nterms 3, 5, and 15, and the convergence is
# documented with per-image statistics, masked (convergence-ring)
# error tables, ring-marked difference images, and montages.
#
# This is exploratory: there is no pass/fail verdict (the masked
# comparisons run with --no-verdict).  The masked tables show each
# coarse truncation against the nterms 15 reference with the
# validation criterion, max(2*T, 0.025), but a coarse series is
# expected to exceed that bound on many systems - that is what
# convergence means - so the bound violations are reported as
# information and the exit status is always zero once the
# simulations succeed.
#
# The dataset is the validation test's dataset.csv; the number of
# systems can be limited to the first $MAXCOUNT (e.g. MAXCOUNT=12
# for a quick check); by default all systems are simulated.  The
# limit is implemented in this script (by truncating the dataset),
# as the simulator's --maxcount option applies to the resim path
# only.
#
# Output: per-image stats in stat<n>/, difference images with the
# convergence ring marked in diff<n>/, montages (actual | raytrace /
# roulette | diff per nterms) in montage/, and the report on stdout
# and in test.log.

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
dss=$rootdir/Validation/roulette-vs-raytrace/dataset.csv
if test -n "$MAXCOUNT" && test "$MAXCOUNT" != 0
then
   head -n $((MAXCOUNT + 1)) $dss > dataset.tmp
   dss=dataset.tmp
fi

rm -rf Raytrace actual Roulette3 Roulette5 Roulette15 diff3 diff5 diff15 stat3 stat5 stat15 montage
rm -f test.log test.tmp amps-dataset.csv
mkdir -p Raytrace actual montage

echo "== Raytrace model =="
$PYTHON -m CosmoSim --model Raytrace -Z 600 --csvfile $dss \
        --actual -D Raytrace || exit 1
mv Raytrace/actual*png actual

for m in 3 5 15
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

# --- report ---------------------------------------------------------------
# The report is written to test.log in addition to stdout.  It is
# informational only; see the header comment.

log "== Summary: unmasked relative norms per nterms =="
capture $PYTHON <<'EOF'
import re

for m in (3, 5, 15):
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
log "== Masked comparison (informational, no verdict) =="
for m in 3 5
do
   log "-- candidate Roulette$m, reference Roulette15 --"
   capture $PYTHON $rootdir/RegressionTest/bin/maskedcompare.py --no-verdict \
           --mode xi --diff diff$m \
           --amps amps-dataset.csv --input $dss \
           Raytrace Roulette$m Roulette15
done
log "-- Roulette15: ring-marked difference images --"
capture $PYTHON $rootdir/RegressionTest/bin/maskedcompare.py --diff-only \
        --mode xi --diff diff15 \
        --amps amps-dataset.csv --input $dss \
        Raytrace Roulette15

# --- montage (actual | raytrace / roulette | diff per nterms) -------------
if test -z "$CONVERT"
then
   log "ImageMagick is not installed - skipping montage."
else
   rm -rf montage
   mkdir -p montage
   for f in Roulette3/*
   do
      ff=`basename $f`
      $rootdir/RegressionTest/bin/montage.sh 2 montage/$ff \
              actual/actual-$ff Raytrace/$ff \
              Roulette3/$ff diff3/$ff \
              Roulette5/$ff diff5/$ff \
              Roulette15/$ff diff15/$ff
   done
   log "Montages written to montage/ (actual|raytrace / roulette|diff per nterms)."
fi

log ""
log "Exploratory test - no verdict; inspect montage/ and test.log."
rm -f dataset.tmp
exit 0
