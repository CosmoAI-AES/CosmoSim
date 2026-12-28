#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg+sprofessor@schaathun.net>
#
# Regression test for the SIE term-table data: the sietables
# generator and the shipped sie15.tbl.
#
# Five checks (stems).  The verdict of each is written to
# <stem>.status, logs and generated files are kept for
# inspection, and the script exits non-zero if any check fails.
#
#   tbl07     - the generator output at order 7 is compared byte
#               for byte with the committed baseline (comment
#               lines are stripped first - the header carries
#               the generation date).  This pins the whole code
#               path (sietables and sie2026's recurrence and
#               simplification) at a regeneration-feasible order.
#   sie15sha  - the shipped src/CosmoSim/sie15.tbl must be
#               byte-identical to the validated artifact
#               (pinned SHA-256 in siecheck.py).
#   sie15amp  - the assembly section of the shipped file is
#               recomputed from the combinatorial definition and
#               must match exactly (siecheck.py).
#   sie15psi  - the potential derivative sections of the shipped
#               file are checked against the generator
#               recurrence: orders 2..8 exactly against the
#               tbl07 output, higher orders by exact rational
#               evaluation of the raw recurrence (siecheck.py).
#               This covers the expensive half of sie15.tbl
#               without regenerating it - find_exp_cof(16)
#               costs hours and is deliberately never run here.
#   sie15eval - the amplitudes are evaluated through the C++
#               table mode (getSIEAmplitudes()) and compared with
#               the committed golden values; this fails outright
#               if the term-table file is missing and the
#               order-10 expression fallback loads instead.
#
# Division of labour: algebraic equivalence and high-precision
# truth filtering are provided under Test/termtables (see
# Notes/term-table-report.md); this directory provides the
# regression (byte and consistency) side, per the convention of
# RegressionTest/amplitudes.
#
# This is the single entry point for all use of the test.
# Usage:  sh runtest.sh [stem ...]
#         (default: all five checks)

cd `dirname $0` || exit 1
. ../../bin/env.sh

# Byte-exact comparison requires a machine-independent collation
# (see RegressionTest/amplitudes/runtest.sh).
export LC_ALL=C

result=0

# run <stem> <command ...>
# Runs the check, writes <stem>.status, and shows the log (the
# checks print a short summary).
run () {
   stem=$1 ; shift
   rm -f $stem.status $stem.log
   if "$@" > $stem.log 2>&1
   then
      echo Regression test succeeds > $stem.status
   else
      echo SIE table discrepancy > $stem.status
      result=1
   fi
   cat $stem.log
   cat $stem.status
}

run_tbl07 () {
   rm -f tbl07.txt tbl07.new tbl07.log tbl07.status
   # The generator writes a comment header (required: the C++
   # loader recognises the format by it) which includes the date,
   # so comments are stripped before the byte comparison.
   if $PYTHON -m CosmoSim.Roulettes.sietables 7 --output tbl07.txt \
         > tbl07.log 2>&1 \
      && head -1 tbl07.txt | grep -q "^#" \
      && grep -v "^#" tbl07.txt > tbl07.new \
      && diff -q tbl07.new tbl07.baseline
   then
      echo Regression test succeeds > tbl07.status
      echo "tbl07: order-7 generator output matches the baseline"
   else
      echo SIE table discrepancy > tbl07.status
      test -r tbl07.new && diff tbl07.new tbl07.baseline
      echo "tbl07: see tbl07.log for the generator output" >&2
      result=1
   fi
   cat tbl07.status
}

run_sie15psi () {
   # Tier 1 of the psi check compares against a freshly generated
   # order-7 table; reuse the tbl07 output when it exists.
   test -r tbl07.txt || \
      $PYTHON -m CosmoSim.Roulettes.sietables 7 --output tbl07.txt \
         > tbl07.log 2>&1
   run sie15psi $PYTHON siecheck.py psi --reference tbl07.txt
}

test $# -gt 0 || set -- tbl07 sie15sha sie15amp sie15psi sie15eval
for stem
do
   case $stem in
   tbl07)      run_tbl07 ;;
   sie15sha)   run sie15sha $PYTHON siecheck.py sha ;;
   sie15amp)   run sie15amp $PYTHON siecheck.py amp ;;
   sie15psi)   run_sie15psi ;;
   sie15eval)  run sie15eval $PYTHON siecheck.py eval \
                     --baseline sie15eval.baseline ;;
   *) echo "runtest.sh: unknown check $stem" >&2 ; result=1 ;;
   esac
done

test $result -eq 0 || echo "SIE table regression test FAILED" >&2
exit $result
