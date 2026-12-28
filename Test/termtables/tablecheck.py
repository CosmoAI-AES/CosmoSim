#!/usr/bin/env python3
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>

"""!
@brief Compare table-mode Amplitudes against symbolic Amplitudes.

The term-table format (sietables) and the expression format
are two renderings of the same generated data.  This script loads
the same-order amplitude data in both formats through the compiled
CosmoSimPy bindings and evaluates alpha and beta at random sample
points in the domain where the SIE amplitudes are smooth, reporting
the worst relative difference per (m, s).

This is the equivalence filter of the table-format audit trail:
both files come from the same generator run, so any difference
beyond double rounding means the C++ table evaluator does not
faithfully reproduce the compiled expressions.  The rounding floor
is order-dependent: the potential-derivative sums cancel more and
more at higher orders (at m=15, terms of ~1e24 cancel down to ~1e5),
so both double paths carry relative noise growing from ~1e-16
(low orders) to ~1e-8 (m=15).  The verdict threshold (1e-5) sits far
above that noise floor and far below the O(1)-and-up deviations a
real evaluator defect would cause; per-key values well above the
trend still merit a closer look (hence the per-key markers).

Usage:
    python bin/tablecheck.py <file.txt> <file.tbl> [npoints]
"""

import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from CosmoSim.CosmoSimPy import Amplitudes


def samplepoints(npoints, seed=20261222):
    """Random sample points in the smooth domain (as the retired
    ampcompare used)."""
    rng = random.Random(seed)
    return [(rng.uniform(0.1, 1.5), rng.uniform(0.1, 1.5),
             rng.uniform(0.5, 2.0), rng.uniform(0.25, 0.85),
             rng.uniform(0.1, 1.4)) for _ in range(npoints)]


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    fn1, fn2 = sys.argv[1], sys.argv[2]
    npoints = int(sys.argv[3]) if len(sys.argv) > 3 else 20

    t0 = time.perf_counter()
    sym = Amplitudes(fn1)
    t1 = time.perf_counter()
    tab = Amplitudes(fn2)
    t2 = time.perf_counter()
    print(f"load expression file: {t1-t0:8.2f} s")
    print(f"load table file:      {t2-t1:8.4f} s")
    print(f"maxorder: expression {sym.getMaxOrder()}, "
          f"tables {tab.getMaxOrder()}")
    if sym.getMaxOrder() != tab.getMaxOrder():
        print("MAX ORDER MISMATCH")
        sys.exit(1)

    pts = samplepoints(npoints)
    worst = {}
    mismatch = []
    for m in range(0, sym.getMaxOrder() + 1):
        for s in range((m + 1) % 2, m + 2, 2):
            if sym.isDefined(m, s) != tab.isDefined(m, s):
                mismatch.append((m, s))
                continue
            if not sym.isDefined(m, s):
                continue
            w = 0.0
            for (x, y, g, f, p) in pts:
                for symv, tabv in (
                        (sym.alpha(x, y, m, s, g, f, p),
                         tab.alpha(x, y, m, s, g, f, p)),
                        (sym.beta(x, y, m, s, g, f, p),
                         tab.beta(x, y, m, s, g, f, p))):
                    scale = max(1.0, abs(symv), abs(tabv))
                    w = max(w, abs(symv - tabv) / scale)
            worst[(m, s)] = w
    if mismatch:
        print("DEFINED-SET MISMATCH at", sorted(mismatch))
        sys.exit(1)

    # The two paths evaluate the same data in double precision with
    # different term grouping, so the difference grows with order as
    # cancellation in the potential-derivative sums amplifies double
    # rounding.  Measured against 80-digit evaluations of the table
    # data (worst case, m=15): max inner psi term ~2.3e24 against an
    # amplitude ~7e5, i.e. cancellation by ~1e19; both paths carry
    # ~1e-8 relative noise there and each sits within it of the
    # high-precision value (the table path is consistently the closer
    # of the two).  A genuine evaluator error (wrong coefficient,
    # exponent, or gamma) changes values by orders of magnitude, not
    # by 1e-8, so 1e-5 separates noise from defect with a wide margin
    # on both sides.
    threshold = 1e-5
    overall = max(worst.values()) if worst else 0.0
    for (m, s), w in sorted(worst.items()):
        flag = "  <-- check" if w > 1e-12 else ""
        print(f"({m:2d},{s:2d}): worst rel diff {w:.3e}{flag}")
    print(f"OVERALL worst relative difference: {overall:.3e} "
          f"(threshold {threshold:.0e})")
    sys.exit(0 if overall <= threshold else 1)


if __name__ == "__main__":
    main()
