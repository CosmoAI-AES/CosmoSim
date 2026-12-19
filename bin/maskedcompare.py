#! /usr/bin/env python3
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Masked comparison of a candidate image set against exact raytracing,
# inside the convergence ring of the roulette series.
#
# The roulette series around the reference point converges within the
# distance to the nearest lens singularity, R (the convergence ring);
# outside the ring the truncated series produces artefacts by
# construction.  The comparison is therefore masked to the interior of
# the ring, and the ring is drawn on the difference images.
#
# Criterion (as in Validation/resim-centred):  the test fails if
#
#     E  >  max(FACTOR * T, FLOOR)
#
# where E is the masked error of the candidate images and T the masked
# error of the reference images (the series' own truncation error),
# both measured against the same raytrace baseline - the norm of the
# difference divided by the pixel count inside the ring.  The floor
# catches gross errors on weakly lensed systems where T is negligible.
# With --no-verdict the table (and any violations) are informational
# only, for exploratory use where a coarse series is expected to
# exceed the bound.
#
# Frame conventions.  Planar coordinates map to pixels as
# (col,row) = (w/2 + x, h/2 - y).  With --centred the candidate images
# are centred on the centre of light c1, and the baseline and reference
# images are shifted by -c1 (read from the amplitude CSV) to match.
# The shift is applied in memory only - the input files are never
# modified; instead a colour-preserving copy of each shifted baseline
# image is written to the centred directory (default:
# <raytrace>-centred, option --centred-dir) for inspection and for
# the montages, which show the centred frame.  Without --centred all
# images share the default frame, centred on the planar origin, and
# the centre of light in the CSV is zero.
#
# The convergence ring is centred on the series' reference point:  the
# apparent position nu (mode xi), or the centre of light c1 (mode noxi),
# matching the --xireference / --no-xireference modes of the simulator.

import argparse
import math
import os
import sys

import cv2 as cv
import numpy as np
import pandas as pd


def read_csvs(paths):
    return pd.concat([pd.read_csv(p) for p in paths])


def lenses_of(row):
    """Lens positions: plain lenses sit at the origin, clusters carry
    the member positions in the cluster string."""
    if isinstance(row.get("cluster"), str):
        return [(float(p.split("/")[1]), float(p.split("/")[2]))
                for p in row["cluster"].split(";")]
    return [(0.0, 0.0)]


