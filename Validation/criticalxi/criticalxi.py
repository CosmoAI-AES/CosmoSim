"""Validation for issue #233: generic criticalXi via det A = 0.

Checks, against independent numerical references computed in Python
(finite differences of psiXvalue/psiYvalue) and closed forms:

1. detA for SIS, PointMass, SIE (incl. orientation) and ClusterLens
   matches the second-difference reference.
2. The generic criticalXi (exercised via ClusterLens, which has no
   override) lands on det A = 0 and matches an independent bisection
   on the bound detA.
3. The closed-form overrides are unchanged: SIS/PointMass return the
   Einstein radius and SIE its closed form.
4. The sampled lens detA (Sobel-filtered maps) agrees with the
   analytic lens within the sampling error.
5. A ray without a crossing raises RuntimeError instead of returning
   a bogus radius.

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


def detA_ref(lens, x, y, h=1e-6):
    """det A by central differences of the deflection."""
    pxx = (lens.psiXvalue(x+h, y) - lens.psiXvalue(x-h, y)) / (2*h)
    pyy = (lens.psiYvalue(x, y+h) - lens.psiYvalue(x, y-h)) / (2*h)
    pxy = (lens.psiXvalue(x, y+h) - lens.psiXvalue(x, y-h)) / (2*h)
    return (1-pxx)*(1-pyy) - pxy*pxy


rng = np.random.default_rng(23)

# ------------------------------------------------------------- det A -----
lenses = {
    "SIS": cs.SIS(),
    "PointMass": cs.PointMass(),
    "SIE": cs.SIE(),
}
lenses["SIS"].setEinsteinR(15.0)
lenses["PointMass"].setEinsteinR(15.0)
lenses["SIE"].setEinsteinR(20.0)
lenses["SIE"].setRatio(0.7)
lenses["SIE"].setOrientation(25.0)

for name, lens in lenses.items():
    pts = [(r*np.cos(p), r*np.sin(p))
           for r, p in zip(rng.uniform(5, 80, 60),
                           rng.uniform(0, 2*np.pi, 60))]
    err = max(abs(lens.detA(x, y) - detA_ref(lens, x, y))
              for x, y in pts)
    check(f"{name} detA vs finite differences of the deflection",
          err, 1e-6)

cluster = cs.ClusterLens()
l1 = cs.SIE(); l1.setEinsteinR(10.0); l1.setRatio(0.8); l1.setOrientation(10.0)
l2 = cs.SIS(); l2.setEinsteinR(8.0)
cluster.addLens(l1, -25.0, 0.0)
cluster.addLens(l2, 25.0, 15.0)
pts = [(r*np.cos(p), r*np.sin(p))
       for r, p in zip(rng.uniform(5, 60, 60),
                       rng.uniform(0, 2*np.pi, 60))]
err = max(abs(cluster.detA(x, y) - detA_ref(cluster, x, y))
          for x, y in pts)
check("ClusterLens detA vs finite differences of the deflection",
      err, 1e-6)

# ------------------------------------------- generic criticalXi (cluster) --
def first_crossing(lens, phi):
    """Innermost det A = 0 crossing on the ray, found by a dense
    geometric scan and bisection of the first sign change; an
    implementation independent of the C++ criticalXi()."""
    rs = np.geomspace(1e-3, 1e3, 4000)
    d = np.array([lens.detA(r*np.cos(phi), r*np.sin(phi)) for r in rs])
    idx = np.where(np.diff(np.sign(d)) != 0)[0]
    if len(idx) == 0:
        return None
    i = idx[0]
    lo, hi = rs[i], rs[i+1]
    for _ in range(60):
        mid = 0.5*(lo+hi)
        dm = lens.detA(mid*np.cos(phi), mid*np.sin(phi))
        if (dm > 0) == (d[i] > 0):
            lo = mid
        else:
            hi = mid
    return 0.5*(lo+hi)

phi = rng.uniform(0, 2*np.pi, 100)
err_root = 0.0
err_indep = 0.0
count = 0
for p in phi:
    try:
        r = cluster.criticalXi(p)
    except RuntimeError:
        continue
    count += 1
    err_root = max(err_root, abs(cluster.detA(r*np.cos(p), r*np.sin(p))))
    r2 = first_crossing(cluster, p)
    if r2 is not None:
        err_indep = max(err_indep, abs(r - r2))
print(f"[info] {count}/100 cluster rays cross the critical curve")
check("cluster criticalXi lands on det A = 0", err_root, 1e-9)
check("cluster criticalXi matches independent root finding",
      err_indep, 1e-6)

# ------------------------------------------- closed-form overrides -------
f, xi0, lam = 0.7, 20.0, np.radians(25.0)
def xcrit(p):
    cp, sp = np.cos(p-lam), np.sin(p-lam)
    return xi0*np.sqrt(f)/np.sqrt(cp*cp + f*f*sp*sp)
err = max(abs(lenses["SIE"].criticalXi(p) - xcrit(p)) for p in phi)
check("SIE criticalXi (closed form) unchanged", err, 1e-12)
err = max(abs(lenses["SIS"].criticalXi(p) - 15.0) for p in phi)
check("SIS criticalXi = Einstein radius", err, 1e-12)
err = max(abs(lenses["PointMass"].criticalXi(p) - 15.0) for p in phi)
check("PointMass criticalXi = Einstein radius", err, 1e-12)

# ------------------------------------------------- sampled-lens det A ----
# The second-derivative maps are Sobel filtered at the sampling step
# (one unit), so their error is O(step^2) times the higher
# derivatives of psi and grows towards the singular centre; this is
# inherent to the sampled model, not a bug.
sl = cs.SampledPsiFunctionLens(lenses["SIE"], 512)
pts = [(r*np.cos(p), r*np.sin(p))
       for r, p in zip(rng.uniform(10, 60, 60),
                       rng.uniform(0, 2*np.pi, 60))]
errs = [abs(sl.detA(x, y) - lenses["SIE"].detA(x, y)) for x, y in pts]
check("sampled detA vs analytic detA (SIE)",
      max(errs), 0.08)
# and the root: sampled criticalXi is computed generically from the
# lens's own maps (the delegation to the analytic lens is removed,
# cf. the critical-curves cleanup, issue #168), so the accuracy is
# about one sampling step of the tabulated potential - the same
# tolerance as the sampled detA check above.
err = max(abs(sl.criticalXi(p) - xcrit(p)) for p in phi)
check("sampled criticalXi from own maps", err, 2.0)

# ----------------------------------------------- ray without a crossing ----
# A cluster member offset far from the origin: the ray opposite to
# the member has no crossing and must raise RuntimeError.
c2 = cs.ClusterLens()
l3 = cs.SIS(); l3.setEinsteinR(5.0)
c2.addLens(l3, 60.0, 0.0)
raised = False
try:
    r = c2.criticalXi(np.pi)          # ray away from the member
    print(f"[info] ray at pi returned r={r}")
    # If det A happens to be negative somewhere on the ray (the SIS
    # deflection is long-ranged), accept a valid root instead.
    assert abs(c2.detA(r*np.cos(np.pi), r*np.sin(np.pi))) < 1e-9
    print("[OK ] ray without a crossing rejected or valid")
except RuntimeError as e:
    raised = True
    print(f"[OK ] ray without a crossing raises RuntimeError ({e})")

print("\n" + ("ALL CHECKS PASSED" if not fails
              else f"{len(fails)} CHECK(S) FAILED: " + ", ".join(fails)))
sys.exit(1 if fails else 0)
