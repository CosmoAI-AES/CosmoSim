#! /usr/bin/env python3
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>

"""
Utility script to compare images against a relative bound.

The script compares a test image set against a baseline image set,
with a third, reference set providing the baseline's own error.  Let
E be the relnorm (the Euclidean distance per pixel, as reported by
compare.py) of each test image against the baseline, and T the
relnorm of the baseline against the reference.  The comparison fails
if

    E > max(factor * T, floor)

on any image.  This is the criterion shared by the resim-centred,
roulette-vs-raytrace, and sampled-vs-roulette validation tests
(masked to the convergence ring in the first two): the truncation
error T varies by orders of magnitude across a dataset, so no single
absolute bound is meaningful; the floor catches gross errors (blank
images, shifted frames) where T is negligible.

Usage:  boundcompare.py [--factor F] [--floor F] [--diff DIR]
                        TESTDIR BASELINEDIR REFERENCEDIR

Prints the per-image E, T, bound, and E/T, writes the test-vs-
baseline difference images to --diff, and exits 1 if any image
exceeds the bound or is missing from any of the three sets.
"""

import cv2 as cv
import numpy as np
import os, sys, argparse

def relnorm(im1, im2):
    """Relative norm as in compare.py: the Euclidean distance of the
    two images divided by the pixel count (colour images)."""
    d = im1 - im2
    return float(cv.norm(d)) / d.size

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
          prog = 'CosmoSim boundcompare',
          description = 'Compare images against the bound max(factor*T, floor)',
          epilog = '')
    parser.add_argument('--factor', default=2.0, type=float,
            help="The bound is max(factor*T, floor)")
    parser.add_argument('--floor', default=0.025, type=float,
            help="The bound is max(factor*T, floor)")
    parser.add_argument("-d", '--diff', required=False,
            help="Directory for the test-vs-baseline difference images")
    parser.add_argument('testdir',
            help="The test images (the E error)")
    parser.add_argument('basedir',
            help="The baseline images (compared against both others)")
    parser.add_argument('refdir',
            help="The reference images (the T error)")
    args = parser.parse_args()
    factor, floor = args.factor, args.floor

    dirs = (args.testdir, args.basedir, args.refdir)
    names = sorted(os.listdir(args.basedir))
    print(f"{'image':14s} {'E':>9s} {'T':>9s} {'bound':>9s} {'E/T':>6s}")
    bad, missing = [], []
    for fn in names:
        if not all(os.path.isfile(os.path.join(d, fn)) for d in dirs):
            print(f"{fn:14s} MISSING")
            missing.append(fn)
            continue
        test = cv.imread(os.path.join(args.testdir, fn)).astype(np.float64)
        base = cv.imread(os.path.join(args.basedir, fn)).astype(np.float64)
        ref = cv.imread(os.path.join(args.refdir, fn)).astype(np.float64)
        E = relnorm(test, base)
        T = relnorm(base, ref)
        bound = max(factor * T, floor)
        print(f"{fn:14s} {E:9.2e} {T:9.2e} {bound:9.2e} "
              + (f"{E/T:6.2f}" if T > 0 else "    -"))
        if args.diff:
            cv.imwrite(os.path.join(args.diff, fn), (test - base + 256) / 2)
        if E > bound:
            bad.append(fn)
    print("")
    if missing:
        print("Missing images:", missing)
    if bad:
        print(f"Bound max({factor:g}*T, {floor:g}) exceeded for:", bad)
    if missing or bad:
        sys.exit(1)
    print("All images satisfy E <= max("
          + f"{factor:g}*T, {floor:g}) [{len(names)} compared].")
