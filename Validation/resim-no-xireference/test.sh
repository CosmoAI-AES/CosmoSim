#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Roulette resimulation validation, centred images, no-xireference mode.
#
# The --no-xireference mode is the ML data-generation path: the roulette
# amplitudes are evaluated at the image centre instead of at the apparent
# position.  For a lens at the origin the image centre is the lens
# singularity, where the series does not exist; the test therefore uses
# the same systems as ../resim/ (arbitrary lens and source positions)
# and centres the image on the centre of light after simulation
# (--centred).  In the centred frame the reference point is the centre
# of light c1, the lens has moved off the origin, and the amplitudes
# are finite.  The pipeline is validated against exact physics:
#
# 1. Exact raytracing of the same systems (Raytrace/, uncentred).
# 2. One-step roulette simulation (Roulette/), uncentred.  The
#    one-step images provide the reference for the series' own
#    truncation error (see step 5).
# 3. One-step roulette simulation with --no-xireference --centred,
#    exporting the amplitudes to CSV (amps-single.csv,
#    amps-cluster.csv).  The exported centreX/centreY is the centre
#    of light c1, and offsetX/offsetY is the source offset at c1
#    (required by the resimulator to place the source).
# 4. Resimulation from the exported amplitudes with --no-xireference
#    (Resim/).  The resimulator draws around the origin with the
#    exported offset, so the raster is exactly the image centred
#    on c1.
# 5. Masked comparison of the resimulated and raytraced images.
#
# Frame conventions.  The raytraced image is shifted by -c1 (read from
# the CSV) so that both images live in the centred frame.  Planar
# coordinates map to pixels as (col,row) = (w/2 + x, h/2 - y).
#
# The roulette series around the reference point converges within the
# distance to the nearest lens singularity, R = |lens - c1| (the
# convergence ring); the comparison is masked to the interior of the
# ring and the ring is drawn on the difference image.  Outside the
# ring the truncated series produces artefacts by construction.
#
# Criterion.  The residual inside the ring is dominated by the n=8
# truncation error of the series itself, which varies strongly between
# systems.  The test therefore bounds the resim-vs-raytrace error E by
# the same system's one-step-vs-raytrace error T (the truncation error
# of the series at its native, apparent-position anchor, computed in
# the same mask):  the test fails if  E > max(2*T, 0.025)  (norm of
# the difference divided by the pixel count).  Anchoring the series at
# the centre of light instead of the apparent position changes the
# truncation error by less than the factor 2 on the present dataset;
# the floor catches gross misplacement (e.g. wrong source offsets) on
# weakly lensed systems where T is negligible.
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
echo "== Step 3: one-step roulette simulation (centred, no-xireference) =="
$PYTHON -m CosmoSim --model Roulette -n 8 -Z 600 --no-xireference --centred \
        --csvfile $dss --outfile amps-single.csv -D Roulette || exit 3
$PYTHON -m CosmoSim --model Roulette -n 8 -Z 600 --no-xireference --centred \
        --csvfile $dsc --outfile amps-cluster.csv -D Roulette || exit 3

# --- step 4: resimulation from the exported amplitudes ------------------
echo "== Step 4: resimulation from CSV (no-xireference) =="
$PYTHON -m CosmoSim -n 8 -Z 600 --no-xireference --roulette amps-single.csv  -D Resim || exit 4
$PYTHON -m CosmoSim -n 8 -Z 600 --no-xireference --roulette amps-cluster.csv -D Resim || exit 4

# --- step 5: masked comparison ------------------------------------------
# From here on the output is the final test report, which is written
# to test.log in addition to stdout.  The comparison is made by
# RegressionTest/bin/maskedcompare.py, shared by all tests that use
# the convergence-ring criterion.
echo "== Step 5: masked comparison (resim vs raytrace) ==" | tee test.log
$PYTHON $rootdir/RegressionTest/bin/maskedcompare.py \
        --mode noxi --centred --diff diff \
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
