"""Validation comparing the caustics of the sampled lenses against
their analytic counterparts.

The caustic machinery (caustic(phi), causticCurves()) is generic:
the critical point is found on the lens's own det A and mapped
through the lens equation with the lens's own gradient values.
For a SampledPsiFunctionLens both are tabulated - piecewise
constant per pixel - so the sampled caustic deviates from the
analytic one by about one sampling step (one lens-plane unit at
the standard map resolutions), inherited from the sampled
critical curve through the lens-equation mapping.

For each lens model the test compares:

1.  the pointwise caustic caustic(phi) over a full turn of ray
    directions, and
2.  the complete caustic curves causticCurves() as point sets -
    the nearest-point distance from every vertex of one curve to
    the other, in both directions, so that missing or spurious
    parts fail on either side.

Lens models: SIS and the point mass (the degenerate point caustic
at the origin - the comparison bounds how far the sampled
machinery scatters a curve that collapses to a single point) and
SIE (the tilted astroid, with the orientation exercising the
co-ordinate conventions of the natural-storage maps).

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

    # pointwise caustic: the sampled radius error (about one
    # sampling step) is amplified by the local sensitivity of the
    # caustic point, |d eta / d xi| = 1 + R^2/r^2, which is 2 for
    # the point mass and 1 for SIS at their critical radii - the
    # bound is the step, its worst amplification, and the
    # gradient-read error.
    err = max(np.hypot(*(np.array(sampled.caustic(p))
                         - np.array(analytic.caustic(p))))
              for p in phi)
    check(f"{name} sampled caustic vs analytic", err, 2.5)

    # complete caustic curves as point sets
    acurves = analytic.causticCurves(100.0, 256)
    scurves = sampled.causticCurves(100.0, 256)
    assert len(acurves) == 1 and len(scurves) == 1, \
        f"{name}: expected one caustic curve, got " \
        f"{len(acurves)} analytic / {len(scurves)} sampled"
    err = curve_err(acurves[0], scurves[0])
    check(f"{name} sampled causticCurves vs analytic", err, 3.0)

print("\n" + ("ALL CHECKS PASSED" if not fails
              else f"{len(fails)} CHECK(S) FAILED: " + ", ".join(fails)))
sys.exit(1 if fails else 0)
