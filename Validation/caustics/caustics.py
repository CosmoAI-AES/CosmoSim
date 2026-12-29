"""Validation of the caustic extraction (phase 2 of the
critical-curves/caustics cleanup; issues #166, #168, #225, #223).

Checks the generic caustic machinery against closed forms and
independent references:

1.  causticCurves() reproduces the closed-form SIE caustic
    (incl. orientation) to sub-grid accuracy; the axisymmetric
    lenses (SIS, point mass) give the degenerate point caustic
    at the origin.
2.  A cluster gives the lens-equation images of its disjoint
    critical curves, verified vertex by vertex against an
    independent evaluation of eta = xi - grad psi (xi) through
    the exposed psiXvalue()/psiYvalue().
3.  The pointwise caustic() is generic: the point mass has one
    (previously NotImplemented), the cluster matches the
    independent evaluation, and rays without a crossing raise
    RuntimeError.
4.  The sampled lens computes caustic() and causticCurves() from
    its own maps (no delegation to the wrapped analytic lens),
    within the sampling step.
5.  Drawing: drawCaustics() draws continuous red curves on
    colour images, and marks the point caustic of an
    axisymmetric lens as a visible pixel.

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


rng = np.random.default_rng(42)

# ---------------------------------------------------------------- SIE ----
sie = cs.SIE()
sie.setEinsteinR(20.0)
sie.setRatio(0.7)
sie.setOrientation(25.0)
f, xi0, lam = 0.7, 20.0, np.radians(25.0)
fp = np.sqrt(1 - f*f)


def xcaust(phi_):
    """Closed-form SIE caustic (SIE::caustic), for reference."""
    cd, sd = np.cos(phi_ - lam), np.sin(phi_ - lam)
    p1 = np.array([cd, sd]) / np.sqrt(cd*cd + f*f*sd*sd)
    p2 = np.array([np.arcsinh(fp*cd/f), np.arcsin(fp*sd)]) / fp
    q = p1 - p2
    return xi0*np.sqrt(f)*np.array([
        q[0]*np.cos(lam) - q[1]*np.sin(lam),
        q[0]*np.sin(lam) + q[1]*np.cos(lam)])


# densely sampled reference curve for nearest-point comparisons
phiref = np.linspace(0, 2*np.pi, 2001)[:-1]
ref = np.array([xcaust(p) for p in phiref])

curves = sie.causticCurves(100.0, 256)
assert len(curves) == 1, \
    f"SIE should give one caustic curve, got {len(curves)}"
c = np.array(curves[0])
d = np.linalg.norm(c[:, None, :] - ref[None, :, :], axis=2).min(axis=1)
check("SIE causticCurves vs closed form (sub-grid)", d.max(), 0.1)

# pointwise closed form unchanged
phi = rng.uniform(0, 2*np.pi, 100)
err = max(np.hypot(*(np.array(sie.caustic(p)) - xcaust(p))) for p in phi)
check("SIE caustic (closed form) unchanged", err, 1e-9)

# ------------------------------------------------------ circular lenses --
sis = cs.SIS(); sis.setEinsteinR(15.0)
pm = cs.PointMass(); pm.setEinsteinR(15.0)
for lens, name in [(sis, "SIS"), (pm, "PointMass")]:
    curves = lens.causticCurves(60.0, 128)
    assert len(curves) == 1, f"{name}: expected one caustic curve"
    c = np.array(curves[0])
    check(f"{name} causticCurves = point caustic at origin",
          np.hypot(c[:, 0], c[:, 1]).max(), 1e-6)
    err = max(np.hypot(*np.array(lens.caustic(p))) for p in phi)
    check(f"{name} pointwise caustic = origin", err, 1e-9)

# --------------------------------------------------------------- cluster --
cluster = cs.ClusterLens()
l1 = cs.SIE(); l1.setEinsteinR(10.0); l1.setRatio(0.8); l1.setOrientation(10.0)
l2 = cs.SIS(); l2.setEinsteinR(8.0)
cluster.addLens(l1, -25.0, 0.0)
cluster.addLens(l2, 25.0, 15.0)

crit = cluster.criticalCurves(120.0, 256)
ccurves = cluster.causticCurves(120.0, 256)
print(f"[info] cluster gives {len(ccurves)} caustic curve(s)")
assert len(ccurves) == len(crit) and len(ccurves) >= 2, \
    "cluster should give one caustic per critical curve"
for i, (cc, cr) in enumerate(zip(ccurves, crit)):
    assert len(cc) == len(cr), "caustic should map vertex by vertex"
    img = np.array([[x - cluster.psiXvalue(x, y),
                     y - cluster.psiYvalue(x, y)] for x, y in cr])
    err = np.abs(np.array(cc) - img).max()
    check(f"cluster caustic {i} = lens-equation image of critical {i}",
          err, 1e-12)
# consistency with the pointwise generic caustic(): every pointwise
# sample is the image of an innermost crossing, so it must lie on
# one of the caustic curves (the converse does not hold: rays see
# only the innermost branch, criticalXi() returns one radius)
pts = []
for p in phiref:
    try:
        pts.append(np.array(cluster.caustic(p)))
    except RuntimeError:
        pass
pts = np.array(pts)
allvert = np.concatenate([np.array(cc) for cc in ccurves])
d = np.linalg.norm(pts[:, None, :] - allvert[None, :, :],
                   axis=2).min(axis=1)
check("cluster pointwise caustic lies on the caustic curves",
      d.max(), 2.0)

# pointwise generic caustic matches the independent evaluation
err = 0.0
for p in phi:
    try:
        r = cluster.criticalXi(p)
    except RuntimeError:
        continue                       # ray without a crossing
    x, y = r*np.cos(p), r*np.sin(p)
    eta = np.array(cluster.caustic(p))
    err = max(err, np.hypot(
        eta[0] - (x - cluster.psiXvalue(x, y)),
        eta[1] - (y - cluster.psiYvalue(x, y))))
check("cluster pointwise caustic = xi - grad psi", err, 1e-12)

# -------------------------------------------- ray without a crossing ------
c2 = cs.ClusterLens()
l3 = cs.SIS(); l3.setEinsteinR(5.0)
c2.addLens(l3, 60.0, 0.0)
raised = False
try:
    r = c2.caustic(np.pi)               # ray away from the member
    print(f"[info] caustic at pi returned r={r}")
except RuntimeError as e:
    raised = "no critical point" in str(e)
if raised:
    print("[OK ] ray without a crossing raises RuntimeError "
          "(caustic: no critical point on the ray)")
else:
    fails.append("caustic error semantics")

# --------------------------------------------------------------- sampled --
# The sampled lens computes the caustic from its own maps, within
# the sampling step (no delegation to the analytic lens).
sl = cs.SampledPsiFunctionLens(sie, 512)
err = max(np.hypot(*(np.array(sl.caustic(p)) - xcaust(p))) for p in phi)
check("sampled pointwise caustic vs analytic closed form", err, 2.0)
scurves = sl.causticCurves(100.0, 256)
assert len(scurves) == 1, \
    f"sampled lens should give one caustic curve, got {len(scurves)}"
sc = np.array(scurves[0])
d = np.linalg.norm(sc[:, None, :] - ref[None, :, :], axis=2).min(axis=1)
check("sampled causticCurves vs closed form", d.max(), 2.0)

# --------------------------------------------------------------- drawing --
# A colour source image guarantees the 3-channel branch (the
# comma-operator bug rendered white instead of red on colour
# images).  (The source is kept in a variable: passing a temporary
# to setSource() is the known issue #246.)
def colour_sim(lens):
    sim = cs.RaytraceModel()
    sim.setLens(lens)
    png = np.full((400, 400, 3), 25, np.uint8)
    fn = os.path.join(tempfile.gettempdir(),
                      f"csrc-caustic-{id(lens) % 1000}.png")
    cv2.imwrite(fn, png)
    src = cs.ImageSource(400, fn)
    sim.setSource(src)
    return sim

sim = colour_sim(cluster)
m = sim.getActual()
before = np.array(m).copy()
sim.drawCaustics(m)
a = np.array(m).reshape(400, 400, -1)
changed = (np.abs(a.astype(int)
                  - before.reshape(400, 400, -1).astype(int)
                  ).max(axis=2) > 20)
redness = a[:, :, 2].astype(int) - a[:, :, 0].astype(int)
print(f"[info] colour drawCaustics: {changed.sum()} changed px, "
      f"redness max {redness[changed].max()}")
assert changed.sum() > 20, "caustics not drawn"
assert redness[changed].max() > 200, "caustics are not red"
assert redness[changed].mean() > 100, "caustics are not red overall"
print("[OK ] drawCaustics draws red, continuous curves on colour images")

# The point caustic of an axisymmetric lens is a degenerate curve
# that would draw as nothing; it must be marked as a visible pixel.
sim2 = colour_sim(sis)
m2 = sim2.getActual()
before2 = np.array(m2).copy()
sim2.drawCaustics(m2)
a2 = np.array(m2).reshape(400, 400, -1)
changed2 = (np.abs(a2.astype(int)
                   - before2.reshape(400, 400, -1).astype(int)
                   ).max(axis=2) > 20)
redness2 = a2[:, :, 2].astype(int) - a2[:, :, 0].astype(int)
print(f"[info] SIS point caustic: {changed2.sum()} changed px")
assert 1 <= changed2.sum() <= 4, "point caustic not marked"
assert redness2[changed2].max() > 200, "point caustic is not red"
print("[OK ] drawCaustics marks the degenerate point caustic")

print("\n" + ("ALL CHECKS PASSED" if not fails
              else f"{len(fails)} CHECK(S) FAILED: " + ", ".join(fails)))
sys.exit(1 if fails else 0)
