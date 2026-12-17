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

The v3.0-era test scripts that were superseded by the modernised
validation and regression tests have been removed together with
their bullet points below; see the git history and
`Validation/README.md` for the superseding tests:  `roulette` and
`roulette-xiref` (by `Validation/roulette-vs-raytrace/`),
`roulettegen` (by `Validation/resim/` and
`Validation/resim-no-xireference/`), `SIS` and `SIE` (by
`Validation/sampled-vs-raytrace/`, `Validation/sampled-vs-roulette/`,
and `Validation/roulette-vs-raytrace/`), `Cluster` (by
`Validation/cluster-vs-singleton/` and `RegressionTest/cluster-*`),
and `constellation` (by
`RegressionTest/constellation`), as well as the datasets `sis.csv`
and `sie.csv` (represented in `Validation/roulette-vs-raytrace/`;
the legacy offset-Sérsic `sies*` sweep was not preserved) and
`spheres.csv` (unused).

## Remaining contents

+ **tweak2/** — not a validation: individual exported amplitudes
  (e.g. `alpha[5][2]`, `beta[5][2]`) are scaled up or zeroed and the
  systems are resimulated, visualising what each roulette amplitude
  encodes (image morphology terms).  Revamped (December 2026) as a
  paired Jupyter notebook: `tweak2.md` (jupytext/MyST, the source
  kept in git) and the executed `tweak2.ipynb`, regenerating the
  whole flow with the current simulator on the modernised
  `dataset.csv`; regenerate with
  `jupytext --to ipynb --execute tweak2.md`.  The shell pipeline of
  the v3.0 era (`tweak.sh`, `tweak.py`, the `tweak.tex` report) is
  replaced by the notebook, and the LaTeX montage by inline figures.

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
