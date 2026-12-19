# Sampled vs. non-sampled roulette, fixed tolerance (minimal variant)

## Purpose

This is the same comparison as `../sampled-vs-roulette` — the
**Roulette** images made from amplitudes calculated from the sampled
ψ grid (`SampledLens::calculateAlphaBeta`) against the plain nterms-8
images — but written with the **minimal pattern** of
`../sampled-vs-raytrace`: two simulations only (baseline and test; no
exact-raytracing reference) and a single fixed tolerance
(`relnorm ≤ 0.0025`, the bound `sampled-vs-raytrace` used when this
variant was created) instead of the relative criterion.

## Expected failure

Unlike the raytrace comparison, this one **is expected to exceed the
tolerance**.  The amplitude discretisation perturbs the same
(highest-order) series terms that make the series' own truncation
error, which varies by two orders of magnitude across the dataset —
that is why `../sampled-vs-roulette` uses the relative criterion
`E ≤ max(2·T, 0.025)`.  After the apparent-position guard in
`SampledLens::getXi()` (December 2026; see the note in
`../sampled-vs-roulette/README.md`), **2 of the 82 images** exceed
the tolerance on the recorded run:

+ `sis-t13` (E = 3.1e-3) and `sis-t15` (E = 2.9e-3) — point-source
  triangle systems where the perturbation is of the order of the
  series' own (small) truncation error, just above the bound.

The remaining 80 images lie between 3.5e-4 and 2.4e-3 and pass.
Before the guard, 30 of the 82 images failed: the 28 `sies*`
systems (sources within one ψ-grid pixel of the lens) collapsed
their apparent position onto the sampled singularity, and their
sampled images deviated by E = 0.021–0.035; the guard reduced those
to E = 6.5e-4–2.0e-3 (E/T ≈ 0.02–0.04).  The test is kept, failing,
for review of the minimal pattern and of what the fixed tolerance
does and does not catch here; it is **not in the CI matrix** while
it fails.  The passing validation of this comparison remains
`../sampled-vs-roulette/`.

## Dataset

The 82-system dataset of `../roulette-vs-raytrace/` (see the README
of that test).

## Usage

`./test.sh` from this directory, or
`sh Validation/sampled-vs-roulette-tolerance/test.sh` from the
repository root.  By default all 82 systems are simulated; set
`MAXCOUNT=N` to limit the run to the first N systems.  The commands
being compared are stated in `validation.conf`; the report goes to
`test.log`, and montages (actual | roulette / sampled | diff) to
`montage/`.
