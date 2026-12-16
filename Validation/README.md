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

Run each test with `sh <testdir>/test.sh` from this directory (the
scripts locate the repository root themselves).

## The tests

| Test | Purpose | Status |
|------|---------|--------|
| `resim/` | Roulette amplitudes exported to CSV and reloaded must reproduce the original one-step image (`RouletteRegenerator` vs `--model Roulette`). | **passes** — 16/17 images pixel-identical; one differs on 1 of 360,000 pixels (CSV float precision) |
| `resim-centred/` | The default (`--xireference`) pipeline validated against exact raytracing on the centred dataset, masked within the convergence ring. | **passes** — masked relnorm ≤ 1.9e-2 (threshold 0.025) |
| `resim-no-xireference/` | The ML data path (`--no-xireference`) validated the same way: resimulated images must match exact raytracing within the convergence ring. | **passes** — masked relnorm ≤ 1.9e-2 (threshold 0.025) |
| `cluster-vs-singleton/` | A one-member cluster (member at the origin) must be pixel-identical to the plain lens, in both Raytrace and Roulette mode (`psi_cluster = psi_lens`). | **passes** — pixel-identical in both modes |
| `roulette-vs-raytrace/` | The roulette series must converge to exact raytracing as `nterms` grows (mean error at nterms 15 must not exceed nterms 3). | **passes** — mean relnorm 2.50e-2 (n=3) → 2.40e-2 (n=15) over 71 systems |

## The shared centred dataset

`dataset-centred.csv` is used by both `resim-centred/` and
`resim-no-xireference/`, so that the two tests validate the *same*
systems in the two amplitude-export modes (with and without
`--xireference`).  The systems are centred: each lens is placed
off-origin and the source position is chosen as η = −∇ψ(0), which
puts the primary image — and hence the roulette reference point — at
the image centre.  `generate-centred.py` re-derives and verifies this
construction for every row (|ν| < 0.02, the fix-point threshold of
`Lens::getXi()`).

The dataset covers SIS, Point Mass, and SIE lenses (several axis
ratios and orientations) and Gaussian, Sérsic, and triangle sources.
The lenses are placed off-origin through one-member cluster strings —
the only way to offset the lens centre in the CLI; `cluster-vs-singleton/`
validates that one-member clusters are pixel-identical to plain
lenses.  There are no multi-lens clusters in this dataset;
`resim/` and the regression tests cover clusters.

## Notes on individual tests

+ `resim/` validates the export/import round trip on a wide sample
  of systems (plain lenses and multi-lens clusters, all source
  models), without reference to exact physics.  The amplitudes are
  written by `pandas` with finite precision, so a round trip is not
  bit-exact; tiny differences (up to 16 grey levels on 0.01% of the
  pixels) are tolerated.

+ `resim-centred/` and `resim-no-xireference/` validate the two
  amplitude-export modes against **exact raytracing** (not against
  the one-step drawn image, because the backend always draws with the
  apparent position as reference — an architectural gap for
  uncentred systems; see the README of `resim-no-xireference/`).
  The roulette series converges within radius R = |lens − ν| of the
  reference point (the convergence ring); the comparison is masked to
  the interior of this ring, and the ring is marked on the difference
  images in the montage.  The residual within the ring is the n=8
  truncation error.  For the centred systems the two modes nearly
  coincide; the two tests together cover both code paths.

+ `roulette-vs-raytrace/` is quantitative: the two models are not
  expected to agree exactly, only to converge.  One system in the
  dataset (source exactly at the lens centre) is degenerate — the
  roulette image is blank — and is excluded from the statistics.
  Individual systems may plateau when the image lies near the
  convergence radius of the series; this is a modelling property
  (the series is local around the reference point).

```{admonition} AI caveat
:class: warning
This test suite and the accompanying documentation were drafted by an
AI assistant (OpenCode/GLM) in December 2026, based on the existing
test scripts, the cosmowiki documentation, and the cosmosim2026 paper.
The tests have been run and their outcomes verified as stated above,
but the purposes and root-cause analyses reflect the AI's reading of
the code and history, and should be reviewed by the maintainers.
```
