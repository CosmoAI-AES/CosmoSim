#! /usr/bin/env python3

"""
Utility script to compare two CSV files of roulette amplitudes
(regression test baselines) with a relative tolerance.

The roulette amplitudes are written with full floating-point
precision, so a byte-exact comparison only passes on the very build
that generated the baseline: different compilers (gcc, clang, MSVC)
round the same computation differently in the last ulp - FMA
contraction, vectorisation order, and libm implementations all
contribute (see issue #185).  A relative tolerance makes the
comparison portable while still catching real regressions, which are
orders of magnitude larger.

A cell pair matches if the values are equal, or if

    |a - b| <= tolerance * max( |a|, |b| ) .

Non-numeric cells (e.g. the filename column) and the header must
match exactly.  The exit status is 0 on success and 1 on failure.
"""

import argparse
import csv
import sys


def cellsMatch(a, b, tol):
    """Do two CSV cells match?  Numeric values with relative
    tolerance, anything else exactly."""
    try:
        fa, fb = float(a), float(b)
    except ValueError:
        return a == b, None
    if fa == fb:  # exact, incl. 0.0 == -0.0
        return True, 0.0
    dev = abs(fa - fb) / max(abs(fa), abs(fb))
    return dev <= tol, dev


def main():
    ap = argparse.ArgumentParser(
        description="Compare two CSV files with a relative tolerance"
                    " on numeric cells.")
    ap.add_argument("baseline", help="reference CSV file")
    ap.add_argument("candidate", help="new CSV file under test")
    ap.add_argument("-t", "--tolerance", type=float, default=1e-12,
                    help="relative tolerance on numeric cells"
                         " (default 1e-12)")
    args = ap.parse_args()

    with open(args.baseline, newline="") as f1, \
            open(args.candidate, newline="") as f2:
        rows1 = list(csv.reader(f1))
        rows2 = list(csv.reader(f2))

    ok = True
    worst = 0.0
    if len(rows1) != len(rows2):
        print(f"Row count differs: {len(rows1)} vs {len(rows2)}")
        return 1
    for i, (r1, r2) in enumerate(zip(rows1, rows2)):
        if len(r1) != len(r2):
            print(f"Row {i+1}: column count differs"
                  f" ({len(r1)} vs {len(r2)})")
            ok = False
            continue
        for j, (c1, c2) in enumerate(zip(r1, r2)):
            match, dev = cellsMatch(c1, c2, args.tolerance)
            if dev is not None and dev > worst:
                worst = dev
            if not match:
                print(f"Row {i+1} column {j+1}:"
                      f" {c1!r} vs {c2!r}"
                      f" (relative deviation {dev})")
                ok = False

    print(f"{args.baseline} vs {args.candidate}: "
          f"worst relative deviation {worst:.3e} "
          f"(tolerance {args.tolerance:.1e}) - "
          + ("match." if ok else "MISMATCH."))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
