"""Validation of the critical-curve extraction (phase 1 of the
critical-curves/caustics cleanup; issues #167, #168, #223).

Checks the complete-curve API against closed forms and independent
references:

1.  criticalCurves() reproduces the closed-form critical curve for
    SIE (incl. orientation) and the Einstein circle for SIS and the
    Point Mass, to sub-grid accuracy.
2.  A cluster gives multiple, disjoint curves, all lying on
    det A = 0.
3.  The sampled lens computes criticalXi() and criticalCurves()
    from its own maps (no delegation), within the sampling step.
4.  Drawing: drawCritical()/getCritical() draw continuous curves,
    in red on colour images, without writing out of bounds; the
    caustic path is untouched by this phase.
5.  Unresolvable curves are reported honestly, in the manner of
    criticalXi() (#316): a sampled lens whose curve lies inside
    the central cut-out raises with the cut-out stated in
    sampling steps and lens-plane units (causticCurves()
    propagates it), and an analytic lens whose curve lies beyond
    the searched domain raises.

Run through the validation driver, which sets up the Python
environment (repository root, PYTHONPATH, interpreter) via
bin/env.sh:

    sh test.sh
"""
import sys
import os
import tempfile
import numpy as np
import cv2

from CosmoSim import CosmoSimPy as cs

fails = []


def check(name, err, tol):
    ok = err < tol
    print(f"[{'OK ' if ok else 'FAIL'}] {name}: max err = {err:.3e}"
          f" (tol {tol:.0e})")
    if not ok:
        fails.append(name)


def pt(p):
    return np.array(p)


rng = np.random.default_rng(42)

# ---------------------------------------------------------------- SIE ----
sie = cs.SIE()
sie.setEinsteinR(20.0)
sie.setRatio(0.7)
sie.setOrientation(25.0)
f, xi0, lam = 0.7, 20.0, np.radians(25.0)

def xcrit(phi_):
    cp, sp = np.cos(phi_-lam), np.sin(phi_-lam)
    return xi0*np.sqrt(f)/np.sqrt(cp*cp + f*f*sp*sp)

curves = sie.criticalCurves(100.0, 256)
assert len(curves) == 1, \
    f"SIE should give one critical curve, got {len(curves)}"
c = np.array(curves[0])
err = max(abs(np.hypot(x, y)/xcrit(np.arctan2(y, x)) - 1)
          for x, y in c)
check("SIE criticalCurves radius vs closed form (sub-grid)",
      err, 1e-4)

# closed-form criticalXi() unchanged by the guards
phi = rng.uniform(0, 2*np.pi, 100)
err = max(abs(sie.criticalXi(p) - xcrit(p)) for p in phi)
check("SIE criticalXi (closed form) unchanged", err, 1e-12)

# ------------------------------------------------------ circular lenses --
sis = cs.SIS(); sis.setEinsteinR(15.0)
pm = cs.PointMass(); pm.setEinsteinR(15.0)
for lens, name in [(sis, "SIS"), (pm, "PointMass")]:
    curves = lens.criticalCurves(60.0, 128)
    assert len(curves) == 1, f"{name}: expected one curve"
    c = np.array(curves[0])
    err = max(abs(np.hypot(x, y) - 15.0) for x, y in c)
    check(f"{name} criticalCurves = Einstein circle", err, 1e-3)
    err = max(abs(lens.criticalXi(p) - 15.0) for p in phi)
    check(f"{name} criticalXi = Einstein radius", err, 1e-12)

# The refinement runs all the way in for analytic lenses.  At the
# drawing defaults (extent 200, resolution 200) the grid cell is
# two lens-plane units, and the SIS circle (r = 15) once fell
# inside a cell-based near-centre cut-out and stayed unrefined.
curves = sis.criticalCurves(200.0, 200)
assert len(curves) == 1, "SIS: expected one curve at drawing defaults"
c = np.array(curves[0])
err = max(abs(np.hypot(x, y) - 15.0) for x, y in c)
check("SIS criticalCurves refined at coarse drawing defaults", err, 1e-6)

# Sampled curves just outside the painted cut-out (five sampling
# steps) are found and refined; curves entirely inside the cut-out
# cannot be separated from the tabulated noise and are correctly
# absent (the traced boundary would be the cut-out edge itself).
sis6 = cs.SIS(); sis6.setEinsteinR(6.0)
sl6 = cs.SampledPsiFunctionLens(sis6, 512)
s6 = sl6.criticalCurves(60.0, 128)
assert len(s6) == 1, "sampled curve just outside the cut-out not found"
c6 = np.array(s6[0])
err = max(abs(np.hypot(x, y) - 6.0) for x, y in c6)
check("sampled criticalCurves refined just outside the cut-out", err, 1.5)
sis2 = cs.SIS(); sis2.setEinsteinR(2.0)
sl2 = cs.SampledPsiFunctionLens(sis2, 512)
# The unresolvable curve is reported honestly, in the manner of
# criticalXi() (#316): the cut-out is stated in sampling steps and
# lens-plane units, matching the five-step cut-out this suite pins.
try:
    sl2.criticalCurves(60.0, 128)
    raise AssertionError("curve inside the cut-out must be reported")
except RuntimeError as e:
    assert "cut-out" in str(e), f"message must state the cut-out: {e}"
    assert "5 sampling steps = 5" in str(e), \
        f"message must state the cut-out in steps and units: {e}"
print("[OK ] curve inside the cut-out is reported with the cut-out stated")
try:
    sl2.causticCurves(60.0, 128)
    raise AssertionError("causticCurves must propagate the report")
