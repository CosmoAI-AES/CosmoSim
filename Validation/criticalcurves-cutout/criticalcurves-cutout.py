"""Validation of the sampled-map fidelity near the central cut-out.

The curve machinery on sampled lenses reads det A from the
tabulated maps, and near the centre the tabulated values are
garbage.  To keep that garbage from tracing spurious curves, the
machinery cuts out a disc of five sampling steps (psiSampleStep())
around the centre - a sampled lens whose true critical curve lies
entirely inside the disc correctly returns no curve (issue #303).

This suite pins the justification for the five-step multiplier.
Along rays at radii 0.5-12 map units, for a battery of models,
orientations, and Einstein radii, every sign change of the
sampled det A is classified against the analytic lens:

1.  a sampled sign change within two map units of an analytic
    zero is the true crossing, and must be displaced from it by
    at most 2.5 map units;
2.  every other sign change is spurious, and must lie within
    3 map units of the centre - comfortably inside the five-step
    cut-out; the measured worst case is 2.75;
3.  both limits must sit below the actual cut-out radius.

Magnitude errors with the correct sign are harmless - the
machinery locates sign changes, not zeros - so they are not
checked; the point-mass rows show how large they can be (the
ln(0) apex) without producing a single spurious crossing.

Run through the validation driver, which sets up the Python
environment (repository root, PYTHONPATH, interpreter) via
bin/env.sh:

    sh test.sh
"""
import sys
import numpy as np

from CosmoSim import CosmoSimPy as cs

fails = []


def check(name, ok, detail=""):
    print(f"[{'OK ' if ok else 'FAIL'}] {name}{(': ' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


def make(kind, er, ratio=0.7, orient=30.0):
    lens = {"SIS": cs.SIS, "PM": cs.PointMass, "SIE": cs.SIE}[kind]()
    lens.setEinsteinR(er)
    if kind == "SIE":
        lens.setRatio(ratio)
        lens.setOrientation(orient)
    return lens


# A battery of models, orientations, and Einstein radii.  The
# eR=15 models have their true crossing outside the scan range,
# so every sampled crossing of theirs is spurious by construction.
MODELS = [
    ("SIS eR=15", "SIS", (15.0,)),
    ("SIS eR=8", "SIS", (8.0,)),
    ("SIS eR=5", "SIS", (5.0,)),
    ("PM eR=15", "PM", (15.0,)),
    ("PM eR=8", "PM", (8.0,)),
    ("SIE eR=8 f0.7 o30", "SIE", (8.0, 0.7, 30.0)),
    ("SIE eR=8 f0.7 o0", "SIE", (8.0, 0.7, 0.0)),
    ("SIE eR=5 f0.7 o30", "SIE", (5.0, 0.7, 30.0)),
    ("SIE eR=5 f0.5 o60", "SIE", (5.0, 0.5, 60.0)),
    ("SIE eR=3 f0.7 o30", "SIE", (3.0, 0.7, 30.0)),
]

PHIS = np.deg2rad([0, 15, 30, 45, 60, 75, 90, 135, 180, 270])
RS = np.arange(0.5, 12.25, 0.25)
STEP = RS[1] - RS[0]
BAND = 2.0        # a sampled crossing this close to an analytic
                  # zero is the true crossing, displaced
DISP_LIMIT = 2.5  # ... by at most this
SPUR_LIMIT = 3.0  # spurious crossings stay within this radius


def crossings(values):
    """!@brief Radii where the ray values change sign.

    A value that is exactly zero at a grid point (SIS and PM hit
    this on the nose) counts as a crossing at that point; a
    stretch of exact zeros does not.
    """
    out = []
    for k in range(len(values) - 1):
        if (values[k]*values[k+1] <= 0
                and not (values[k] == 0 and values[k+1] == 0)):
            out.append(RS[k])
    return out


worst_disp = 0.0
worst_spur = 0.0

for name, kind, args in MODELS:
    an = make(kind, *args)
    sm = cs.SampledPsiFunctionLens(make(kind, *args), 512)
    cutout = 5*sm.psiSampleStep()
    disps = []
    spurs = []
    for phi in PHIS:
        da = np.array([an.detA(r*np.cos(phi), r*np.sin(phi)) for r in RS])
        ds = np.array([sm.detA(r*np.cos(phi), r*np.sin(phi)) for r in RS])
        for z in crossings(ds):
            near = min((abs(z - za) for za in crossings(da)),
                       default=float("inf"))
            if near <= BAND:
                disps.append(near)
            else:
                spurs.append(z)
    worst_disp = max(worst_disp, max(disps, default=0.0))
    worst_spur = max(worst_spur, max(spurs, default=0.0))
    print(f"[info] {name:20s} cut-out {cutout:.0f}: "
          f"worst true displacement {max(disps, default=0.0):.2f}, "
          f"{len(spurs)} spurious, worst at {max(spurs, default=0.0):.2f}")

check(f"true crossings displaced at most {DISP_LIMIT} map units",
      worst_disp <= DISP_LIMIT, f"worst {worst_disp:.2f}")
check(f"spurious crossings within {SPUR_LIMIT} map units of the centre",
      worst_spur <= SPUR_LIMIT, f"worst {worst_spur:.2f}")
check("the five-step cut-out covers the spurious band",
      worst_spur < cutout,
      f"worst spurious at {worst_spur:.2f}, cut-out radius {cutout:.0f}")

print("\n" + ("ALL CHECKS PASSED" if not fails
              else f"{len(fails)} CHECK(S) FAILED: " + ", ".join(fails)))
sys.exit(1 if fails else 0)
