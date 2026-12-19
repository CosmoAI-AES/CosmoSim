#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Shared driver for the validation tests that compare two sets of
# images made with two different CosmoSim commands - a baseline
# command and a test command - plus, for the masked criterion, a
# third reference command providing the baseline's own error.
#
# Usage:  validation.sh CONFIGFILE
#
# Run with the test directory as the working directory.  Each test's
# test.sh is a thin wrapper that cds to the test directory and calls
# this script; CONFIGFILE (validation.conf, kept in the test
# directory) is sourced and states the commands being compared:
#
#   DATASET       - optional systems file, passed as --csvfile through
#                   the $dss placeholder; tests whose commands carry
#                   their own different CSV files leave it unset
#                   (MAXCOUNT then does not apply)
#   BASELINE_LABEL, BASELINE_DIR, BASELINE_CMD
#                 - the baseline simulation: log label, output
#                   directory (-D), and CosmoSim options
#   TEST_LABEL, TEST_DIR, TEST_CMD - the test simulation likewise
#   PREP_LABEL, PREP_DIR, PREP_CMD - optional preparation simulation
#                   run before all others; conventional carrier of
#                   --outfile for tests whose later commands read the
#                   exported file (e.g. the resim tests' amplitudes)
#   REFERENCE_LABEL, REFERENCE_DIR, REFERENCE_CMD - optional third
#                   simulation; required by the masked criterion,
#                   whose T is the baseline's error
#                   against it
#   CRITERION     - "tolerance" (fixed relnorm bound), "masked"
#                   (the convergence-ring criterion of
#                   bin/maskedcompare.py:  fail if E > max(FACTOR*T,
#                   FLOOR) inside the ring), or "pixeldiff"
#                   (bin/pixeldiff.py:  fail if any pixel differs by
#                   more than MAXDIFF grey levels, or more than
#                   MAXFRAC of the pixels differ at all)
#   TOLERANCE     - the bound for criterion=tolerance
#   FACTOR, FLOOR - the parameters for criterion=masked
#   MASKED_ARGS   - the maskedcompare.py options for criterion=masked
#                   (--mode, --amps, --input, optionally --centred),
#                   a free-form string with $dss available; the
#                   comparison directories are appended by the driver.
#                   With --centred, maskedcompare.py shifts the
#                   baseline by -c1 in memory and writes colour
#                   copies to $BASELINE_DIR-centred, which the
#                   montage uses as the baseline panel (the original
#                   baseline files are never modified)
#   MAXDIFF, MAXFRAC - the parameters for criterion=pixeldiff
#   SUCCESS_MSG, FAIL_MSG - the verdict messages for test.log
#   MONTAGE_DESC  - caption logged for the montage layout
#
# The *_CMD strings are evaluated by the shell at run time; quoted
# with single quotes in the config, they may use $dss - the dataset
# path, honouring MAXCOUNT.  The commands run in the test directory,
# and the preparation (PREP), baseline, and reference simulations run
# before the test, so files they export (e.g. --outfile) are
# available to the test command by file name - the chaining the
# resim tests rely on.
#
# The driver provides the whole skeleton these tests share: the
# report helpers (writing test.log), the MAXCOUNT dataset
# truncation, output cleanup, the simulation runs (moving --actual
# images to actual/), the comparison verdict (bin/compare.py for
# tolerance, bin/maskedcompare.py for masked, bin/pixeldiff.py for
# pixeldiff), the montage, and the
# final report.  See Validation/sampled-vs-* for examples.

# --- locate the repository root and the python interpreter -------------
. `dirname $0`/env.sh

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

# --- configuration --------------------------------------------------------
conf=$1
test -n "$conf" || { echo "validation.sh: no config file given" >&2 ; exit 64 ; }
test -f "$conf" || { echo "validation.sh: no such config file: $conf" >&2 ; exit 64 ; }
. ./"$conf"

for var in BASELINE_DIR BASELINE_CMD TEST_DIR TEST_CMD CRITERION
do
   eval "test -n \"\$$var\"" || {
      echo "validation.sh: $var is not set in $conf" >&2 ; exit 64 ; }
done

# The relative criteria need the reference simulation (the T error).
case $CRITERION in
masked)
   for var in REFERENCE_DIR REFERENCE_CMD
   do
      eval "test -n \"\$$var\"" || {
         echo "validation.sh: $var is not set in $conf (required for criterion $CRITERION)" >&2 ; exit 64 ; }
   done
   ;;
esac

