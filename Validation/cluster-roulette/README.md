# Cluster superposition, Roulette mode

## Purpose

A one-member cluster with the member at the origin must be
mathematically identical to the corresponding plain lens:

    ψ_cluster(θ) = ψ_member(θ − 0) = ψ_lens(θ).

The test simulates the same systems (`reference.csv`, plain lenses)
and as single-member clusters (`singleton.csv`, member at the
origin) in **Roulette** mode and fails if any pixel differs at
all — the exact-identity criterion of `bin/pixeldiff.py`
(MAXDIFF 0, MAXFRAC 0).  (Until December 2026 the bound was
compare.py's relnorm ≤ 0.001, which tolerates a small cluster of
wrong pixels; pixel identity is what the test means and what it
now enforces.)

This also validates that `ClusterLens::calculateAlphaBeta()`
evaluates member amplitudes consistently with the member potential:
the shift is zero here, so this exercises the bookkeeping rather
than the shift itself.  The Raytrace counterpart,
`../cluster-raytrace/`, checks the potential identity without the
amplitude bookkeeping.  Shifted cluster members are covered by
`RegressionTest/cluster-roulette`.

## Dataset and provenance

`reference.csv` and `singleton.csv` list the same two systems (a
SIS and an SIE lens) in the two parameterisations.  Modernised from
`LegacyTest/Cluster` (v3.0 era), which ran both modes in one
script.

## Usage

`./test.sh` from this directory, or
`sh Validation/cluster-roulette/test.sh` from the repository root.
The commands being compared are stated in `validation.conf`; the
simulation, comparison, montage, and reporting skeleton is provided
by the shared driver `bin/validation.sh`.  The final report is also
written to `test.log`; for each image a montage
(actual | plain lens / singleton cluster | diff) is written to
`montage/` (requires ImageMagick; skipped with a message if it is
not installed).