def main():
    ap = argparse.ArgumentParser(
            prog="CosmoSim maskedcompare",
            description="Masked (convergence-ring) comparison of image "
                        "sets against a raytrace baseline.")
    ap.add_argument("raytrace",
                    help="baseline directory: exact raytraced images")
    ap.add_argument("candidate",
                    help="candidate directory: images under test (E)")
    ap.add_argument("reference", nargs="?",
                    help="reference directory: images giving the series' "
                         "own truncation error (T), measured against the "
                         "same baseline; required unless --diff-only")
    ap.add_argument("--amps", required=True, metavar="CSV[,CSV...]",
                    help="exported roulette amplitudes, with centreX/"
                         "centreY and xiX/xiY per filename")
    ap.add_argument("--input", required=True, metavar="CSV[,CSV...]",
                    help="dataset CSVs (lens positions / cluster strings)")
    ap.add_argument("--mode", choices=("xi", "noxi"), default="xi",
                    help="reference mode of the series (default: xi)")
    ap.add_argument("--factor", type=float, default=2.0,
                    help="allowed inflation over T (default: 2.0)")
    ap.add_argument("--floor", type=float, default=0.025,
                    help="absolute bound when T is negligible "
                         "(default: 0.025)")
    ap.add_argument("--diff", metavar="DIR",
                    help="write difference images with the convergence "
                         "ring marked to DIR")
    ap.add_argument("--centred", action="store_true",
                    help="candidate images are centred on the centre of "
                         "light; shift the baseline and reference images "
                         "by -c1 in memory (the input files are not "
                         "modified; colour copies of the shifted "
                         "baselines go to --centred-dir)")
    ap.add_argument("--centred-dir", metavar="DIR",
                    help="directory for the colour copies of the -c1 "
                         "shifted baseline images with --centred "
                         "(default: <raytrace>-centred)")
    ap.add_argument("--profile", default="0.5,0.6,0.7,0.8,0.9,1.0",
                    help="radial error profile radii as fractions of R "
                         "(default: 0.5,0.6,0.7,0.8,0.9,1.0)")
    ap.add_argument("--diff-only", action="store_true",
                    help="only write the ring-marked difference images; "
                         "no comparison and no verdict")
    ap.add_argument("--no-verdict", action="store_true",
                    help="report the table and any bound violations as "
                         "information, without a pass/fail verdict "
                         "(for exploratory use; missing images still "
                         "give a non-zero exit)")
    args = ap.parse_args()

    if args.diff_only and not args.diff:
        ap.error("--diff-only requires --diff.")
    if not args.diff_only and args.reference is None:
        ap.error("a reference directory is required unless --diff-only.")

    amps = read_csvs(args.amps.split(",")).set_index("filename")
    inp = read_csvs(args.input.split(",")).set_index("filename")
    fracs = [float(f) for f in args.profile.split(",")]
    centreddir = None
    if args.centred:
        centreddir = (args.centred_dir if args.centred_dir
                      else args.raytrace + "-centred")
        os.makedirs(centreddir, exist_ok=True)

    print(f"Masked comparison: candidate {args.candidate} vs baseline "
          f"{args.raytrace},")
    if args.diff_only:
        print("difference images only (--diff-only); no verdict.")
    else:
        print(f"reference (series' own truncation error) {args.reference} "
              "vs the same baseline.")
        print(f"Criterion: fail if E > max({args.factor:g}*T, "
              f"{args.floor:g}); errors are norms over the pixel count "
              "inside the ring.")
    print(f"Reference mode: {args.mode}.")
    print("")

    bad = []
    missing = []
    degenerate = []
    if not args.diff_only:
        print(f"{'image':14s} {'R':>6s} {'E':>9s} {'T':>10s} "
              f"{'bound':>8s} | "
              + " ".join(f"r<{f:g}R" for f in fracs))
    for fn in sorted(amps.index):
        a = amps.loc[fn]
        # centre of light c1 (absolute planar) and apparent position nu
        C = np.array([float(a["centreX"]), float(a["centreY"])])
        nu = C + np.array([float(a["xiX"]), float(a["xiY"])])
        if fn not in inp.index:
            print(f"{fn:14s} MISSING FROM INPUT CSV")
            missing.append(fn)
            continue
        lenses = lenses_of(inp.loc[fn])

        # convergence ring: centre and radius depend on the reference mode
        if args.mode == "xi":
            ref = np.array([float(a["xiX"]), float(a["xiY"])])   # nu - c1
            anchor = nu
        else:
            ref = np.array([0.0, 0.0])                           # c1
            anchor = C
        R = min(math.hypot(lx - anchor[0], ly - anchor[1])
                for lx, ly in lenses)

        ray = cv.imread(os.path.join(args.raytrace, fn), cv.IMREAD_GRAYSCALE)
        cand = cv.imread(os.path.join(args.candidate, fn),
                         cv.IMREAD_GRAYSCALE)
        one = None
        if args.reference is not None:
            one = cv.imread(os.path.join(args.reference, fn),
                            cv.IMREAD_GRAYSCALE)
        if ray is None or cand is None or \
                (one is None and not args.diff_only):
            print(f"{fn:14s} MISSING")
            missing.append(fn)
            continue
        ray = ray.astype(np.float64)
        cand = cand.astype(np.float64)
        if one is not None:
            one = one.astype(np.float64)
        h, w = ray.shape

        # centred images: shift the baseline and reference frames by
        # -c1, in memory - the input files are never modified.  A
        # colour copy of the shifted baseline is written to the
        # centred directory for inspection and the montages.
        if args.centred:
            M = np.float32([[1, 0, -C[0]], [0, 1, C[1]]])
            ray = cv.warpAffine(ray, M, (w, h))
            if one is not None:
                one = cv.warpAffine(one, M, (w, h))
            base = cv.imread(os.path.join(args.raytrace, fn),
                             cv.IMREAD_COLOR)
            cv.imwrite(os.path.join(centreddir, fn),
                       cv.warpAffine(base, M, (w, h)))

        d = ray - cand                    # candidate vs exact
        ys, xs = np.mgrid[:h, :w]
        # ring centre: the reference point in the image frame
        px = ref if args.centred else C + ref
        cx, cy = w / 2 + px[0], h / 2 - px[1]
        rr = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2)

        # difference image with the convergence ring marked
        if args.diff:
            dif = np.clip((d + 255.0) / 2.0, 0, 255).astype(np.uint8)
            cv.circle(dif, (int(round(cx)), int(round(cy))),
                      int(round(R)), 255, 1)
            cv.imwrite(os.path.join(args.diff, fn), dif)

        if args.diff_only:
            continue

        m = rr < R
        n = int(m.sum())
        if n == 0:
            print(f"{fn:14s} DEGENERATE (empty convergence ring)")
            degenerate.append(fn)
            continue

        d1 = ray - one                     # reference vs exact
        E = float(np.linalg.norm(d[m])) / n
        T = float(np.linalg.norm(d1[m])) / n
        bound = max(args.factor * T, args.floor)
        prof = []
        for f in fracs:
            mf = rr < f * R
            prof.append(float(np.linalg.norm(d[mf])) / max(int(mf.sum()), 1))
        print(f"{fn:14s} {R:6.1f} {E:9.2e} {T:10.2e} {bound:8.2e} | "
              + " ".join(f"{v:6.1e}" for v in prof))
        if E > bound:
            bad.append(fn)

    print("")
    if args.diff_only:
        if missing:
            print("MISSING images:", missing)
            return 1
        print(f"Ring-marked difference images written to {args.diff}/ "
              f"(candidate {args.candidate} vs baseline {args.raytrace}).")
        return 0
    if missing:
        print("MISSING images:", missing)
        return 1
    if degenerate:
        print("Degenerate systems (empty convergence ring, excluded):",
              ", ".join(degenerate))
    if args.no_verdict:
        if bad:
            print(f"Bound violations (informational, --no-verdict; "
                  f"criterion max({args.factor:g}*T, {args.floor:g})):", bad)
        else:
            print("No bound violations (informational, --no-verdict).")
        return 0
    if bad:
        print(f"TEST FAILED: masked error exceeds "
              f"max({args.factor:g}*T, {args.floor:g}) for:", bad)
        return 1
    print(f"TEST SUCCEEDED: {args.candidate} matches {args.raytrace} "
          "inside the convergence ring to within "
          f"{args.factor:g} times the reference truncation error "
          f"(floor {args.floor:g}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
