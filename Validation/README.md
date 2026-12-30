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
program, `bin/maskedcompare.py`.  (An unmasked relative criterion,
`E ≤ max(2T, floor)` by `bin/boundcompare.py`, existed until
December 2026; it was retired when no test used it any more, and
is preserved in the git history.)

The tests that compare two sets of images made with two different
CosmoSim commands - a baseline and a test - share the driver
`bin/validation.sh`: each such test's `test.sh` is a thin wrapper,
and the commands being compared are stated in a brief local config
file, `validation.conf`, in the test directory (see
`sampled-vs-raytrace/` and `sampled-vs-roulette/` for examples).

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

The production setting of the Roulette model (nterms 8) is no
longer validated against exact raytracing by a standalone test:
`roulette-vs-raytrace/` was removed in December 2026, as its
reference leg (the nterms-15 series) had been impossible since
the fastsie regeneration capped the SIE amplitudes at order 10.
The nearest check is `roulettes-10/`, whose reference error T is
the production truncation's (nterms 8) own error against exact
raytracing; the masked exploratory comparison of several
truncations, without a verdict, is `Test/roulette-vs-raytrace/`.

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
  available truncation's (nterms 10) own error — **fails** on 23
  of 82 (16 of the redesigned `sies*` Einstein-cross systems plus
  the same `sie14`, `sie21`–`sie24`, `sis01`, `sisg01`; E/2T up
  to 1.95), a genuine convergence finding at a coarse truncation,
  and not in the CI matrix while it fails;
  `roulettes-10` bounds E(10) by max(T, 0.025) with T the
  production truncation's (nterms 8) own error — finer must be no
  worse — and **passes on all 82** (recorded run December 2026,
  after the `sies*` redesign):  nterms 10 beats nterms 8 on 78
  systems, is marginally and floor-bound worse on three
  (`sis-e03`, `sis-e04`, `sis-s04`), and the tightest margin is
  `sie04` (E = 2.37e-1 vs bound 2.39e-1).  It is in the CI
  matrix.  The
  SIE amplitudes define orders up to 10 only (fastsie
  regeneration, December 2026), so no finer reference exists.
  The recorded tables (E, T, bound, radial profile) in each test's
  `test.log` are the deliverable.  The masked exploratory
  comparison of several truncations, without a verdict, is
  `Test/roulette-vs-raytrace/`.

### The sampled lens potential

