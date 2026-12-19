# Validation tests

This directory collects tests that **validate the simulator against
mathematical invariants** — properties that must hold for the code to
be correct, independent of any particular baseline.

This is distinct from `RegressionTest/`, which compares against stored
baseline images to detect *changes* over time.  Several of the tests
below overlap with regression tests; they are kept here because they
state an explicit mathematical property and can be run on their own,
e.g. after refactoring, without relying on stored baselines.

The v3.0-era scripts that were used the same way were modernised and
moved here (see each test's header for its provenance); the
`LegacyTest/` directory that briefly held the unported remains was
removed in December 2026, once everything worth keeping had been
ported — its README, the record of what was removed and where each
test was superseded, is preserved in the git history.

Run each test with `sh <testdir>/test.sh` from this directory (the
scripts locate the repository root themselves).

Each test writes its final report — the comparison statistics and the
pass/fail verdict — to `test.log` in the test directory, in addition
to printing it on stdout.  Each test also writes montage images
(reference | difference | test images side by side) to `montage*/`
in the same way as `resim/` and as the regression tests; this requires
ImageMagick, and the montage step is skipped with a message if it is
not installed.

The Python environment is set up by `bin/env.sh`,
sourced by all the test scripts: it locates the repository root,
sets `PYTHONPATH`, and selects the testing environment interpreter
(`.venv/test/bin/python3`, created by `Setup/testvenv.sh`) if
present, falling back to `python3` with a warning if it is not
(the CI workflows rely on this fallback).
The masked (convergence-ring) comparisons likewise share one
program, `bin/maskedcompare.py`, and the relative unmasked
criterion (E ≤ max(2T, floor)) shares `bin/boundcompare.py`.

The tests that compare two sets of images made with two different
CosmoSim commands - a baseline and a test - share the driver
`bin/validation.sh`: each such test's `test.sh` is a thin wrapper,
and the commands being compared are stated in a brief local config
file, `validation.conf`, in the test directory (see
`sampled-vs-raytrace/` and `sampled-vs-roulette/` for examples).
The driver also supports a relative criterion (`CRITERION=max2t`
with a reference simulation, verdict by `bin/boundcompare.py`),
currently unused since `sampled-vs-roulette/` adopted its
fixed-tolerance criterion in December 2026.

## The tests

The tests are grouped by what they validate.  Each entry states the
purpose and the recorded status; see each test's README for the
full rationale.

### Resimulation tests — the amplitude export/import round trip

+ `resim/` — Roulette amplitudes exported to CSV and reloaded must
  reproduce the original one-step image (`RouletteRegenerator` vs
  `--model Roulette`), under the pixel criterion of
  `bin/pixeldiff.py` (max grey-level difference 16 on at most
  0.01% of the pixels — the CSV round-trip may flip a borderline
  pixel).  **passes** — pixel-identical on all 12 systems (moved
  onto the shared driver December 2026, when the cluster systems
  of the former second dataset were dropped; no resim test now
  covers cluster lenses — cluster superposition without
  resimulation remains covered by `cluster-raytrace/` and
  `cluster-roulette/`).
+ `resim-centred/` — The default (`--xireference`) pipeline with
  images centred on the centre of light (`--centred`), validated
  against exact raytracing, masked within the convergence ring;
  the error must not exceed twice the series' own truncation error.
  **passes** — E ≤ max(2T, 0.025) on all 12 systems (moved onto the
  shared driver December 2026, when the cluster systems were
  dropped; E spans 5.0e-3 to 2.1e-1, tightest margin `pm03` at
  0.91 of the bound, five systems floor-bound).
+ `resim-no-xireference/` — The ML data path (`--no-xireference`)
  the same way: amplitudes anchored at the centre of light (off the
  lens singularity), resimulated, and compared to exact raytracing
  within the convergence ring.  **passes** — E ≤ max(2T, 0.025) on
  all 12 systems (moved onto the shared driver December 2026, when
  the cluster systems were dropped; E spans 6.3e-3 to 2.5e-1,
  tightest margin `sis01` at 0.88 of the bound, four systems
  floor-bound).

### The roulette series against exact raytracing

+ `roulette-vs-raytrace/` — The production setting of the Roulette
  model (nterms 8) must match exact raytracing inside the
  convergence ring under the same bound as the centred tests:
  E ≤ max(2·T, 0.025), where T is the error of the finest
  truncation (nterms 15) against the same raytraced baseline.
  **passes** (criterion adopted December 2026) — E(8) ≤ max(2T,
  0.025) on all 82 systems (72 original plus the 10 `sisg*` systems
  added from the legacy `Test/sis.csv` grid in December 2026; the 10
  have been verified on their own); tightest margin `sis-e15`
  (E = 1.4e-1 vs bound 1.5e-1).
+ `roulettes-5/` and `roulettes-10/` — Convergence probes of the
  series at nterms 5 and 10 against exact raytracing, **masked to
  the convergence ring** (`bin/maskedcompare.py`, the ring drawn on
  the difference images).  Created December 2026 as unmasked
  whole-raster probes with a fixed tolerance (0.004); the recorded
  norms (77/82 images above the bound at nterms 5, 70/82 at
  nterms 10, maxima 4.8e-2 throughout) demonstrated that the
  unmasked norm is dominated by the built-in outside-ring
  divergence regardless of the truncation, which motivated the
  conversion to the masked criterion the same month.
  `roulettes-5` bounds E(5) by max(2·T, 0.025) with T the finest
  available truncation's (nterms 10) own error — **fails** on 12
  of 82 (five `sie*`, five near-centred `sies*`, `sis01`,
  `sisg01`), a genuine convergence finding at a coarse truncation;
  `roulettes-10` bounds E(10) by max(T, 0.025) with T the
  production truncation's (nterms 8) own error — finer must be no
  worse — and **fails on 2** (`sies10s`/`sies28s`, E = 1.24 vs
  T = 1.16), where the convergence is not monotone on near-centred
  sources; nterms 10 beats nterms 8 on 76 of the 82 systems.  The
  SIE amplitudes define orders up to 10 only (fastsie
  regeneration, December 2026), so no finer reference exists.
  The recorded tables (E, T, bound, radial profile) in each test's
  `test.log` are the deliverable; the probes are not in the CI
  matrix while they fail.  The masked production validation is
  `roulette-vs-raytrace/` above, and the masked exploratory
  comparison of several truncations is `Test/roulette-vs-raytrace/`.

### The sampled lens potential

+ `sampled-vs-raytrace/` — The `--sampled` option replaces the
  analytic ψ by a sampling on the raster with discrete (Sobel)
  gradients; in Raytrace mode the sampled images must agree with
  the analytic ones over the whole raster (no mask needed):
  relnorm ≤ 0.001.  **passes** (created December 2026, bound
  tightened from 0.0025 to 0.001 the same month) — max relnorm
  5.8e-4 (`sis-t15`, bound 1e-3) on all 82 systems.
+ `sampled-vs-roulette/` — In Roulette mode `--sampled` computes
  the amplitudes from the sampled ψ grid by repeated gradients; the
  sampled images must agree with the plain nterms-8 images over the
  whole raster (no mask needed, as the same series terms dominate
  inside and outside the convergence ring): relnorm ≤ 0.004.
  **passes** — max relnorm 3.07e-3 (`sis-t15` is second at 2.9e-3;
  bound 4e-3) on all 82 systems.  Created December 2026 with the
  relative criterion E ≤ max(2T, 0.025) against an exact-raytracing
  reference (superseded the same month by this fixed-tolerance
  form, preserved in the git history); the `sies*` systems had to be
  brought in line first by the apparent-position guard in
  `SampledLens::getXi()` (see that test's README).

### Cluster superposition

A one-member cluster with the member at the origin must be
pixel-identical to the plain lens (`ψ_cluster = ψ_lens`), in both
parameterisations.  Split from the former single
`cluster-vs-singleton/` test (modernised from `LegacyTest/Cluster`,
v3.0 era) when it moved onto the shared driver.

+ `cluster-raytrace/` — the potential identity in **Raytrace**
  mode, enforced pixel-for-pixel (the `pixeldiff` criterion with
  zero tolerance: any differing pixel fails).  **passes** —
  pixel-identical.
+ `cluster-roulette/` — the same in **Roulette** mode, additionally
  exercising the `ClusterLens` amplitude bookkeeping, likewise
  enforced pixel-for-pixel.  **passes** — pixel-identical.

## The shared resim dataset

All three resimulation tests (`resim/`, `resim-centred/`, and
`resim-no-xireference/`) use the same systems: `resim/dataset.csv`
— 12 systems with arbitrary source positions, covering SIS, Point
Mass, and SIE lenses (several axis ratios and orientations) and
Gaussian, Sérsic, and triangle sources.  The plain lenses sit at
the origin (the CLI cannot offset a plain lens; the source position
varies).  Until December 2026 the tests also ran on a second CSV
of five cluster systems (two two-member clusters and three
single-member clusters); the clusters were dropped as the tests
moved onto the shared driver, and no resim test now covers cluster
lenses — cluster superposition without resimulation is validated
by `cluster-raytrace/` and `cluster-roulette/` (which also
establish that one-member clusters are pixel-identical to plain
lenses).

The two centred tests centre the images **after simulation** with
`--centred`, which shifts the raster so that the centre of light
sits at the image centre.  The exported CSV records the centre of
light (`centreX`/`centreY`, absolute planar coordinates) and the
apparent position relative to it (`xiX`/`xiY`), from which the
resimulator and the test reconstruct the centred frame; the raytrace
baseline is shifted onto the same frame in the comparison step.  The
centre of light generally differs from the apparent position ν, so
the convergence ring is in general *not* centred in the frame.

## Notes on individual tests

+ `resim/` validates the export/import round trip on a wide sample
  of systems (plain lenses, all source models), without reference
  to exact physics.  The amplitudes are
  written by `pandas` with finite precision, so a round trip is not
  bit-exact; tiny differences (up to 16 grey levels on 0.01% of the
  pixels) are tolerated.

+ `resim-centred/` and `resim-no-xireference/` validate the two
  amplitude-export modes against **exact raytracing** (not against
  the one-step drawn image, because the backend always draws with the
  apparent position as reference — an architectural gap for
  uncentred systems; see the README of `resim-no-xireference/`).
  The roulette series converges within the convergence ring around
  the reference point (radius R = |lens − ν| in xireference mode,
  R = |lens − c1| in no-xireference mode); the comparison is masked
  to the interior of this ring, and the ring is marked on the
  difference images in the montage.  The masked comparison is
  implemented by `bin/maskedcompare.py`, shared by
  all tests using this criterion.  Inside the ring the residual is
  the n=8 truncation error of the series, which varies by orders of
  magnitude across the dataset (from below 1e-3 for weakly lensed
  systems to above 2e-1 for strongly lensed ones).  The tests therefore bound each system's
  resim-vs-raytrace error by twice the same system's one-step
  truncation error plus a floor (`E ≤ max(2T, 0.025)`, norm over
  pixel count); the floor catches gross misplacement on weakly
  lensed systems.  In no-xireference mode this also verifies that
  anchoring the series at the centre of light (the ML convention)
  degrades the representation by at most a modest factor — the
  property that makes the ML mode viable.

+ `roulette-vs-raytrace/` (criterion adopted December 2026) uses the
  same masked criterion to validate the **production setting** of
  the Roulette model: the nterms-8 image must satisfy
  `E ≤ max(2T, 0.025)` inside the convergence ring, where T is the
  error of the finest truncation, nterms 15, against the same
  raytraced baseline — n=8 must not leave more than a factor two on
  the table relative to the best the series can do inside the ring.
  nterms 15 has no finer reference and contributes only its
  ring-marked difference image to the montage; the mean unmasked
  relative norms per nterms are reported as information.  The
  coarser truncations (nterms 3 and 5) are explored without a
  verdict by `Test/roulette-vs-raytrace/` (created December 2026):
  a coarse series legitimately exceeds the bound on many systems,
  which is what convergence means, so a verdict would be
  meaningless there.  The 82-system dataset lives in this directory
  as `dataset.csv`, shared with the sampled and convergence-probe
  tests (it moved out of `roulette-vs-raytrace/` in December 2026,
  when four tests came to depend on it); it comprises the SIE grid
  (`sie*`, `sis*`, `sies*`), the SIS point-source family
  (`sis-e/s/t*`, indices `se*`/`ss*`), and the `sisg*` family added
  in December 2026 from the legacy `Test/sis.csv` grid: the 10
  unique SIS-lensed systems (the `ellipseratio`/`orientation`
  sweeps are no-ops for a SIS lens, so the 28 legacy rows collapse
  to 11).  The 11th, the legacy `sis07` (source exactly at the
  lens centre), is excluded: it lenses to an Einstein ring, for
  which the apparent position — and hence the convergence-ring
  criterion — is undefined (`maskedcompare` fails with a NaN ring
  centre).

+ `sampled-vs-raytrace/` and `sampled-vs-roulette/` (created December
  2026) validate the `--sampled` backends — the lens potential
  sampled on the raster with discrete Sobel gradients — against the
  analytic model, superseding the cross-backend consistency checks
  of `LegacyTest/SIS` and `LegacyTest/SIE` (the `ss`/`pss`/`fs`/`rs`
  configurations of the v3.0 era).  Both tests run on the same
  82-system dataset (`dataset.csv` in this directory) and compare whole
  rasters without a mask: the sampled lens is defined everywhere, and
  in Roulette mode the same series terms dominate the sampled and
  the plain images inside and outside the convergence ring alike.
  The raytrace test needs only an absolute tolerance, since
  Raytrace is exact up to the O(h²) discretisation error of the
  sampling grid (observed maximum 5.8e-4 at `-Z 600`, bound 2.5e-3).
  The roulette test needs the relative criterion
  `E ≤ max(2T, 0.025)` with T measured against exact raytracing,
  because the discretisation of the amplitudes perturbs the
  highest-order series terms — the same terms that make the series'
  own truncation error, which varies by two orders of magnitude
  across the dataset.

```{admonition} AI caveat
:class: warning
This test suite and the accompanying documentation were drafted by an
AI assistant (OpenCode/GLM) in December 2026, based on the existing
test scripts, the cosmowiki documentation, and the cosmosim2026 paper.
The tests have been run and their outcomes verified as stated above,
but the purposes and root-cause analyses reflect the AI's reading of
the code and history, and should be reviewed by the maintainers.
```
