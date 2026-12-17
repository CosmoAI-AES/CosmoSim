These tests are old and may not work.  The RegressionTest directory
provides a range of up to date tests.  Other tests are made on the
web page https://cosmoai-aes.github.io/.

The tests that were still viable as validations have been modernised
and moved to the Validation directory (December 2026); see
Validation/README.md.  The `resim` test, which was briefly hosted in
`Test/` as `Test/resim/`, has likewise been moved to
`Validation/resim/`.

This directory (split off from `Test/` in December 2026) is retained
as examples of tests that may be needed.  They should be reviewed and
possibly rewritten as Jupyter notebook tests on the web page.

## Legacy tests

All scripts date from the v3.0 era and use paths and options
(`pythonenv/`, `CosmoSimPy/`, named simulator configurations) that no
longer exist; they are kept as documentation of what was tested, not
as runnable tests.

+ **roulette-xiref/** — the same comparison run with
  `--xireference` (the dataset file was missing from the directory).
  *Superseded by `Validation/roulette-vs-raytrace/`; the directory
  has been removed (December 2026).*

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
  same images.  The configuration names no longer exist.
  *Superseded by `Validation/roulette-vs-raytrace/` (roulette vs
  raytrace), `Validation/sampled-vs-raytrace/`, and
  `Validation/sampled-vs-roulette/` (sampled vs non-sampled), which
  run the legacy grids via the shared 82-system dataset; the
  directories have been removed (December 2026).*

+ **tweak2/** — not a validation: individual exported amplitudes
  (e.g. `alpha[5][2]`, `beta[5][2]`) are scaled up or zeroed
  (`tweak.py`) and the systems are resimulated, producing a LaTeX
  report.  Purpose: visualise what each roulette amplitude encodes
  (image morphology terms).  Not superseded; potentially useful as
  a notebook for the wiki.

+ **TeX/** and **TeX/SIE/** — symbolic generation of the roulette
  amplitude tables, revamped (December 2026) to work with the
  current `CosmoSim.Roulettes` module (the v3.0-era
  `CosmoSimPy/amplitudes.py`, `sieamplitudes.py`, and `sieorig.py`
  live on there).  `TeX/` builds the SIS tables `sis$(N)`
  (`python -m CosmoSim.Roulettes --lens SIS`) and `chris$(N)`
  (`python -m CosmoSim.Roulettes.sie --lens SIS`);
  `TeX/SIE/` builds the SIE tables `chris$(N)`
  (`python -m CosmoSim.Roulettes.sie --lens SIE`) and `bd$(N)`
  (`python -m CosmoSim.Roulettes.fastsie`, the 2026 pipeline filling
  the `sieorig.py` slot; requires scipy).  Each is produced as a
  sorted `.txt` file — the format read by the `Amplitudes` class —
  and as a `.pdf` table for the papers, at order `N` (default 3 as
  in the legacy test; `make N=8` to override).  The generators
  derive the same coefficients through independent code paths, so
  agreement between the tables is a cross-check of the symbolic
  machinery.

+ `sie.csv`, `sis.csv` — datasets used by the now-removed **SIE/**
  and **SIS/** tests:
  Sérsic sources lensed by SIE (various axis ratios and
  orientations) and SIS, respectively.  Both are now fully
  represented in `Validation/roulette-vs-raytrace/`: the SIE grid
  was carried over as the `sie*`/`sies*`/`sis*` families, and the
  SIS grid was added in December 2026 as the `sisg*` family (the
  28 rows collapse to 11 unique systems under a SIS lens, which
  ignores `ellipseratio` and `orientation`; the 11th — the legacy
  `sis07`, a source exactly at the lens centre — is excluded
  because it lenses to an Einstein ring, for which the
  convergence-ring criterion is undefined).
