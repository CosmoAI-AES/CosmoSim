# Validation tests

This directory collects tests that **validate the simulator against
mathematical invariants** — properties that must hold for the code to
be correct, independent of any particular baseline.

This is distinct from `RegressionTest/`, which compares against stored
baseline images to detect *changes* over time.  Several of the tests
below overlap with regression tests; they are kept here because they
state an explicit mathematical property and can be run on their own,
e.g. after refactoring, without relying on stored baselines.

The old `Test/` directory contains broken v3.0-era scripts that were
used the same way; the ones that could be revived have been modernised
and moved here (see each test's header for its provenance).

## The tests

| Test | Purpose | Status |
|------|---------|--------|
| `resim/` | Roulette amplitudes exported to CSV and reloaded must reproduce the original one-step image (`RouletteRegenerator` vs `--model Roulette`, with `--xireference`). | **passes** — 16/17 images pixel-identical; 1 image differs on 1 of 360,000 pixels by 8 grey levels due to CSV float precision |
| `resim-no-xireference/` | Same round trip without `--xireference` (amplitudes at the image centre, resimulation via `offsetX`/`offsetY`).  This is the ML data-generation path. | **fails (known issue)** — see that test's README for the root-cause analysis |
| `cluster-vs-singleton/` | A one-member cluster (member at the origin) must be pixel-identical to the plain lens, in both Raytrace and Roulette mode (`psi_cluster = psi_lens`). | **passes** — pixel-identical in both modes |
| `roulette-vs-raytrace/` | The roulette series must converge to exact raytracing as `nterms` grows (mean error at nterms 15 must not exceed nterms 3). | **passes** — mean relnorm 2.50e-2 (n=3) → 2.40e-2 (n=15) over 71 systems |

Run each test with `sh <testdir>/test.sh` from this directory (the
scripts locate the repository root themselves).

## Notes on individual tests

+ `resim/` and `resim-no-xireference/` cover the CSV export/import
  round trip.  The amplitudes are written by `pandas` with finite
  precision, so a round trip is not bit-exact; the tests therefore
  tolerate tiny differences (up to 16 grey levels on 0.01% of pixels).

+ `roulette-vs-raytrace/` is quantitative: the two models are not
  expected to agree exactly, only to converge.  One system in the
  dataset (source exactly at the lens centre) is degenerate — the
  roulette image is blank — and is excluded from the statistics.
  Individual systems may plateau when the image lies near the
  convergence radius of the series; this is a modelling property
  (the series is local around the reference point).

+ `resim-no-xireference/` fails because the CSV amplitudes
  (evaluated at the image centre) do not describe the image that
  was drawn (which always uses the apparent position as reference).
  This is an architectural gap, not a numerical error; see the
  README in that directory.

```{admonition} AI caveat
:class: warning
This test suite and the accompanying documentation were drafted by an
AI assistant (OpenCode/GLM) in December 2026, based on the existing
test scripts, the cosmowiki documentation, and the cosmosim2026 paper.
The tests have been run and their outcomes verified as stated above,
but the purposes and root-cause analyses reflect the AI's reading of
the code and history, and should be reviewed by the maintainers.
```
