#! /usr/bin/env python3

"""
Utility script to compare two CSV files of roulette amplitudes
(regression test baselines).

The roulette amplitudes are written with full floating-point
precision, so a byte-exact comparison only passes on the very build
that generated the baseline: different compilers (gcc, clang, MSVC)
round the same computation differently in the last ulp - FMA
contraction, vectorisation order, and libm implementations all
contribute (see issues #185 and #262).  A tolerance makes the
comparison portable while still catching real regressions, which are
orders of magnitude larger.

A numeric cell pair matches if

    |a - b| <= tolerance * S_row

where S_row is the largest amplitude magnitude in the baseline row -
the physical scale the system's amplitudes live on.  Sizing the
bound on that scale carries both requirements at once:

+ The ill-conditioned high-order amplitudes pass.  The last terms
  of a truncated roulette series are residuals of catastrophic
  cancellation of much larger terms, so their low digits - and,
  near zero, even their sign - are compiler-dependent noise (e.g.
  0.0 vs 1.42e-14 = 2^-46, or a sign flip of that same value on
  clang; issue #262).  Observed cross-platform deviations are
  ~2.4e-16 of the row scale, four orders below the default
  tolerance.

+ A relative criterion cannot do this: 0.0 vs 1.42e-14 is
  relatively infinite at any tolerance.  Nor does adding a relative
  clause alongside this one buy anything - an OR of clauses can
  only loosen a criterion, and with a relative tolerance tighter
  than the row-scaled one, the relative clause is subsumed
  entirely (review of the first version, issue #262).

+ Real regressions fail by orders of magnitude: a dominant
  amplitude changed by 0.01% of the row scale deviates by 1e-4,
  eight orders above the tolerance.

Non-numeric cells (e.g. the filename column) and the header must
match exactly.  The exit status is 0 on success and 1 on failure.

Implementation notes (pandas is a runtime dependency of CosmoSim,
so it is available everywhere this script runs):

+ The files are read as strings (dtype=str, keep_default_na=False):
  empty cells stay "" and non-numeric columns stay text, and both
  are compared exactly - pandas' NA handling would turn empty cells
  into NaN, and NaN != NaN would create phantom mismatches.
+ Numeric cells are converted with Python's float() (cell-wise via
  np.frompyfunc), which is exact to the last bit - pandas' fast C
  parsers round differently in the last ulp, which would create
  phantom deviations in a comparator for full-precision values.
+ NaN propagation does the cell-type dispatch: for a text cell the
  deviation is NaN, NaN <= anything is False, so the tolerance
  clause rejects it and the exact string comparison decides - and a
  cell that is numeric in only one of the two files is compared as
  text.
"""

import argparse
import sys

import numpy as np
import pandas as pd


def _float_or_nan(cell):
    try:
        return float(cell)
    except ValueError:
        return np.nan


def to_floats(frame):
    """Each cell as a Python float, NaN where it is not numeric.
    np.frompyfunc applies Python's float() per cell - exact to the
    last bit, unlike pandas' fast C parsers."""
    convert = np.frompyfunc(_float_or_nan, 1, 1)
    return frame.apply(convert).astype(float)


def main():
    ap = argparse.ArgumentParser(
        description="Compare two CSV files, matching numeric cells"
                    " within a tolerance scaled by each row's"
                    " largest amplitude.")
    ap.add_argument("baseline", help="reference CSV file")
    ap.add_argument("candidate", help="new CSV file under test")
    ap.add_argument("-t", "--tolerance", type=float, default=1e-12,
                    help="tolerance on numeric cells, as a fraction of"
                         " the baseline row's largest amplitude"
                         " (default 1e-12)")
    args = ap.parse_args()

    try:
        bl = pd.read_csv(args.baseline, dtype=str, keep_default_na=False)
        cd = pd.read_csv(args.candidate, dtype=str, keep_default_na=False)
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as e:
        print(f"Cannot parse the CSV files: {e}")
        return 1
    if list(bl.columns) != list(cd.columns):
        print(f"Columns differ: {list(bl.columns)} vs {list(cd.columns)}")
        return 1
    if len(bl) != len(cd):
        print(f"Row count differs: {len(bl)} vs {len(cd)}")
        return 1

    # The verdict: |a-b| <= tolerance * S_row for numeric cells (NaN
    # makes the clause reject text cells), the exact string
    # comparison for everything else.
    fa, ff = to_floats(bl), to_floats(cd)
    diff = (fa - ff).abs()
    scale = fa.abs().max(axis=1)  # the baseline row's amplitude scale
    ok = (diff.le(args.tolerance * scale, axis="index")
          | (bl == cd)).to_numpy()

    # Diagnostics: each mismatch reported with its row-scaled
    # deviation - the quantity the criterion judges it by.
    worst_scaled = diff.div(scale, axis=0)
    num = fa.notna() & ff.notna()

    all_ok = True
    for i, j in np.argwhere(~ok):
        a, b = bl.iat[i, j], cd.iat[i, j]
        detail = ""
        if num.iat[i, j]:
            detail = f" (row-scaled deviation {worst_scaled.iat[i, j]})"
        print(f"Row {i+1} column {j+1}: {a!r} vs {b!r}{detail}")
        all_ok = False

    def worst(frame):
        m = frame.max().max()
        return 0.0 if pd.isna(m) else float(m)

    print(f"{args.baseline} vs {args.candidate}: "
          f"worst row-scaled deviation {worst(worst_scaled):.3e} "
          f"(tolerance {args.tolerance:.1e}) - "
          + ("match." if all_ok else "MISMATCH."))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
