# PyAutoLens Integration: Feasibility Report

**Branch `research/312/pyautolens`** -- 30 December 2026 -- for review; related: #312

---

## 1. Summary

Integrating the roulette formalism with the PyAutoLens ecosystem is
**feasible** with a thin adapter layer and no changes to either
codebase's core paradigm.  The goal is not to replace the
global-profile paradigm, but to run **both paradigms behind one API**:

1. **Validation** -- benchmark CosmoSim lenses (deflections, Hessian,
   critical curves, amplitudes) against the more thoroughly validated
   PyAutoLens machinery.
2. **Realism** -- apply PyAutoLens PSF / background / noise models to
   CosmoSim simulations.

The roulette *image engine* itself should not be ported: PyAutoLens
ray-traces pixel by pixel, which is exact and is CosmoSim's own
ground-truth model (`RaytraceModel`).  The integration value is in
profile interop, cross-validation, and instrument realism.

## 2. What the research found

### 2.1 PyAutoLens extension points

* A custom lens is a subclass of
  `autogalaxy.profiles.mass.abstract.MassProfile` implementing
  `deflections_yx_2d_from(grid)`, `convergence_2d_from(grid)`,
  `potential_2d_from(grid)` -- or just the potential: the base class
  can differentiate it numerically (`deflections_2d_via_potential_2d_from`).
  Any such class plugs into `Galaxy` -> `Tracer` -> PyAutoFit model
  fitting (constructor arguments become free parameters).
* The input type is `Grid2DLike = Union[np.ndarray, Grid2D,
  Grid2DIrregular]` (`autoarray/type.py`): **point sets, not pixel
  lattices**.  Uniform *masked* grids, irregular point bags, and plain
  (N,2) arrays are all accepted; uniform rasters only enter at the
  dataset/deflection-map level.
* `SimulatorImaging` (`autolens/imaging/simulator.py`) has three
  entry points purpose-built for external engines:
  - `via_image_from(image)` -- PSF + sky + Poisson noise on a
    pre-rendered image array;
  - `via_deflections_and_galaxies_from(deflections, ...)` -- full
    pipeline from an input deflection-angle map (its docstring names
    "deflection angles from a cosmological simulation" as the use
    case); handles PSF edge effects via padded deflections;
  - `via_source_image_from(tracer, grid, source_image)` -- ray-trace
    an arbitrary source-plane image.
* There is an in-repo precedent for model exchange with other codes:
  `autolens/interop/coolest.py` (COOLEST templates shared with
  lenstronomy, herculens), with explicit parameter-convention
  conversions in `autogalaxy.interop.coolest`.  An adapter for
  CosmoSim needs the same kind of conventions module.

### 2.2 CosMoSim exposure

Everything needed is already callable from Python
(`CosmoSim.CosmoSimPy`): pointwise observables on any bound lens
(`psiValue`, `psiXvalue/psiYvalue`, `psiXX/psiXY/psiYYvalue`,
`detA`, `criticalCurves`, `causticCurves`, `getXi`), amplitude
machinery (`Amplitudes`, `calculateAlphaBeta`, `getAlphaXi/getBetaXi`,
`getAlphaPy/getBetaPy`), roulette image simulation (`RouletteModel`,
`RouletteRegenerator`), and sampled-lens derivation of amplitudes from
arbitrary tabulated potentials (`SampledPsiFunctionLens`).

### 2.3 `SampledLens` vs. the PyAutoLens grid (post-#315)

