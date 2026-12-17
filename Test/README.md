# Tests

This directory contains tests that do not fit the Validation or
RegressionTest pattern: exploratory tests with no pass/fail verdict,
kept for human inspection.

The old v3.0-era tests that used to live here have been moved to the
LegacyTest directory (December 2026); see LegacyTest/README.md.  For
up to date tests, see the RegressionTest directory, the Validation
directory (see Validation/README.md), and the web page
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
