# Tests

This directory contains tests that do not fit the Validation or
RegressionTest pattern: exploratory tests and report generators with
no pass/fail verdict, kept for human inspection.

The old v3.0-era tests that used to live here were briefly split off
into a `LegacyTest/` directory (December 2026); the two worth keeping
have been revamped and moved back (see below), and the rest were
removed as superseded.  The `LegacyTest/` directory itself was removed
in December 2026, once everything had been ported; its README — the
record of what was removed and where each test was superseded — is
preserved in the git history.  For up to date tests, see the
RegressionTest directory, the Validation directory (see
Validation/README.md), and the web page
https://cosmoai-aes.github.io/.

## Exploratory tests

+ **roulette-vs-raytrace/** — created December 2026: exploratory
  convergence test for human inspection, run with the current
  simulator on the `Validation/roulette-vs-raytrace/` dataset.  The
  same systems are raytraced and simulated with the Roulette model at
  nterms 3, 5, and 15; per-image statistics, masked
  (convergence-ring) error tables, ring-marked difference images,
  and montages are produced.  There is no pass/fail verdict: the
  coarse truncations are expected to exceed the validation bound on
  many systems, which is what convergence means.  This takes over
  the nterms 3 and 5 runs from `Validation/roulette-vs-raytrace/`,
  which now validates the production setting (nterms 8) against the
  finest truncation (nterms 15) under the masked criterion; see
  Validation/README.md.

+ **tweak2/** — revamped (December 2026) from the v3.0-era
  `LegacyTest/tweak2` as a **paired Jupyter notebook**: `tweak2.md`
  (jupytext/MyST source, kept in git) and the executed
  `tweak2.ipynb`, regenerated with
  `jupytext --to ipynb --execute tweak2.md`.  Not a validation:
  individual exported roulette amplitudes (`alpha[5][2]`,
  `beta[5][2]`, the six m=5 harmonics) are scaled up, scaled down,
  or zeroed and the systems are resimulated, visualising what each
  amplitude encodes in terms of image morphology.  The notebook runs
  the whole flow on the current simulator (baseline Raytrace and
  one-step Roulette with amplitude export, resimulation with the
  `RouletteRegenerator`, a pixel-level round-trip sanity check, a
  quantitative perturbation table, and 3×3 montage panels per
  system); see the notebook itself for the details.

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
