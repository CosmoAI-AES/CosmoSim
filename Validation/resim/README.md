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
parameters that were exported from the original simulation, the
images should be identical.

One caveat: the amplitudes are round-tripped through a CSV file, and
`pandas` writes floats with finite precision, so an amplitude can
change in its last bit.  This normally does not affect any pixel, but
a pixel whose source position lands exactly on a pixel boundary may
flip.  The test therefore tolerates differences up to 16 grey levels
on at most 0.01% of the pixels, and fails beyond that.

## Dataset

The test uses the shared centred dataset `../dataset-centred.csv`,
the same dataset as `resim-no-xireference/`, so that the two tests
validate the same systems in the two different modes (with and
without `--xireference`).

The systems are centred: each lens is placed off-origin and the
source position is chosen so that the primary image — the roulette
reference point — falls at the image centre (see
`../generate-centred.py`).  The dataset covers SIS, Point Mass, and
SIE lenses (several axis ratios and orientations) and Gaussian,
Sérsic, and triangle sources.  The lenses are placed off-origin
through one-member cluster strings, the only way to offset the lens
centre in the CLI; one-member clusters are validated to be
pixel-identical to plain lenses by `../cluster-vs-singleton/`.

## Usage

`./test.sh` (from this directory), or
`sh Validation/resim/test.sh` from the repository root.
The script locates the repository root itself.

For each image a montage is written to `montage/`, showing the
original image, the difference image, and the resimulated image side
by side (Original | diff | Resim).  This requires ImageMagick; the
montage is skipped if it is not installed.
