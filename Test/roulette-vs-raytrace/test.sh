#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette convergence - exploratory test for human inspection.
#
# Created December 2026, alongside the (since removed)
# Validation/roulette-vs-raytrace, which validated the production
# setting (nterms 8) against the finest truncation, nterms 15,
# with the masked convergence-ring criterion.  The coarser
# truncations (nterms 3 and 5) are explored here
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
# The dataset is the shared validation dataset (Validation/dataset.csv);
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
#
# Usage:  test.sh [--clean]
#    --clean  remove the generated output and exit (also what the
#             clean.sh wrapper does); no python is needed for this.

dir=`dirname $0`

# --- the simulated series ---------------------------------------------------
# The Roulette model is simulated for every truncation in $TERMS;
# $REF is the finest one, used as the reference in the masked
# comparison and for the amplitude export.  All per-nterms output
# directories (Roulette<n>/, diff<n>/, stat<n>/) are derived from
# $TERMS, so adding a truncation here is the only change needed.

TERMS="3 5 8 15"
REF=15

outdirs="Raytrace actual montage"
for m in $TERMS; do outdirs="$outdirs Roulette$m diff$m stat$m"; done

# clean() removes all generated output; it is run before a new test
# and by the --clean mode.
clean() {
   rm -rf $outdirs
   rm -f test.log test.tmp amps-dataset.csv dataset.tmp
}

if test "$1" = "--clean"
then
   cd $dir || exit 1
   clean
   exit 0
fi

# --- locate the repository root and the python interpreter -------------
. $dir/../../bin/env.sh

cd $dir || exit 1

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

# --- start: clean output, optionally limit the dataset ---------------------
clean
mkdir -p Raytrace actual montage

dss=$rootdir/Validation/dataset.csv
if test -n "$MAXCOUNT" && test "$MAXCOUNT" != 0
then
   head -n $((MAXCOUNT + 1)) $dss > dataset.tmp
   dss=dataset.tmp
fi

# --- simulation ------------------------------------------------------------
echo "== Raytrace model =="
$PYTHON -m CosmoSim --model Raytrace -Z 600 --csvfile $dss \
        --actual -D Raytrace || exit 1
mv Raytrace/actual*png actual

for m in $TERMS
do
   echo "== Roulette model, nterms=$m =="
   mkdir -p Roulette$m diff$m stat$m
   ampopt=""
   if test $m = $REF
   then
      # Amplitude export: the apparent position recorded in the CSV
      # (independent of nterms) gives the convergence-ring geometry.
      ampopt="--outfile amps-dataset.csv"
   fi
   $PYTHON -m CosmoSim --model Roulette -n $m -Z 600 --csvfile $dss \
           $ampopt -D Roulette$m || exit 2
   $PYTHON $rootdir/bin/compare.py -o stat$m --diff diff$m \
           Roulette$m Raytrace 2>/dev/null | tee stat$m/compare.log
done

# --- report ---------------------------------------------------------------
# The report is written to test.log in addition to stdout.  It is
# informational only; see the header comment.

log "== Summary: unmasked relative norms per nterms =="
capture env TERMS="$TERMS" $PYTHON <<'EOF'
import os, re

for t in os.environ["TERMS"].split():
    m = int(t)
    vals = []
    for line in open(f"stat{m}/compare.log"):
        mt = re.search(r"or ([0-9.eE+-]+) per pizel", line)
        if mt:
            vals.append(float(mt.group(1)))
    if vals:
        print(f"  nterms={m:2d}: mean relnorm = {sum(vals)/len(vals):.3e}   "
              f"max = {max(vals):.3e}   (n = {len(vals)})")
EOF

# --- masked comparison ------------------------------------------------------
# Each coarser truncation is compared with the reference under the
# validation criterion, but informationally (--no-verdict): a coarse
# series is expected to exceed the bound on many systems.  The
# reference itself has no finer truncation, so it gets only
# ring-marked difference images (--diff-only).
ringopts="--mode xi --amps amps-dataset.csv --input $dss"

log ""
log "== Masked comparison (informational, no verdict) =="
for m in $TERMS
do
   test $m = $REF && continue
   log "-- candidate Roulette$m, reference Roulette$REF --"
   capture $PYTHON $rootdir/bin/maskedcompare.py --no-verdict \
           $ringopts --diff diff$m \
           Raytrace Roulette$m Roulette$REF
done
log "-- Roulette$REF: ring-marked difference images --"
capture $PYTHON $rootdir/bin/maskedcompare.py --diff-only \
        $ringopts --diff diff$REF \
        Raytrace Roulette$REF

# --- montage (actual | raytrace / roulette | diff per nterms) -------------
if test -z "$CONVERT"
then
   log "ImageMagick is not installed - skipping montage."
else
   for f in Raytrace/*
   do
      ff=`basename $f`
      panels="actual/actual-$ff Raytrace/$ff"
      for m in $TERMS
      do
         panels="$panels Roulette$m/$ff diff$m/$ff"
      done
      $rootdir/bin/montage.sh 2 montage/$ff $panels
   done
   log "Montages written to montage/ (actual|raytrace / roulette|diff per nterms)."
fi

log ""
log "Exploratory test - no verdict; inspect montage/ and test.log."
rm -f dataset.tmp
exit 0
