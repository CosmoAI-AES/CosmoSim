"""Validation of the sampled-lens bounds check (issue #304).

The SampledLens evaluation methods - psiValue() and the five
derivative accessors - read the tabulated maps with Mat::at(),
which is unchecked: an evaluation outside the sampled map was
undefined behaviour (observed: segfault), not an error.  The
criticalXi() ray search was the one caller bounded explicitly
(commit 45d3ddce); the exposure remained for every other caller,
in particular Python API users evaluating sampled lenses
off-map.

The accessors now convert the position to its (row, col) pixel
through one shared helper that throws std::out_of_range when the
pixel lies outside the map.  This test pins the contract:

1.  every accessor raises for a position far outside the map,
    with a message naming the position and the map extent;
2.  the boundary is exact: the last valid pixel - the extent
    itself, whose rounding the one-pixel margin of
    psiSampleExtent() accounts for - evaluates without error on
    every accessor, while half a pixel beyond it raises;
3.  the in-map values are unchanged at the pixel positions - bit
    for bit those of an analytic lens sampled onto the same map,
    as before (the bilinear read is exact at pixels, so the
    historic at(Point) contract of issue #262 survives the
    sub-pixel addressing campaign, December 2026); within a
    pixel the read is the continuous, edge-replicating bilinear
    blend of the four surrounding pixels, pinned by the checks
    that the cell centre is the mean of its four pixels, that
    the read is continuous across the cell boundaries (the old
    nearest-pixel contract jumped at every half-integer), and
    that the blend is convex - within its pixels' range, and at
    the map edge reading back the replicated edge pixel rather
    than extrapolating.

Run through the validation driver, which sets up the Python
environment (repository root, PYTHONPATH, interpreter) via
bin/env.sh:

    sh test.sh
"""
import math
import sys
import numpy as np

from CosmoSim import CosmoSimPy as cs

fails = []


