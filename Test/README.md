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

+ `criticalxi.py` - AI generated - created for the ongoing work
  implementing critical curves, and not yet reviewed by human
  developers.

+ `termtables` validate the new tables format from CosmoSim.Roulettes.sietable
  against the old formula format from CosmoSim.Roulettes.fastsie.

+ **roulette-vs-raytrace/** — created December 2026: exploratory
  convergence test for human inspection, run with the current
  simulator on the shared `Validation/dataset.csv` dataset.  The
  same systems are raytraced and simulated with the Roulette model at
  nterms 3, 5, and 15; per-image statistics, masked
  (convergence-ring) error tables, ring-marked difference images,
  and montages are produced.  There is no pass/fail verdict: the
  coarse truncations are expected to exceed the validation bound on
  many systems, which is what convergence means.  It was created
  alongside the (since removed) `Validation/roulette-vs-raytrace/`,
  which validated the production setting (nterms 8) under the
  masked criterion; see Validation/README.md.

+ **amplitudes/** — created December 2026 for issue #258: slow and
  careful comparison of the two calculations of the SIE roulette
  amplitudes — the symbolic differentiator
  (`CosmoSim.Roulettes.sie`) and the fast generator
  (`CosmoSim.Roulettes.fastsie`) — at the highest orders, where
  the slow generator runs for hours.  The tables are generated
  externally under `src/CosmoSim/` and compared algebraically
  (`ampcompare`); the test is run ad hoc whenever amplitude
  generation changes, unlike the fast amplitudes regression test
  (`RegressionTest/amplitudes/`, driven by its `runtest.sh`).

+ **tweak2/** — revamped (December 2026) to work with v3.5.
  The goal is to visualise the effect of modifying selected roulette
  amplitudes.  It is presented as a jupyter notebook, but
  it runs the CLI interface and does not really take advantage
  of the interactivity that jupyter could have provided.

+ **TeX/** and **TeX/SIE/** — symbolic generation of the roulette
  amplitude tables, revamped (December 2026) to work with the
  current `CosmoSim.Roulettes` module (v3.5).  The formula are
  generally too long to be readable, but we include it FWIW.
