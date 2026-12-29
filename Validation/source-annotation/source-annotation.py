"""Validation of the source-image annotation: the caustics overlay
of the notebook API (issue #227).

The caustics live in the source plane, so the natural annotation of
the source image is the caustic curves - the twin of the critical
curve that getAnnotated() overlays on the distorted image.
GenericSim.getActualImage() draws them when a colour is given: the
caustic mask comes from the simulator's getCaustics() (the twin of
the critical-curve mask getCritical()) and is overlaid in the
requested colour, by the same mechanism as the critical-curve
overlay.

The test pins the contract of the plumbing through SimImage, the
class used in the notebook demos:

1.  without a colour the output is unchanged - byte-identical to
    the plain call, so existing notebook workflows are not
    affected;
2.  the SIE caustic (a tilted astroid) appears on the source image
    in the requested colour, and every changed pixel lies on the
    analytic caustic - no spurious marks;
3.  the SIS caustic degenerates to a point and is marked as
    exactly one pixel.

Run through the validation driver, which sets up the Python
environment (repository root, PYTHONPATH, interpreter) via
bin/env.sh:

    sh test.sh
"""
import sys
import numpy as np

from CosmoSim import Parameters
from CosmoSim.datagen import SimImage

fails = []


def check(name, ok, detail=""):
    print(f"[{'OK ' if ok else 'FAIL'}] {name}{(': ' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


def make_sim(lenscfg):
    """A SimImage for the notebook-style parameter dict."""
    cfg = {
        "simulator": {"model": "Raytrace"},
        "lens": lenscfg,
        "source": {"mode": "SersicSphere", "sigma": 20},
        "position": {"x": 11.01, "y": 0.31},
    }
    return SimImage(Parameters(fileconfig=cfg), verbose=0)


colour = (0, 0, 255)  # red, in OpenCV BGR order

# ------------------------------------------------- unchanged without colour
sim = make_sim({"mode": "SIE", "einsteinradius": 46,
                "ellipseratio": 0.34, "orientation": 107})
plain = np.array(sim.getActualImage())
again = np.array(sim.getActualImage(caustics=None))
check("SIE source image unchanged with caustics=None",
      np.array_equal(plain, again))

# ------------------------------------------------------- the SIE astroid --
# (the overlay converts a greyscale source to colour, like the
# critical-curve overlay in getAnnotated(); the comparison below
# broadcasts over the channels)
annotated = np.array(sim.getActualImage(caustics=colour))
diff = np.abs(annotated.astype(int)
              - plain.reshape(*plain.shape[:2], -1).astype(int))
changed = diff.max(axis=2) > 20
print(f"[info] SIE drawCaustics overlay: {changed.sum()} changed px")

# the colour: the changed pixels must be red (the anti-aliased
# edge of the overlay is faint by construction, so the check is on
# the overall and the peak redness, like the caustics suite)
redness = annotated[:, :, 2].astype(int) - annotated[:, :, 0].astype(int)
check("SIE caustics drawn in the requested colour",
      changed.sum() > 100 and redness[changed].max() > 200
      and redness[changed].mean() > 100,
      f"redness max {redness[changed].max() if changed.any() else 'n/a'}, "
      f"mean {redness[changed].mean() if changed.any() else 'n/a'}")

# the geometry: every changed pixel lies on the analytic caustic
# (same extent and resolution as drawCaustics uses internally)
extent = min(annotated.shape[:2]) / 2.0
curves = sim.lens.causticCurves(extent, max(128, int(extent)))
pts = np.vstack([np.asarray(c) for c in curves])
ij = np.argwhere(changed)
# image co-ordinates: (x, y) = (col - N/2, N/2 - row)
n = annotated.shape[0]
xy = np.stack([ij[:, 1] - n / 2.0, n / 2.0 - ij[:, 0]], axis=1)
d = np.linalg.norm(xy[:, None, :] - pts[None, :, :], axis=2).min(axis=1)
check("SIE changed pixels lie on the analytic caustic",
      changed.sum() > 100 and d.max() < 3.0,
      f"max distance {d.max():.2f} px")

# ------------------------------------------------------- the SIS point ---
sim2 = make_sim({"mode": "SIS", "einsteinradius": 20})
plain2 = np.array(sim2.getActualImage())
annotated2 = np.array(sim2.getActualImage(caustics=colour))
diff2 = np.abs(annotated2.astype(int)
               - plain2.reshape(*plain2.shape[:2], -1).astype(int))
changed2 = diff2.max(axis=2) > 20
print(f"[info] SIS drawCaustics overlay: {changed2.sum()} changed px")
check("SIS point caustic marked as exactly one pixel",
      changed2.sum() == 1,
      f"{changed2.sum()} pixel(s)")
if changed2.sum() == 1:
    ij = np.argwhere(changed2)[0]
    n = annotated2.shape[0]
    xy = (ij[1] - n / 2.0, n / 2.0 - ij[0])
    check("SIS point caustic marked at the origin",
          abs(xy[0]) < 2.0 and abs(xy[1]) < 2.0,
          f"marked at ({xy[0]:.1f}, {xy[1]:.1f})")

print("\n" + ("ALL CHECKS PASSED" if not fails
              else f"{len(fails)} CHECK(S) FAILED: " + ", ".join(fails)))
sys.exit(1 if fails else 0)