def check(name, ok, detail=""):
    print(f"[{'OK ' if ok else 'FAIL'}] {name}{(': ' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


def make_sie():
    lens = cs.SIE()
    lens.setEinsteinR(20.0)
    lens.setRatio(0.7)
    lens.setOrientation(25.0)
    return lens


lens = cs.SampledPsiFunctionLens(make_sie(), 512)
extent = lens.psiSampleExtent()
print(f"[info] sampled map extent: +/-{extent}")

accessors = ["psiValue", "psiXvalue", "psiYvalue",
             "psiXXvalue", "psiXYvalue", "psiYYvalue"]

# --------------------------------------------- off-map: must raise --
for name in accessors:
    try:
        getattr(lens, name)(300.0, -300.0)
        check(f"{name} raises off-map", False, "no exception")
    except Exception as e:
        msg = str(e)
        ok = "outside the sampled map" in msg
        check(f"{name} raises off-map", ok,
              f"{type(e).__name__}: {msg[:60]}")

# ------------------------------------------------- exact boundary --
# The extent itself is the last valid pixel (the one-pixel margin
# of psiSampleExtent() accounts for the rounding); half a pixel
# beyond it rounds out of the map.
last_ok, first_out = extent, extent + 0.5
for name in accessors:
    try:
        getattr(lens, name)(last_ok, 0.0)
        check(f"{name} evaluates at the extent", True)
    except Exception as e:
        check(f"{name} evaluates at the extent", False, str(e)[:60])
    try:
        getattr(lens, name)(first_out, 0.0)
        check(f"{name} raises just outside", False, "no exception")
    except Exception as e:
        check(f"{name} raises just outside",
              "outside the sampled map" in str(e), type(e).__name__)

# ------------------------------------------- in-map values unchanged --
# The map holds the analytic potential at the integer pixel
# positions, so at those positions the sampled read must be equal
# to the analytic value bit for bit - the bilinear read is exact
# at pixels (the fractional weights vanish), which is how the
# historic at(Point) contract of issue #262 survives the
# sub-pixel addressing campaign.  Within a pixel the read is the
# bilinear blend of the four surrounding pixels; the checks below
# pin that contract: the blend itself (the cell centre), its
# continuity across the cell boundaries (the old nearest-pixel
# contract jumped at every half-integer), and its convexity -
# no value outside the pixels' range, and at the map edge the
# replicated edge pixel, not an extrapolation.
analytic = make_sie()
pts = [(0, 0), (17, -4), (-100, 33), (int(extent), 3), (5, int(-extent))]
ok = all(lens.psiValue(x, y) == analytic.psiValue(x, y) for x, y in pts)
check("in-map psiValue bit-identical to the analytic potential",
      ok, "at the integer pixel positions")


def close(a, b, tol=1e-9):
    """Equality within a tolerance scaled to the values' magnitude
    (the blend reproduces a pixel to a few ulps, not bitwise)."""
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def neighbourhood(f, x, y):
    """The four surrounding integer reads of the fractional point
    (the pixels' centres are the integer positions)."""
    i0, i1 = math.floor(x), math.floor(x) + 1
    j0, j1 = math.floor(y), math.floor(y) + 1
    return [f(i, j) for i in (i0, i1) for j in (j0, j1)]


# The blend itself: at a cell centre every weight is a half, so
# the read is the mean of the four pixels - the one blend value
# a nearest-pixel read cannot reproduce.
mismatch = []
for name in accessors:
    f = getattr(lens, name)
    for x, y in [(17.5, -4.5), (-9.5, 12.5), (100.5, 33.5)]:
        if not close(f(x, y), sum(neighbourhood(f, x, y)) / 4.0):
            mismatch.append(name)
check("all accessors bilinear: cell centre is the mean of its pixels",
      not mismatch, ", ".join(set(mismatch)) if mismatch else "")

# Continuity: the read straddling a cell boundary agrees - the
# old contract jumped by a pixel step at every half-integer.
mismatch, eps = [], 1e-9
for name in accessors:
    f = getattr(lens, name)
    for x, y in [(17.5, -4.6), (-9.5, 12.1), (100.5, 33.2)]:
        if not close(f(x - eps, y), f(x + eps, y)):
            mismatch.append(name)
    for x, y in [(17.2, -4.5), (-9.7, 12.5), (100.3, 33.5)]:
        if not close(f(x, y - eps), f(x, y + eps)):
            mismatch.append(name)
check("all accessors continuous across cell boundaries",
      not mismatch, ", ".join(set(mismatch)) if mismatch else "")

# Convexity: a fractional read lies within the range of its four
# pixels, in the interior and in the outer half-pixel alike - no
# overshoot from the blend.
mismatch = []
for name in accessors:
    f = getattr(lens, name)
    for x, y in [(17.2, -4.6), (-9.7, 12.1),
                 (extent - 0.25, 0.5), (0.5, -(extent - 0.25))]:
        n = neighbourhood(f, x, y)
        if not (min(n) <= f(x, y) <= max(n)):
            mismatch.append(name)
check("all accessors convex within their pixels' range",
      not mismatch, ", ".join(set(mismatch)) if mismatch else "")

# Edge replication: between the extent and the point half a pixel
# beyond it (which the bounds check rounds out of the map) the
# blend's neighbour beyond the edge is the edge pixel itself, so
# the read reproduces the edge pixel - replication, not
# extrapolation, and the domain does not shrink.
mismatch = []
for name in accessors:
    f = getattr(lens, name)
    if not close(f(extent + 0.25, 0.0), f(int(extent), 0.0)):
        mismatch.append(name)
    if not close(f(0.0, -(extent + 0.25)), f(0.0, -int(extent))):
        mismatch.append(name)
check("edge replicates: the outer half-pixel reads the edge pixel",
      not mismatch, ", ".join(set(mismatch)) if mismatch else "")

print("\n" + ("ALL CHECKS PASSED" if not fails
              else f"{len(fails)} CHECK(S) FAILED: " + ", ".join(fails)))
sys.exit(1 if fails else 0)
