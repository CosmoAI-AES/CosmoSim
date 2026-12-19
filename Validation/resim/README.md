# Roulette resimulation test

This test checks that roulette simulation is consistent when done in
two different ways:

1. **One-step simulation.**  The roulette amplitudes are calculated
   analytically by the C++ backend (`calculateAlphaBeta`) and used
   on the fly to distort the image
   (`python -m CosmoSim --model Roulette`).
   The amplitudes are exported to a CSV file (`--outfile`).

2. **Resimulation.**  The CSV file from step 1 is reloaded and the
   image is regenerated from the stored amplitudes by the
   `RouletteRegenerator` backend
   (`python -m CosmoSim --roulette <csv>`).

The two image sets are compared pixel by pixel.  Because the
resimulation uses exactly the amplitudes, reference point, and source
parameters that were exported from the original simulation, the images
should be identical.

One caveat: the amplitudes are round-tripped through a CSV file, and
`pandas` writes floats with finite precision, so an amplitude can
change in its last bit.  This normally does not affect any pixel, but
a pixel whose source position lands exactly on a pixel boundary may
flip.  The test therefore tolerates differences up to 16 grey levels
on at most 0.01% of the pixels, and fails beyond that.

The dataset covers a wide range of models:

+ Lenses: SIS, Point Mass, and SIE (several axis ratios and
  orientations).
+ Sources: Gaussian sphere (`s`), Gaussian ellipsoid (`e`),
  Sérsic sphere (`SersicSphere`), Sérsic ellipsoid
  (`SersicEllipsoid`), and triangle (`t`), at various positions,
  sizes, and orientations.

(The dataset also included cluster lenses - two two-member
clusters and three single-member clusters in a separate CSV -
until December 2026; cluster resimulation remains covered by
`resim-centred/` and `resim-no-xireference/`.)

Usage:  `./test.sh`  (from this directory).
The script locates the repository root itself, so it can also be run
as `sh Validation/resim/test.sh` from the repository root.
The final report is also written to `test.log` in this directory.

For each image a montage is written to `montage/`, showing the
original image, the difference image, and the resimulated image side
by side (Original | diff | Resim), in the same way as the regression
tests show baseline | diff | test run.  This requires ImageMagick;
the montage is skipped if it is not installed.
