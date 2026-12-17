This directory held the v3.0-era tests, split off from `Test/` in
December 2026.  Nothing runnable remains here; the fate of each
legacy test is recorded below.  See the git history for the removal
commits and the details of what each test did.

+ The tests that were still viable as validations were modernised
  and moved to the Validation directory (see
  `Validation/README.md`).  The `resim` test, which was briefly
  hosted in `Test/` as `Test/resim/`, likewise moved to
  `Validation/resim/`.

+ The two legacy items worth keeping were revamped and moved to the
  Test directory (see `Test/README.md`):  **TeX/** — symbolic
  generation of the roulette amplitude tables, now using the
  current `CosmoSim.Roulettes` module; and **tweak2/** —
  visualising what each roulette amplitude encodes, now a paired
  Jupyter notebook (`tweak2.md` + `tweak2.ipynb`).

+ Everything else has been removed as superseded:  `roulette` and
  `roulette-xiref` (by `Validation/roulette-vs-raytrace/`),
  `roulettegen` (by `Validation/resim/` and
  `Validation/resim-no-xireference/`), `SIS` and `SIE` (by
  `Validation/sampled-vs-raytrace/`,
  `Validation/sampled-vs-roulette/`, and
  `Validation/roulette-vs-raytrace/`), `Cluster` (by
  `Validation/cluster-vs-singleton/` and
  `RegressionTest/cluster-*`), and `constellation` (by
  `RegressionTest/constellation`), as well as the datasets
  `sis.csv` and `sie.csv` (represented in
  `Validation/roulette-vs-raytrace/`; the legacy offset-Sérsic
  `sies*` sweep was not preserved) and `spheres.csv` (unused).

For up to date tests, see the RegressionTest directory, the
Validation directory (see `Validation/README.md`), and the web page
https://cosmoai-aes.github.io/.