After the sub-pixel-addressing refactor (PR #315), the read policy is
**bilinear interpolation, edge-replicated, C0 across pixels**, with
bit-exact agreement with the historical pipeline at exact pixel
positions (#262) and an unchanged bounds contract (#304).  The
remaining differences are role, scale, and sampling density -- not
read semantics:

| | `SampledLens` (post-#315) | PyAutoLens `Grid2D` |
|---|---|---|
| Role | the raster **is** the lens model | evaluation domain for analytic profiles |
| Point evaluation | bilinear, edge-clamped | exact analytic at any point |
| Derivatives | Sobel 3x3 stencils, read bilinearly | analytic |
| Resolution | one psi sample per pixel, 1 unit/pixel | over-sampling (sub-points per pixel) |
| Domain | square raster; outside -> `out_of_range` | mask-defined; irregular sets allowed |
| Scale | hardcoded 1 lens-plane unit per pixel | arbitrary per-axis arcsec `pixel_scales` |

Because the read is now continuous, cross-engine comparisons at
arbitrary points are meaningful; what remains between engines is
genuine sampling error (raster density + Sobel stencil), which is
exactly what the validation harness should quantify.  The residual
limits of #302/#303 are *sampling density* issues, not read policy.

## 3. Proposed architecture

A small adapter package (e.g. `cosmosim-autolens`, outside both
cores) with three parts:

1. **`CosmoSimMassProfile(MassProfile)`** -- wraps any `CosmoSimPy`
   lens so it can sit inside a PyAutoLens `Galaxy`/`Tracer` next to
   ordinary autogalaxy profiles.  Both paradigms then share one API.
   Evaluate on grids, not per point (see caveats).
2. **Conventions module** -- the main intellectual work:
   * ellipticity: CosmoSim axis ratio `f` + orientation vs
     autogalaxy `ell_comps`;
   * Einstein-radius conventions (the psi_SIE `sqrt(f)/f'` factor vs
     autogalaxy's intermediate-axis definition -- the COOLEST module
     documents exactly this class of problem);
   * units: map units vs arcsec, and the `D_L/D_S` factors of the
     roulette convention;
   * orientation: cv::Mat `[r][c]` vs autoarray native arrays (row 0
     at top in both, but the sign/flip must be pinned by a unit test;
     the COOLEST exporter does explicit vertical flips);
   * masking: PyAutoLens masked/rectangular grids have no psi where
     masked; `SampledLens` requires a full square raster (pad/fill).
3. **Two harnesses/pipelines:**
   * `Validation/cosmosim-vs-pyautolens/` -- pointwise psi /
     deflections / Hessian / detA against `ag.mp` counterparts
     (SIS, SIE, PointMass, Cluster), critical curves, and the
     amplitudes vs. independent numerical derivatives of psi.
     `Validation/sampled-bounds` is a ready template; results also
     feed back into open issues #302/#303/#305.
   * Realism in `datagen`: two dataset modes --
     (a) *roulette image + noise*: `RouletteModel.getDistorted()`
     (numpy view) -> `via_image_from` -- keeps roulette truncation
     artifacts as a measured property of the data (the Step-C setup
     of the beyond-flexion paper);
     (b) *exact image + noise*: deflection grid -> `via_deflections
     _and_galaxies_from`, roulette enters only as amplitude metadata
     columns.

## 4. Caveats

* **Throughput**: PyAutoLens over-samples pixels, so evaluation
  counts are several times the pixel count; per-point pybind11 calls
  from Python loops are too slow.  Remedies: a batched binding
  (evaluate an (N,2) array in one C++ call) or tabulate + interpolate
  (precedent: several autogalaxy profiles numerically differentiate
  the potential on the grid).
* `getXi` takes a `Point` buffer -- needs a small shim or a
  `getXiPy` binding.
* C++-backed profiles stay outside autogalaxy's new JAX path (fine
  for PyAutoFit's gradient-free samplers).
* CosMoSim has no FITS/astropy support; numpy buffers bridge it.
* lenstronomy is an even cheaper second target (`TABULATED
  _DEFLECTIONS`, `custom_import`), if wanted.

## 5. Recommended roadmap

1. **Phase 1** -- adapter + conventions module; prototype
   `CosmoSimMassProfile`; deflection-grid export;
   `Validation/cosmosim-vs-pyautolens/`.  ~1-2 weeks; no core changes
   (worst case one batched binding in `bindings.cpp`).
2. **Phase 2** -- realism: wire `via_image_from` /
   `via_deflections_and_galaxies_from` into `datagen` behind a
   `--pyautolens` option; both dataset modes of section 3.
3. **Phase 3** -- research: amplitude-based likelihood in PyAutoFit
   (model parameters in PyAutoLens profile space, predicted amplitudes
   via `SampledPsiFunctionLens`), which is where "the best of both
   worlds" is scientifically realized -- PyAutoLens has nothing beyond
   flexion; CosmoSim provides the data product.

## 6. Sources

* PyAutoLens / PyAutoGalaxy / PyAutoArray source (PyAutoLabs GitHub),
  notably `autogalaxy/profiles/mass/abstract/abstract.py`,
  `autoarray/type.py`, `autolens/imaging/simulator.py`,
  `autolens/interop/coolest.py`.
* Schaathun, Normann, Austnes et al., "On the Simulation of
  Gravitational Lensing" (arXiv:2303.11824) -- the roulette formalism
  and the simulator design.
* Normann, Enoksen, Pinciroli Vago, Schaathun, "Weak lensing data
  beyond flexion" (arXiv:2611.21226) -- amplitudes as observables.
* CosMoSim source at `e82cdcf2` (post-#315 sub-pixel addressing).