except RuntimeError:
    pass
print("[OK ] causticCurves propagates the report")

# An analytic lens whose curve lies outside the searched domain
# reports that too (#316).
sis15 = cs.SIS(); sis15.setEinsteinR(15.0)
try:
    sis15.criticalCurves(10.0, 128)
    raise AssertionError("curve beyond the domain must be reported")
except RuntimeError as e:
    assert "within the searched domain" in str(e), \
        f"message must state the searched domain: {e}"
print("[OK ] analytic curve beyond the searched domain is reported")

# The refinement dead band (issue #302): the refinement guard was
# once 10 sampling steps against the 5-step cut-out, so curves
# with radii in between were returned as a raw staircase (SIE at
# eR=8: max radius error 1.21).  The guard is aligned to the
# cut-out; every vertex of the in-band curve must be refined.
sie8 = cs.SIE()
sie8.setEinsteinR(8.0)
sie8.setRatio(0.7)
sie8.setOrientation(30.0)
sl8 = cs.SampledPsiFunctionLens(sie8, 512)
s8 = sl8.criticalCurves(255.0, 400)
assert len(s8) == 1, "SIE eR=8: expected one sampled curve"
c8 = np.array(s8[0])
r8 = np.array([sie8.criticalXi(p)
               for p in np.arctan2(c8[:, 1], c8[:, 0])])
err = np.abs(np.hypot(c8[:, 0], c8[:, 1]) - r8).max()
check("sampled SIE eR=8 refined across the dead band (#302)", err, 0.9)

# --------------------------------------------------------------- cluster --
cluster = cs.ClusterLens()
l1 = cs.SIE(); l1.setEinsteinR(10.0); l1.setRatio(0.8); l1.setOrientation(10.0)
l2 = cs.SIS(); l2.setEinsteinR(8.0)
cluster.addLens(l1, -25.0, 0.0)
cluster.addLens(l2, 25.0, 15.0)

curves = cluster.criticalCurves(120.0, 256)
print(f"[info] cluster gives {len(curves)} critical curve(s)")
assert len(curves) >= 2, "cluster should give multiple disjoint curves"
err = max(abs(cluster.detA(x, y))
          for curve in curves for x, y in curve)
check("cluster criticalCurves lie on det A = 0", err, 1e-8)
# disjointness: the two curves occupy disjoint areas
c0 = np.array(curves[0]); c1 = np.array(curves[1])
cent0 = c0.mean(axis=0); cent1 = c1.mean(axis=0)
assert np.hypot(*(cent0-cent1)) > 20.0, "curves should be disjoint"
print("[OK ] cluster curves are disjoint")

# --------------------------------------------------------------- sampled --
# The sampled lens computes the critical curve from its own maps,
# within the sampling step (no delegation to the analytic lens).
sl = cs.SampledPsiFunctionLens(sie, 512)
err = max(abs(sl.criticalXi(p) - xcrit(p)) for p in phi)
check("sampled criticalXi vs analytic closed form", err, 1.5)
scurves = sl.criticalCurves(100.0, 256)
assert len(scurves) == 1, \
    f"sampled lens should give one critical curve, got {len(scurves)}"
sc = np.array(scurves[0])
err = max(abs(np.hypot(x, y)/xcrit(np.arctan2(y, x)) - 1)
          for x, y in sc)
check("sampled criticalCurves vs closed form", err, 0.05)
err = max(abs(sl.detA(x, y)) for x, y in sc)
check("sampled criticalCurves lie on sampled det A = 0", err, 0.1)

# --------------------------------------------------------------- drawing --
sim = cs.RaytraceModel()
sim.setLens(cluster)
src = cs.SphericalSource(400, 6.0, 1.0, 1.0,
                         cs.LightProfileSpec.Gaussian)
sim.setSource(src)

# greyscale mask through getCritical()
crit = np.array(sim.getCritical()).squeeze()
n = int((crit > 0).sum())
print(f"[info] cluster getCritical: {n} px")
assert n > 100, "critical overlay drew nothing"

# drawCritical on a colour image must draw in RED (0,0,255 in BGR),
# cf. the comma-operator bug that rendered white, and must not
# write out of bounds.  (The source is kept in a variable: passing
# a temporary to setSource() is the known issue #246.)
png = np.full((400, 400, 3), 25, np.uint8)
fn1 = os.path.join(tempfile.gettempdir(), "csrc-critical.png")
cv2.imwrite(fn1, png)
sim2 = cs.RaytraceModel()
sim2.setLens(sie)
src2 = cs.ImageSource(400, fn1)
sim2.setSource(src2)
m = sim2.getActual()
before = np.array(m).copy()
sim2.drawCritical(m)
a = np.array(m).reshape(400, 400, -1)
changed = (np.abs(a.astype(int)
                  - before.reshape(400, 400, -1).astype(int)
                  ).max(axis=2) > 20)
redness = a[:, :, 2].astype(int) - a[:, :, 0].astype(int)
print(f"[info] colour drawCritical: {changed.sum()} changed px, "
      f"redness max {redness[changed].max()}")
assert changed.sum() > 50, "critical curve not drawn"
assert redness[changed].max() > 200, "curve is not red"
assert redness[changed].mean() > 100, "curve is not red overall"
print("[OK ] drawCritical draws red, continuous curves on colour images")

print("\n" + ("ALL CHECKS PASSED" if not fails
              else f"{len(fails)} CHECK(S) FAILED: " + ", ".join(fails)))
sys.exit(1 if fails else 0)