+ `sampled-bounds/` — the bounds check of the `SampledLens`
  evaluation methods: every accessor raises (`IndexError` in
  Python) for a position outside the sampled map, with the
  boundary exact — the extent itself is the last valid pixel
  (the one-pixel margin of `psiSampleExtent()` accounts for the
  rounding), half a pixel beyond it raises — and the in-map reads
  unchanged: the potential bit-identical to the analytic one at
  the integer pixel positions (the historic `at(Point)` rounding,
  cf. issue #262) and every accessor piecewise constant per
  pixel.  **passes** (issue #304).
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
  **passes** — max relnorm 3.07e-3 (`sies16s` second at 3.0e-3,
  `sis-t15` third at 2.9e-3; bound 4e-3) on all 82 systems.
  Created December 2026 with the
  relative criterion E ≤ max(2T, 0.025) against an exact-raytracing
  reference (superseded the same month by this fixed-tolerance
  form, preserved in the git history); the `sies*` systems had to be
  brought in line first by the apparent-position guard in
  `SampledLens::getXi()` (see that test's README).  The guard keeps
  failing for the roulette tests — as it must, since the series
  cannot be anchored on the singularity — while `RaytraceModel`
  tolerates the undefined apparent position (issue #261): the
  raytraced image does not depend on the reference point, so
  `RaytraceModel::updateApparentAbs()` falls back to ν = η with a
  warning and the simulation proceeds.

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

### Critical curves

The det A machinery and the critical-curve extraction are checked
against closed forms and independent references — these are pure
API checks (no images are simulated), so they run the check script
directly rather than through the image-comparison driver.

+ `criticalxi/` — det A against finite differences of the
  deflection for every lens model, and the pointwise critical
  radius (closed forms and the generic bisection, including the
  sampled lens computing the root from its own maps within the
  sampling step) against independent references, plus the
  `RuntimeError` semantics for rays without a crossing.
  **passes** (13 checks; issue #233, sampled half: #168).
+ `criticalcurves/` — the complete curves as polygons: SIE (incl.
  orientation), the Einstein circles, disjoint cluster curves on
  det A = 0, the refinement at coarse drawing defaults, the sampled
  cut-out cases and the refinement of a curve across the dead band
  between cut-out and refinement guard (issue #302), and
  pixel-level drawing checks.  **passes**
  (issues #167, #223; the critical half of #168).
+ `caustics/` — the generic caustics: the closed-form SIE caustic,
  the degenerate point caustics of SIS and the point mass, the
  cluster caustics verified vertex by vertex against the
  lens-equation image of the critical curves, the sampled lens
  computing caustics from its own maps, the `RuntimeError` error
  path, and pixel-level drawing checks.  **passes** (issues #166,
  #225, #223; the caustic half of #168).

### Sampled vs. analytic curves

The sampled lens runs the whole curve machinery on its own
tabulated maps.  The det A field is piecewise constant per pixel,
so the sampled curve deviates from the analytic one by about one
sampling step — O(h), coarser than the O(h²) image errors of
`sampled-vs-raytrace/`, because locating the zero of a
piecewise-constant field is pixel-limited.  These are pure API
checks like the ones above (no images are simulated).

+ `criticalcurves-sampling/` — the pointwise `criticalXi()` over
  a full turn of rays (bound two sampling steps; observed 0.70)
  and the complete curves as point sets, nearest-point distance in
  both directions (bound three steps, covering the two-step
  deviation plus the polygon discretisation floor; observed 0.83),
  for SIS and the point mass (the Einstein circle) and SIE (the
  tilted ellipse, exercising the natural-storage co-ordinate
  conventions).  **passes**.
+ `caustics-sampling/` — the same comparison for the caustics.
  The caustic point inherits the sampled radius error amplified by
  the local sensitivity |dη/dξ| (2 for the point mass, 1 for SIS
  at their critical radii — observed 1.54, bound 2.5 steps); the
  curve comparison adds the discretisation floor as above
  (observed 1.50, bound 3).  The degenerate point caustics of the
  axisymmetric lenses bound how far the sampled machinery scatters
  a curve that collapses to a single point.  **passes**.
+ `criticalcurves-cutout/` — the fidelity of the sampled det A
  near the centre that justifies the five-step cut-out: for a
  battery of models, orientations, and Einstein radii, the
  spurious sign changes of the sampled det A stay within
  3 map units of the centre (observed 2.75) - comfortably inside
  the cut-out - and the true crossings are displaced by at most
  2.5 map units (observed 2.0).  Magnitude errors with the
  correct sign are harmless and not checked; the point-mass rows
  show how large they can be without one spurious crossing.
  **passes** (issue #303).

### Source-image annotation

The caustics live in the source plane, so the natural annotation
of the source image is the caustic curves — the twin of the
critical-curve overlay that `getAnnotated()` draws on the
distorted image.  `getActualImage(caustics=colour)` draws them
through the generic `causticCurves()` machinery; this suite pins
the notebook-API plumbing (the drawing machinery itself is gated
by `caustics/`).

+ `source-annotation/` — the plumbing contract through `SimImage`:
  without a colour the output is byte-identical to the plain call;
  the SIE astroid is drawn in the requested colour with every
  changed pixel on the analytic caustic (no spurious marks); the
  degenerate SIS point caustic is marked as exactly one pixel at
  the origin.  **passes** (issue #227).

### Thread invariance

The OpenMP-parallelised outputs are designed to be bit-identical
at every thread count: disjoint slot writes, order-preserving
assemblies, const-pure evaluation.  This suite makes the contract
a standing gate — a future reduction, reordered assembly, or
accidental shared write fails loudly here instead of passing
silently through the tolerance-based suites.

+ `thread-invariance/` — a sha256 over the parallelised outputs
  (the curve polygons of five lens models at two resolutions, the
  drawn overlays, the sampled maps read back through the public
  surface), computed in a separate process per `OMP_NUM_THREADS`
  setting — 1, 4 (the CI runner's vCPU count), and 25 (deliberate
  oversubscription) — and compared for identity.  A mismatch is a
  race or an order dependence in a parallel region, not a
  tolerance question.  **passes** (issue #308).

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

The 82-system dataset lives in this directory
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
  centre).  The system remains under test in the regression suite:
  `sampled-raytrace` (and the `new-*` tests) run on
  `RegressionTest/dataset.csv`, and `RaytraceModel` draws the
  Einstein ring — the raytraced image does not depend on the
  apparent position (issue #261).  The roulette tests do not run
  it: the series cannot be anchored for this system, so
  `sampled-roulette` keeps the `sis07`-free `sampled.csv` rather
  than failing deterministically.

The `sies*` family (28 rows: the SIE lens rotated in 10° steps
with one common source) is an **Einstein cross** family,
redesigned as such in December 2026.  The original design — a
`SersicSphere` at (0.1, 0), essentially at the lens centre — drew
near-invisible specks: with the code defaults (Sérsic index 4,
luminosity 10) the profile is only about one grey level bright at
the half-light radius, and the dataset schema had no columns to
tune it.  The redesign adds the `n_sersic` and `luminosity` columns
to the schema (inert for the Gaussian sources of every other row)
and places a Sérsic source (index 4, luminosity 500, σ 14) at
(8, 4) — inside the astroid caustic of an ER-90 lens, off both
symmetry axes — so each system lenses to four large, distinct
images (about 5.2k bright pixels in total) instead of a ring.
The off-axis position keeps the `getXi` iteration away from the
symmetry-axis trap of [issue #251](https://github.com/CosmoAI-AES/CosmoSim/issues/251):
the apparent position tracks one image continuously around the
whole orientation sweep (|ν| = 99–106).  (Like every elliptical
lens, the SIE is invariant under a 180° rotation, so the 28-row
sweep contains each configuration twice — o ≡ o+180.)

```{admonition} AI caveat
:class: warning
This test suite and the accompanying documentation were drafted by an
AI assistant (OpenCode/GLM) in December 2026, based on the existing
test scripts, the cosmowiki documentation, and the cosmosim2026 paper.
The tests have been run and their outcomes verified as stated above,
but the purposes and root-cause analyses reflect the AI's reading of
the code and history, and should be reviewed by the maintainers.
```
