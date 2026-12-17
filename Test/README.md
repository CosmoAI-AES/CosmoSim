These tests are old and may not work.  The RegressionTest directory
provides a range of up to date tests.  Other tests are made on the
web page https://cosmoai-aes.github.io/.

The tests in this directory that were still viable as validations
have been modernised and moved to the Validation directory
(December 2026); see Validation/README.md.  The `resim` test, which
was briefly hosted here as `Test/resim/`, has likewise been moved to
`Validation/resim/`.

This directory is retained as examples of tests that may be needed.
They should be reviewed and possibly rewritten as Jupyter notebook tests
on the web page.

## New tests

+ **roulette-vs-raytrace/** — created December 2026 (the only
  runnable test here; see above): exploratory convergence test for
  human inspection, run with the current simulator on the
  `Validation/roulette-vs-raytrace/` dataset.  The same systems are
  raytraced and simulated with the Roulette model at nterms 3, 5,
  and 15; per-image statistics, masked (convergence-ring) error
  tables, ring-marked difference images, and montages are produced.
  There is no pass/fail verdict: the coarse truncations are expected
  to exceed the validation bound on many systems, which is what
  convergence means.  This takes over the nterms 3 and 5 runs from
  `Validation/roulette-vs-raytrace/`, which now validates the
  production setting (nterms 8) against the finest truncation
  (nterms 15) under the masked criterion; see Validation/README.md.

## Legacy tests

All scripts date from the v3.0 era and use paths and options
(`pythonenv/`, `CosmoSimPy/`, named simulator configurations) that no
longer exist; they are kept as documentation of what was tested, not
as runnable tests.

+ **Cluster/** — `make.sh`/`make1.sh` simulate the same systems
  (`singleton.csv`) as plain lenses (`reference.csv`) and as
  one-member clusters, in both Raytrace and Roulette mode, and
  compare the images pixel by pixel; `cluster.sh` runs the
  whole-cluster datagen.  Purpose: a one-member cluster with the
  member at the origin must be identical to the plain lens
  (ψ_cluster = ψ_lens).  *Superseded by
  `Validation/cluster-vs-singleton/`* (the same comparison, now
  passing) and by the `RegressionTest/cluster-*` tests for
  multi-lens clusters.

+ **constellation/** — raytraces a small dataset
  (`constellation.csv`) of source *constellations*: images made of
  several Gaussian/ellipsoid sources lensed by a SIS.  Purpose:
  demonstrate the multi-source constellation feature.  No
  validation or regression test covers this yet.


+ **roulette/** — convergence of the roulette series: the same
  systems are raytraced and simulated with the Roulette model at
  nterms 3, 5, and 15; per-image statistics, difference images,
  and a LaTeX report are produced.  Purpose: the roulette image
  must approach the exact image as nterms grows.  *Superseded by
  `Validation/roulette-vs-raytrace/`.*

+ **roulette-xiref/** — the same comparison run with
  `--xireference` (the dataset file is missing from the directory).
  *Superseded by `Validation/roulette-vs-raytrace/`.*

+ **roulettegen/** — round trip through the amplitude CSV: a
  no-xireference one-step roulette simulation exports amplitudes,
  the `roulettegen` module resimulates from the CSV, and the images
  are compared with a masked comparison; point-mass systems
  (`pm.csv`) and a mixed debug dataset (`debug.csv`).
  Purpose: the exported amplitudes must suffice to reproduce the
  image.  *Superseded by `Validation/resim/` (the round trip, now
  in xireference mode) and `Validation/resim-no-xireference/`
  (the no-xireference path, validated against exact raytracing).*

+ **SIS/** and **SIE/** — cross-backend consistency: `sis.sh` and
  `sie.sh` run the shared datasets (`../sis.csv`, `../sie.csv`)
  through several named simulator configurations (`ss`, `pss`,
  `fs`, `rs` resp. `srousie`, `sraysie`, `rousie`, `raysie` —
  sampled/fast/roulette/raytrace variants), and `compare.sh` cross-
  compares the outputs.  Purpose: all backends must produce the
  same images.  The configuration names no longer exist;
  superseded by the `RegressionTest/roulette`, `raytrace`, and
  `sampled-*` regression tests and by
  `Validation/roulette-vs-raytrace/`.

+ **tweak2/** — not a validation: individual exported amplitudes
  (e.g. `alpha[5][2]`, `beta[5][2]`) are scaled up or zeroed
  (`tweak.py`) and the systems are resimulated, producing a LaTeX
  report.  Purpose: visualise what each roulette amplitude encodes
  (image morphology terms).  Not superseded; potentially useful as
  a notebook for the wiki.

+ **TeX/** and **TeX/SIE/** — not tests: symbolic generation of the
  roulette amplitude tables (`sis7`, `chris7`, `bd7` for SIS and
  `chris3`, `bd3` for SIE, to order 8) as sorted `.txt` files — the
  format read by the `Amplitudes` class — and as `.tex` tables for
  the papers.

+ `sie.csv`, `sis.csv` — datasets used by **SIE/**, **SIS/**, and
  **Cluster/**: Sérsic sources lensed by SIE (various axis ratios
  and orientations) and SIS, respectively.

+ `spheres.csv` — legacy v2 dataset (Gaussian spheres and
  ellipsoids, lens type given per row); not used by any current
  script.
