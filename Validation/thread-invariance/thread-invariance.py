"""Validation of the thread-invariance of the OpenMP-parallelised
outputs (issue #308).

The parallel regions are designed for bit-identical output at
every thread count: each grid cell and each flattened buffer slot
is written by exactly one thread, the assemblies preserve the
order, and the evaluated functions (detA(), psiXvalue(),
psiYvalue()) are const, pure evaluations.  The contract was
validated as one-off local checks when the regions were built
(#280); this suite re-checks it on every run, so that a future
change introducing a reduction, reordering an assembly, or adding
an accidental shared write fails loudly instead of passing
silently through the tolerance-based suites.

The digest covers the parallelised outputs of the curve
machinery: the critical/caustic curve polygons of five lens
models (SIS, SIE, point mass, cluster, sampled SIE) at two
resolutions each, the drawn overlays (drawCritical()/
drawCaustics()), and the sampled potential and derivative maps
read back over a coarse grid.  It is computed in a separate
process for each OMP_NUM_THREADS setting - the runtime reads the
environment at start-up and the bindings expose no setter - and
the digests must be identical.  A mismatch is a race or an order
dependence in a parallel region: a violation of the OpenMP
design contract, not a tolerance question; there is no
acceptable flakiness.

Run through the validation driver, which sets up the Python
environment (repository root, PYTHONPATH, interpreter) via
bin/env.sh:

    sh test.sh
"""
import hashlib
import os
import subprocess
import sys

THREADS = (1, 4, 25)
MARKER = "DIGEST:"


def compute_digest():
    """Compute the sha256 over the parallelised outputs."""
    import tempfile

    import cv2
    import numpy as np

    from CosmoSim import CosmoSimPy as cs

    h = hashlib.sha256()

    sis = cs.SIS()
    sis.setEinsteinR(15.0)
    sie = cs.SIE()
    sie.setEinsteinR(20.0)
    sie.setRatio(0.7)
    sie.setOrientation(25.0)
    pm = cs.PointMass()
    pm.setEinsteinR(15.0)
    cluster = cs.ClusterLens()
    l1 = cs.SIE()
    l1.setEinsteinR(10.0)
    l1.setRatio(0.8)
    l1.setOrientation(10.0)
    l2 = cs.SIS()
    l2.setEinsteinR(8.0)
    cluster.addLens(l1, -25.0, 0.0)
    cluster.addLens(l2, 25.0, 15.0)
    sl = cs.SampledPsiFunctionLens(sie, 512)

    # The #280 regions: the curve polygons at two resolutions.
    for lens in (sis, sie, pm, cluster, sl):
        for res in (128, 256):
            for curve in lens.criticalCurves(120.0, res):
                h.update(np.array(curve, dtype=np.float64).tobytes())
            for curve in lens.causticCurves(120.0, res):
                h.update(np.array(curve, dtype=np.float64).tobytes())

    # The drawn overlays (through the SimulatorModel drawing).
    pngfn = os.path.join(tempfile.gettempdir(), "thread-invariance-src.png")
    for lens in (sie, pm, cluster):
        sim = cs.RaytraceModel()
        sim.setLens(lens)
        cv2.imwrite(pngfn, np.full((400, 400, 3), 25, np.uint8))
        sim.setSource(cs.ImageSource(400, pngfn))
        m = sim.getActual()
        sim.drawCaustics(m)
        sim.drawCritical(m)
        h.update(np.array(m).tobytes())

    # The sampled potential and derivative maps (the #282 region),
    # read back over a coarse grid - detA() covers the three
    # second-derivative maps through the public surface.
    for x in range(-250, 251, 20):
        for y in range(-250, 251, 20):
            for f in (sl.psiValue, sl.psiXvalue, sl.psiYvalue, sl.detA):
                h.update(np.float64(f(x, y)).tobytes())

    return h.hexdigest()


if MARKER in sys.argv:
    # Digest mode: run in a fresh process under a fixed
    # OMP_NUM_THREADS (set by the parent), print the digest as the
    # marked line - the C++ layer prints image-loading notices to
    # the same stream.
    print(MARKER, compute_digest())
    sys.exit(0)

fails = []


def check(name, ok, detail=""):
    print(f"[{'OK ' if ok else 'FAIL'}] {name}{(': ' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


digests = {}
for t in THREADS:
    env = dict(os.environ, OMP_NUM_THREADS=str(t))
    r = subprocess.run(
        [sys.executable, os.path.abspath(__file__), MARKER],
        capture_output=True, text=True, env=env)
    line = next((ln for ln in r.stdout.splitlines()
                 if ln.startswith(MARKER)), None)
    if r.returncode != 0 or line is None:
        check(f"digest computed at OMP_NUM_THREADS={t}", False,
              (r.stderr.strip() or r.stdout.strip())[-120:])
        continue
    digests[t] = line[len(MARKER):].strip()
    print(f"[info] OMP_NUM_THREADS={t}: digest {digests[t]}")
    check(f"digest computed at OMP_NUM_THREADS={t}", True)

identical = len(digests) == len(THREADS) and len(set(digests.values())) == 1
check("digests identical at OMP_NUM_THREADS "
      + "/".join(map(str, THREADS)), identical,
      "" if identical else "race or order dependence in a parallel region")

print("\n" + ("ALL CHECKS PASSED" if not fails
              else f"{len(fails)} CHECK(S) FAILED: " + ", ".join(fails)))
sys.exit(1 if fails else 0)