# --- optional dataset ------------------------------------------------------
# DATASET is optional:  tests whose two commands carry their own
# different --csvfile files (e.g. cluster-raytrace) do not set it,
# and the MAXCOUNT truncation is skipped.  When set, $dss (possibly
# truncated to the first $MAXCOUNT systems, as the simulator's
# --maxcount option applies to the resim path only) is available to
# the command templates.
dss=""
rm -f dataset.tmp
if test -n "$DATASET"
then
   dss=$DATASET
   if test -n "$MAXCOUNT" && test "$MAXCOUNT" != 0
   then
      head -n $((MAXCOUNT + 1)) $dss > dataset.tmp
      dss=dataset.tmp
   fi
fi

# --- output directories ---------------------------------------------------
rm -rf $PREP_DIR $BASELINE_DIR $BASELINE_DIR-centred $TEST_DIR \
       $REFERENCE_DIR actual diff montage
rm -f test.log test.tmp
mkdir -p $PREP_DIR $BASELINE_DIR $TEST_DIR $REFERENCE_DIR actual diff

# --- simulations ----------------------------------------------------------
# run_sim CODE LABEL DIR CMD : simulate with the given options (-D DIR)
# and move any actual images (written by --actual into DIR) to actual/.
# CODE is the exit status used if the simulation fails.
run_sim() {
   echo "== $2 =="
   eval \$PYTHON -m CosmoSim $4 -D $3 || exit $1
   mv $3/actual*png actual 2>/dev/null
}
test -z "$PREP_CMD" || \
   run_sim 4 "$PREP_LABEL" $PREP_DIR "$PREP_CMD"
test -z "$REFERENCE_CMD" || \
   run_sim 1 "$REFERENCE_LABEL" $REFERENCE_DIR "$REFERENCE_CMD"
run_sim 2 "$BASELINE_LABEL" $BASELINE_DIR "$BASELINE_CMD"
run_sim 3 "$TEST_LABEL" $TEST_DIR "$TEST_CMD"

# --- comparison -----------------------------------------------------------
# compare.py / maskedcompare.py / pixeldiff.py give the verdict.
case $CRITERION in
tolerance)
   echo "== Comparison ($TEST_LABEL vs $BASELINE_LABEL; tolerance $TOLERANCE) ==" | tee test.log
   capture $PYTHON $rootdir/bin/compare.py -t $TOLERANCE --diff diff \
           $TEST_DIR $BASELINE_DIR
   status=$?
   ;;
masked)
   echo "== Masked comparison: $TEST_LABEL vs $BASELINE_LABEL, E <= max($FACTOR*T, $FLOOR) ==" | tee test.log
   # MASKED_ARGS goes through eval so that $dss expands in the config
   # string (like the simulation command variables).
   eval capture \$PYTHON $rootdir/bin/maskedcompare.py $MASKED_ARGS \
           --factor $FACTOR --floor $FLOOR --diff diff \
           $BASELINE_DIR $TEST_DIR $REFERENCE_DIR
   status=$?
   ;;
pixeldiff)
   echo "== Pixel-wise comparison: $TEST_LABEL vs $BASELINE_LABEL, max |diff| <= $MAXDIFF on <= $MAXFRAC of the pixels ==" | tee test.log
   capture $PYTHON $rootdir/bin/pixeldiff.py \
           --maxdiff $MAXDIFF --maxfrac $MAXFRAC --diff diff \
           $BASELINE_DIR $TEST_DIR
   status=$?
   ;;
*)
   echo "validation.sh: unknown criterion: $CRITERION" >&2
   exit 64
   ;;
esac

# --- verdict --------------------------------------------------------------
log ""
if test $status -eq 0
then
   log "$SUCCESS_MSG"
else
   log "$FAIL_MSG"
fi

# --- montage (actual | baseline / test | diff) ------------------------------
if test -z "$CONVERT"
then
   log "ImageMagick is not installed - skipping montage."
else
   rm -rf montage
   mkdir -p montage
   # With the centred masked criterion, the baseline panel of the
   # montage is the -c1 shifted copy that maskedcompare.py writes to
   # $BASELINE_DIR-centred, so that it aligns with the test and diff
   # panels; the original baseline images stay in the default frame.
   bdir=$BASELINE_DIR
   if test -n "$(ls -A $BASELINE_DIR-centred 2>/dev/null)"
   then
      bdir=$BASELINE_DIR-centred
   fi
   for f in $BASELINE_DIR/*
   do
      ff=`basename $f`
      $rootdir/bin/montage.sh 2 montage/$ff \
              actual/actual-$ff $bdir/$ff $TEST_DIR/$ff diff/$ff
   done
   log "Montages written to montage/ ($MONTAGE_DESC)."
fi

log ""
log "Compared $(ls $BASELINE_DIR | wc -l) images."
rm -f dataset.tmp
exit $status
