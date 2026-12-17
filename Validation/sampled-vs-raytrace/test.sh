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
# MAXCOUNT=12 for a quick check); by default ($MAXCOUNT unset, empty,
# or 0) all 82 systems are simulated.  The limit is implemented in
# this script (by truncating the dataset), as the simulator's
# --maxcount option applies to the resim path only.

# --- locate the repository root and the python interpreter -------------
. `dirname $0`/../../RegressionTest/bin/env.sh

cd `dirname $0` || exit 1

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
# From here on the output is the final test report, which is written
# to test.log in addition to stdout.  compare.py gives the verdict:
# it fails if the relative norm exceeds the tolerance on any image.
echo "== Comparison (sampled vs analytic; tolerance 0.0025) ==" | tee test.log
$PYTHON $rootdir/RegressionTest/bin/compare.py -t 0.0025 --diff diff \
        Sampled Raytrace > test.tmp
status=$?
tee -a test.log < test.tmp
rm -f test.tmp

# --- montage (actual | analytic / sampled | diff) -------------------------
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
   for f in Raytrace/*
   do
      ff=`basename $f`
      $CONVERT \( actual/actual-$ff Raytrace/$ff +append \) \
                \( Sampled/$ff diff/$ff +append \) \
                -append montage/$ff
   done
   echo "Montages written to montage/ (actual|analytic / sampled|diff)." \
        | tee -a test.log
fi

echo "" | tee -a test.log
if test $status -eq 0
then
   echo "TEST SUCCEEDED: sampling the lens potential reproduces the" \
        | tee -a test.log
   echo "analytic raytraced images within the tolerance (relnorm <= 0.0025)." \
        | tee -a test.log
else
   echo "TEST FAILED: sampled images deviate from the analytic ones" \
        | tee -a test.log
   echo "beyond the tolerance (relnorm <= 0.0025)." | tee -a test.log
fi
echo "Compared $(ls Raytrace | wc -l) images." | tee -a test.log
rm -f dataset.tmp
exit $status
