#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Sampled vs. non-sampled raytrace validation.
#
# The --sampled option replaces the analytic lens potential by a
# sampling of psi on the image raster (SampledPsiFunctionLens): the
# deflection (psiX, psiY) is computed by discrete Sobel gradients of
# the sampled grid instead of the analytic derivative.  In Raytrace
# mode the sampled candidate is therefore exact physics up to the
# discretisation error of the sampling grid, which is O(h^2) in the
# grid spacing h and affects the whole raster uniformly.
#
# This test validates that the discretisation leaves the images
# essentially unchanged: the sampled and the analytic raytraced
# images are compared over the whole raster - no mask is needed,
# as there is no series that diverges anywhere - and the test fails
# if the relative norm (Euclidean distance per pixel, as reported by
# compare.py) exceeds 0.0025 on any image.  On the present dataset
# the observed maximum is 5.8e-4 (sis-t15), so the bound has a
# margin of more than four; a gross error (wrong gradient sign or
# scaling, shifted frame) produces norms of a different order of
# magnitude.
#
# The dataset is the 82-system set of ../roulette-vs-raytrace/,
# which carries the legacy SIS and SIE test grids (see the README of
# that test); this test supersedes LegacyTest/SIS and LegacyTest/SIE
# (v3.0 era), which cross-compared the sampled and non-sampled
# raytracing configurations (`pss` vs `rs`) of the named simulators.
#
# Output: difference images in diff/, montages
# (actual | analytic / sampled | diff) in montage/, and the final
# report on stdout and in test.log.
#
# The dataset can be limited to the first $MAXCOUNT systems (e.g.
# MAXCOUNT=12 for a quick check); by default all 82 systems are
# simulated.  The limit is implemented in this script (by
# truncating the dataset), as the simulator's --maxcount option
# applies to the resim path only.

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
dss=../roulette-vs-raytrace/dataset.csv
rm -f dataset.tmp
if test -n "$MAXCOUNT" && test "$MAXCOUNT" != 0
then
   head -n $((MAXCOUNT + 1)) $dss > dataset.tmp
   dss=dataset.tmp
fi

rm -rf Raytrace Sampled actual diff montage
rm -f test.log test.tmp
mkdir -p Raytrace Sampled actual diff

echo "== Raytrace model (analytic) =="
$PYTHON -m CosmoSim --model Raytrace -Z 600 --csvfile $dss \
        --actual -D Raytrace || exit 1
mv Raytrace/actual*png actual

echo "== Raytrace model (sampled) =="
$PYTHON -m CosmoSim --model Raytrace -Z 600 --sampled --csvfile $dss \
        -D Sampled || exit 2

# --- comparison ----------------------------------------------------------
# compare.py gives the verdict: it fails if the relative norm
# exceeds the tolerance on any image.
echo "== Comparison (sampled vs analytic; tolerance 0.0025) ==" | tee test.log
capture $PYTHON $rootdir/RegressionTest/bin/compare.py -t 0.0025 --diff diff \
        Sampled Raytrace
status=$?

# --- montage (actual | analytic / sampled | diff) -------------------------
if test -z "$CONVERT"
then
   log "ImageMagick is not installed - skipping montage."
else
   rm -rf montage
   mkdir -p montage
   for f in Raytrace/*
   do
      ff=`basename $f`
      $rootdir/RegressionTest/bin/montage.sh 2 montage/$ff \
              actual/actual-$ff Raytrace/$ff Sampled/$ff diff/$ff
   done
   log "Montages written to montage/ (actual|analytic / sampled|diff)."
fi

log ""
if test $status -eq 0
then
   log "TEST SUCCEEDED: sampling the lens potential reproduces the"
   log "analytic raytraced images within the tolerance (relnorm <= 0.0025)."
else
   log "TEST FAILED: sampled images deviate from the analytic ones"
   log "beyond the tolerance (relnorm <= 0.0025)."
fi
log "Compared $(ls Raytrace | wc -l) images."
rm -f dataset.tmp
exit $status
