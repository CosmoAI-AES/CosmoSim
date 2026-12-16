#! /usr/bin/env python3
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Provenance script for the centred dataset (dataset-centred.csv).
#
# The dataset systems are centred:  the lens is placed off-origin and
# the source position is chosen as
#
#     eta = - grad psi_lens(0)
#
# so that the origin - the centre of the image - is a solution of the
# lens equation, i.e. the primary image of the source and hence the
# roulette reference point (nu) coincides with the image centre.  The
# lens positions are chosen with |lens| > Einstein radius, which makes
# the fix-point iteration in Lens::getXi() converge to this image.
#
# This script re-derives eta for every row of the dataset and verifies
# (1) that the source position in the CSV matches the construction,
# and (2) that getXi() converges to the origin (|nu| < 0.02, the
# fix-point threshold in Lens::getXi()).
#
# Usage (from the repository root):
#     PYTHONPATH=src python3 Validation/generate-centred.py
# (or with the venv interpreter if the extension module is not
# installed system-wide).

import os
import sys
import math
import numpy as np
import pandas as pd

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, "src"))
from CosmoSim import CosmoSimPy as cs     # noqa: E402

AMPLITUDE_FILES = {
    "SIS": "sis50.txt",
    "PointMass": "pm50.txt",
    "SIE": "sie10.txt",
}

KEEP = []   # keep member lenses alive; ClusterLens stores raw pointers


def make_member(kind, R, ratio, orient):
    if kind == "SIS":
        m = cs.SIS(); m.setEinsteinR(R)
    elif kind == "PointMass":
        m = cs.PointMass(); m.setEinsteinR(R)
    elif kind == "SIE":
        m = cs.SIE(); m.setEinsteinR(R); m.setRatio(ratio)
        m.setOrientation(orient)
    else:
        raise RuntimeError(f"Unknown lens kind: {kind}")
    fn = os.path.join(root, "src", "CosmoSim", AMPLITUDE_FILES[kind])
    m.setFile(fn)
    KEEP.append(m)
    return m


def make_point(x, y):
    pt = cs.Point()
    np.asarray(pt)[:] = [x, y]
    return pt


def main():
    dataset = os.path.join(root, "Validation", "dataset-centred.csv")
    df = pd.read_csv(dataset)
    bad = 0
    print(f"{'name':8s} {'eta (csv)':>22s} {'eta (derived)':>22s} "
          f"{'|eta diff|':>10s} {'|nu|':>8s}")
    for _, row in df.iterrows():
        spec = str(row["cluster"]).split("/")
        kind = spec[0]
        lx, ly = float(spec[1]), float(spec[2])
        R = float(spec[3])
        ratio = float(spec[4]) if len(spec) > 4 else 1.0
        orient = float(spec[5]) if len(spec) > 5 else 0.0
        m = make_member(kind, R, ratio, orient)
        cl = cs.ClusterLens()
        cl.addLens(m, lx, ly)
        ex = -cl.psiXvalue(0.0, 0.0)
        ey = -cl.psiYvalue(0.0, 0.0)
        nu = np.asarray(cl.getXi(make_point(float(row["x"]), float(row["y"]))))
        deta = math.hypot(float(row["x"]) - ex, float(row["y"]) - ey)
        dnu = float(np.linalg.norm(nu))
        ok = deta < 1e-3 and dnu < 0.02
        if not ok:
            bad += 1
        print(f"{row['index']:8s} ({row['x']:9.4f},{row['y']:9.4f}) "
              f"({ex:9.4f},{ey:9.4f}) {deta:10.2e} {dnu:8.2e}"
              + ("" if ok else "  FAILED"))
    if bad:
        print(f"\n{bad} rows failed the verification.")
        sys.exit(1)
    print("\nAll rows verified: the image centre is the reference point.")


if __name__ == "__main__":
    main()
