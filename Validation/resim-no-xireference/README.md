# Roulette resimulation test, no-xireference mode — KNOWN FAILURE

This is the same validation as `../resim/` (one-step roulette
simulation vs. resimulation from exported amplitudes), but with
`--no-xireference`: the amplitudes are calculated at the image centre
instead of at the apparent (referenced) position, and the
resimulation places the image using the exported `offsetX`/`offsetY`
columns.

This is the path used for ML data generation, and it is not covered
by the regression tests.

## Status: FAILS

The resimulated images differ from the originals by 0.2–5% (relative
norm), far beyond the CSV round-trip noise tolerated in `../resim/`.
The test is retained because it correctly detects a real
inconsistency:

+ In the original simulation, the C++ backend always draws the
  image with the **apparent position** as the roulette reference
  point (`SimulatorModel::updateApparentAbs()` unconditionally calls
  `setNu(lens->getXi(eta))`, which sets `referenceXi = nu`).

+ With `--no-xireference`, the exported CSV amplitudes are instead
  evaluated at the **image centre** (`SimImage.getData()` calls
  `getAlphaBetas(maxm, pt=centrepoint)` with `centrepoint = (0,0)`).

+ Hence the exported amplitudes do not describe the image that was
  drawn, and no resimulation from them can reproduce it.  The
  exported `offsetX`/`offsetY` are correspondingly always zero
  (with `referenceXi = nu`, `getOffset()` returns zero by
  definition).

The backend contains the machinery intended for centre-referenced
drawing (`SimulatorModel::setXi()` computes `etaOffset`), and
`RouletteRegenerator` expects the exported offsets to be non-trivial,
but the `xireference` flag was never wired into the C++ drawing path
(`updateApparentAbs()` ignores it).

## Consequence for ML data

Datasets generated with `--no-xireference` pair images drawn with
nu-referenced amplitudes with centre-referenced amplitude labels.

## Possible fix (design decision required)

In no-xireference mode the original simulation should draw with the
centre reference point, e.g. `SimulatorModel::update()` calling
`setXi((0,0))` (or the Python `runSim()` calling
`sim.update((0,0))`), so that the drawn image, the exported
amplitudes, and the exported offsets all refer to the same reference
point.  This changes the output images of all `--no-xireference`
runs and was therefore not undertaken as part of the December 2026
review; it needs a maintainer's decision.
