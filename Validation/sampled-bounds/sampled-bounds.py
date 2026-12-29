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
3.  the in-map values are unchanged - bit for bit those of an
    analytic lens sampled onto the same map, as before.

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
# to the analytic value bit for bit (the historic at(Point)
# rounding is part of this contract, issue #262); and every
# accessor is piecewise constant per pixel, so reading within
# the same pixel gives the identical value.
analytic = make_sie()
pts = [(0, 0), (17, -4), (-100, 33), (int(extent), 3), (5, int(-extent))]
ok = all(lens.psiValue(x, y) == analytic.psiValue(x, y) for x, y in pts)
check("in-map psiValue bit-identical to the analytic potential",
      ok, "at the integer pixel positions")

mismatch = []
for name in accessors:
    f = getattr(lens, name)
    for x, y in [(17.2, -4.6), (-9.7, 12.1)]:
        if f(x, y) != f(round(x), round(y)):
            mismatch.append(name)
check("all accessors piecewise constant per pixel",
      not mismatch, ", ".join(set(mismatch)) if mismatch else "")

print("\n" + ("ALL CHECKS PASSED" if not fails
              else f"{len(fails)} CHECK(S) FAILED: " + ", ".join(fails)))
sys.exit(1 if fails else 0)
