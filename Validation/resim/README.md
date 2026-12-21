# Roulette resimulation test

This test checks that roulette simulation is consistent when done
in two different ways:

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
resimulation uses exactly the amplitudes, reference point, and
source parameters that were exported from the original simulation,
the images should be identical.

One caveat: the amplitudes are round-tripped through a CSV file, and
`pandas` writes floats with finite precision, so an amplitude can
change in its last bit.  This normally does not affect any pixel,
but a pixel whose source position lands exactly on a pixel boundary
may flip.  The criterion of `bin/pixeldiff.py` therefore tolerates
differences up to 16 grey levels on at most 0.01% of the pixels,
and fails beyond that: a small number of small, isolated
differences is round-trip noise, while anything systematic fails
the bound.  On the recorded run (December 2026) the images are
pixel-identical on all 12 systems.

## Dataset and provenance

The dataset covers a wide range of models:

+ Lenses: SIS, Point Mass, and SIE (several axis ratios and
  orientations).
+ Sources: Gaussian sphere (`s`), Gaussian ellipsoid (`e`),
  Sérsic sphere (`SersicSphere`), Sérsic ellipsoid
  (`SersicEllipsoid`), and triangle (`t`), at various positions,
  sizes, and orientations.

The dataset also included cluster lenses — two two-member clusters
and three single-member clusters in a separate CSV — until
December 2026, when the clusters were dropped as the test moved
onto the shared driver, and the same happened to the two
`resim-*` variants.  No resim test now covers cluster lenses;
cluster superposition without resimulation remains covered by
`../cluster-raytrace/` and `../cluster-roulette/`.

## Usage

`./test.sh` from this directory, or
`sh Validation/resim/test.sh` from the repository root.
By default all 12 systems are simulated; set `MAXCOUNT=N` to limit
the run to the first N systems.  The commands being compared are
stated in `validation.conf` in this directory; the simulation,
comparison, montage, and reporting skeleton is provided by the
shared driver `bin/validation.sh` (the resimulation reads the
amplitudes file that the one-step simulation exports — the driver
runs the baseline first, in this directory).

The final report is also written to `test.log` in this directory.
For each image a montage (actual | one-step / resim | diff) is
written to `montage/`, in the same way as the other validation
tests; this requires ImageMagick, and the montage step is skipped
with a message if it is not installed.
