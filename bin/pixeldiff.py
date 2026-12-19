#! /usr/bin/env python3
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Pixel-wise comparison of two image sets with a tolerance for
# individual flipped pixels.  The test fails if any image has
# a pixel difference exceeding MAXDIFF grey levels, or differing
# pixels on more than MAXFRAC of the raster:
#
#     max |difference| <= MAXDIFF   and
#     (number of differing pixels) <= MAXFRAC * (pixel count)
#
# This is the criterion of Validation/resim:  the amplitudes are
# round-tripped through a CSV file with finite float precision, so
# a pixel whose source position lands exactly on a pixel boundary
# may flip, but the images should otherwise be identical - a small
# number of small, isolated differences is round-trip noise, while
# anything systematic fails the bound.  The per-image relative norm
# (as reported by compare.py) is printed for information.
#
# Difference images written with --diff show |difference| directly
# (black = identical pixels).

import argparse
import os
import sys

import cv2 as cv
import numpy as np


def main():
    ap = argparse.ArgumentParser(
            prog="CosmoSim pixeldiff",
            description="Pixel-wise comparison with a tolerance for "
                        "individual flipped pixels.")
    ap.add_argument("baseline",
                    help="baseline directory: original images")
    ap.add_argument("test",
                    help="test directory: images under test")
    ap.add_argument("--maxdiff", type=int, default=16,
                    help="maximum grey-level difference on any pixel "
                         "(default: 16)")
    ap.add_argument("--maxfrac", type=float, default=1e-4,
                    help="maximum fraction of pixels that may differ "
                         "(default: 1e-4)")
    ap.add_argument("--diff", metavar="DIR",
                    help="write difference images to DIR")
    args = ap.parse_args()

    names = sorted(os.listdir(args.baseline))
    if not names:
        print(f"No images found in {args.baseline}.")
        return 1

    print(f"Pixel-wise comparison: {args.test} vs {args.baseline}.")
    print(f"Criterion: fail if max |diff| > {args.maxdiff} or "
          f"differing pixels > {args.maxfrac:.2%} of the raster.")
    print("")
    print(f"{'image':14s} {'pixels differing':>16s} "
          f"{'max |diff|':>10s} {'rel. norm':>10s}")

    bad = []
    for fn in names:
        a = cv.imread(os.path.join(args.baseline, fn), cv.IMREAD_GRAYSCALE)
        b = cv.imread(os.path.join(args.test, fn), cv.IMREAD_GRAYSCALE)
        if a is None or b is None or a.shape != b.shape:
            print(f"{fn:14s} MISSING OR INCOMPATIBLE")
            bad.append((fn, "missing or incompatible"))
            continue
        d = np.abs(a.astype(int) - b.astype(int))
        n = int((d > 0).sum())
        mx = int(d.max()) if n else 0
        nrm = float(np.linalg.norm(d)) / d.size
        print(f"{fn:14s} {n:16d} {mx:10d} {nrm:10.2e}")
        if args.diff:
            cv.imwrite(os.path.join(args.diff, fn),
                       d.astype(np.uint8))
        if mx > args.maxdiff or n > args.maxfrac * d.size:
            bad.append((fn, f"max |diff| {mx}, {n} differing pixels"))

    print("")
    if bad:
        print("TEST FAILED: differences exceed the pixel tolerance:", bad)
        return 1
    print("TEST SUCCEEDED: the image sets agree within the pixel "
          "tolerance "
          f"(max |diff| <= {args.maxdiff}, differing pixels "
          f"<= {args.maxfrac:.2%}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
