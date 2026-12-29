"""Validation comparing the critical curves of the sampled lenses
against their analytic counterparts.

The SampledPsiFunctionLens computes det A - and with it the
critical-curve machinery (criticalXi(), criticalCurves()) - from
its own tabulated maps: the Sobel-filtered second derivatives are
piecewise constant per pixel, so the sampled curve deviates from
the analytic one by about one sampling step (one lens-plane unit
at the standard map resolutions).  Unlike the image comparisons
(sampled-vs-raytrace), where the discretisation error is O(h^2)
and the images match to the pixel, the curve machinery's accuracy
is O(h): it locates the zero of a piecewise-constant field.

For each lens model the test compares:

1.  the pointwise radius criticalXi(phi) over a full turn of ray
    directions, and
2.  the complete curves criticalCurves() as point sets - the
    nearest-point distance from every vertex of one curve to the
    other, in both directions, so that missing or spurious parts
    fail on either side.

Lens models: SIS and the point mass (the Einstein circle - the
sampled det A of a singular axisymmetric lens is the hardest case
for the cut-out guards) and SIE (a tilted ellipse - the
orientation exercises the co-ordinate conventions of the
natural-storage maps).

Run through the validation driver, which sets up the Python
environment (repository root, PYTHONPATH, interpreter) via
bin/env.sh:

    sh test.sh
"""
import sys
import numpy as np

from CosmoSim import CosmoSimPy as cs

fails = []


def check(name, err, tol):
    ok = err < tol
    print(f"[{'OK ' if ok else 'FAIL'}] {name}: max err = {err:.3e}"
          f" (tol {tol:.0e})")
    if not ok:
        fails.append(name)


def nearest(curve_a, curve_b):
    """Max over the vertices of a of the nearest distance to b."""
    a = np.asarray(curve_a)
    b = np.asarray(curve_b)
    d = np.linalg.norm(a[:, None, :] - b[None, :, :], axis=2).min(axis=1)
    return d.max()


def curve_err(curve_a, curve_b):
    """Nearest-point distance between two curves, both directions."""
    return max(nearest(curve_a, curve_b), nearest(curve_b, curve_a))


def make_sis():
    lens = cs.SIS()
    lens.setEinsteinR(15.0)
    return lens


def make_pointmass():
    lens = cs.PointMass()
    lens.setEinsteinR(15.0)
    return lens


def make_sie():
    lens = cs.SIE()
    lens.setEinsteinR(20.0)
    lens.setRatio(0.7)
    lens.setOrientation(25.0)
    return lens


phi = np.linspace(0, 2*np.pi, 96)[:-1]

for name, make in [("SIS", make_sis),
                  ("PointMass", make_pointmass),
                  ("SIE", make_sie)]:
    analytic = make()
    sampled = cs.SampledPsiFunctionLens(make(), 512)

    # pointwise radius, within the sampling step
    err = max(abs(sampled.criticalXi(p) - analytic.criticalXi(p))
              for p in phi)
    check(f"{name} sampled criticalXi vs analytic", err, 2.0)

    # complete curves as point sets
    acurves = analytic.criticalCurves(100.0, 256)
    scurves = sampled.criticalCurves(100.0, 256)
    assert len(acurves) == 1 and len(scurves) == 1, \
        f"{name}: expected one critical curve, got " \
        f"{len(acurves)} analytic / {len(scurves)} sampled"
    err = curve_err(acurves[0], scurves[0])
    check(f"{name} sampled criticalCurves vs analytic", err, 3.0)

print("\n" + ("ALL CHECKS PASSED" if not fails
              else f"{len(fails)} CHECK(S) FAILED: " + ", ".join(fails)))
sys.exit(1 if fails else 0)
