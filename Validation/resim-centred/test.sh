#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette resimulation validation, centred images, xireference mode.
#
# The default (--xireference) pipeline is validated against exact
# physics on the same systems as ../resim/ (arbitrary lens and source
# positions), with the images centred on the centre of light after
# simulation (--centred) instead of by construction:
#
# 1. Exact raytracing of the same systems (Raytrace/, uncentred).
# 2. One-step roulette simulation (Roulette/), uncentred.  The
#    one-step images provide the reference for the series' own
#    truncation error (see step 5).
# 3. One-step roulette simulation with --centred, exporting the
#    amplitudes to CSV (amps-single.csv, amps-cluster.csv).  The
#    exported centreX/centreY is the centre of light c1, and
#    xiX/xiY is the apparent position nu relative to c1.
# 4. Resimulation from the exported amplitudes (Resim/).  The
#    resimulator draws around the reference point stored in the CSV,
#    so the raster is exactly the image centred on c1.
# 5. Masked comparison of the resimulated and raytraced images.
#
# Frame conventions.  The raytraced image is shifted by -c1 (read from
# the CSV) so that both images live in the centred frame.  Planar
# coordinates map to pixels as (col,row) = (w/2 + x, h/2 - y).
#
# The roulette series around the reference point converges within the
# distance to the nearest lens singularity, R = |lens - nu| (the
# convergence ring); the comparison is masked to the interior of the
# ring and the ring is drawn on the difference image.  Outside the
# ring the truncated series produces artefacts by construction.
#
# Criterion.  The residual inside the ring is dominated by the n=8
# truncation error of the series itself, which varies strongly between
# systems (2e-3 to 3.4e-1 on the present dataset).  The test therefore
# bounds the resim-vs-raytrace error E by the same system's one-step
# vs-raytrace error T (the series' own truncation error, computed in
# the same mask):  the test fails if  E > max(2*T, 0.025)  (norm of the
# difference divided by the pixel count).  The floor catches gross
# misplacement on weakly lensed systems where T is negligible.
#
# Output: masked difference images with the convergence ring marked in
# diff/, montages (Raytrace | diff | Resim) in montage/, and the final
# report (comparison statistics and verdict) on stdout and in test.log.

# --- locate the repository root and the python interpreter -------------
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

dss=../resim/dataset.csv
dsc=../resim/clusters.csv

rm -rf Raytrace Onestep Roulette Resim diff montage stats
rm -f amps.csv amps-single.csv amps-cluster.csv onestep-single.csv onestep-cluster.csv
rm -f test.log test.tmp
mkdir -p Raytrace Onestep Roulette Resim diff

# --- step 1: exact raytracing (uncentred; centred in step 5) ------------
echo "== Step 1: raytrace model =="
$PYTHON -m CosmoSim --model Raytrace -n 8 -Z 600 --csvfile $dss -D Raytrace || exit 1
$PYTHON -m CosmoSim --model Raytrace -n 8 -Z 600 --csvfile $dsc -D Raytrace || exit 1

# --- step 2: one-step roulette (uncentred) ------------------------------
echo "== Step 2: one-step roulette simulation =="
$PYTHON -m CosmoSim --model Roulette -n 8 -Z 600 --csvfile $dss \
        --outfile onestep-single.csv -D Onestep || exit 2
$PYTHON -m CosmoSim --model Roulette -n 8 -Z 600 --csvfile $dsc \
        --outfile onestep-cluster.csv -D Onestep || exit 2

# --- step 3: centred one-step roulette with amplitude export ------------
echo "== Step 3: one-step roulette simulation (centred, xireference) =="
$PYTHON -m CosmoSim --model Roulette -n 8 -Z 600 --centred --csvfile $dss \
        --outfile amps-single.csv -D Roulette || exit 3
$PYTHON -m CosmoSim --model Roulette -n 8 -Z 600 --centred --csvfile $dsc \
        --outfile amps-cluster.csv -D Roulette || exit 3

# --- step 4: resimulation from the exported amplitudes ------------------
echo "== Step 4: resimulation from CSV (xireference) =="
$PYTHON -m CosmoSim -n 8 -Z 600 --roulette amps-single.csv  -D Resim || exit 4
$PYTHON -m CosmoSim -n 8 -Z 600 --roulette amps-cluster.csv -D Resim || exit 4

# --- step 5: masked comparison ------------------------------------------
# From here on the output is the final test report, which is written
# to test.log in addition to stdout.  The comparison is made by
# RegressionTest/bin/maskedcompare.py, shared by all tests that use
# the convergence-ring criterion.
echo "== Step 5: masked comparison (resim vs raytrace) ==" | tee test.log
$PYTHON $rootdir/RegressionTest/bin/maskedcompare.py \
        --mode xi --centred --diff diff \
        --amps amps-single.csv,amps-cluster.csv \
        --input ../resim/dataset.csv,../resim/clusters.csv \
        Raytrace Resim Onestep > test.tmp
status=$?
tee -a test.log < test.tmp
rm -f test.tmp

# --- step 6: montage (Raytrace | diff | Resim) ---------------------------
echo "== Step 6: montage ==" | tee -a test.log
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
      $CONVERT Raytrace/$ff diff/$ff Resim/$ff +append montage/$ff
   done
   echo "Montage written to montage/ (Raytrace | diff | Resim);" \
        | tee -a test.log
   echo "the circle on the diff panel marks the convergence ring." \
        | tee -a test.log
fi

echo "" | tee -a test.log
echo "Compared $(ls Raytrace | wc -l) images." | tee -a test.log
exit $status
