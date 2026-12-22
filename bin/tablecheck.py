#!/usr/bin/env python3
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>

"""!
@brief Compare table-mode Amplitudes against symbolic Amplitudes.

The term-table format (fastsie --tables) and the expression format
are two renderings of the same generated data.  This script loads
the same-order amplitude data in both formats through the compiled
CosmoSimPy bindings and evaluates alpha and beta at random sample
points in the domain where the SIE amplitudes are smooth, reporting
the worst relative difference per (m, s).

This is the equivalence filter of the table-format audit trail:
both files come from the same generator run, so any difference
beyond double rounding (about 1e-14 relative) means the C++ table
evaluator does not faithfully reproduce the compiled expressions.

Usage:
    python bin/tablecheck.py <file.txt> <file.tbl> [npoints]
"""

import random
import sys
import time

sys.path.insert(0, "src")
from CosmoSim.CosmoSimPy import Amplitudes


def samplepoints(npoints, seed=20261222):
    """Random sample points in the smooth domain (cf. ampcompare)."""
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

    overall = max(worst.values()) if worst else 0.0
    for (m, s), w in sorted(worst.items()):
        flag = "  <-- check" if w > 1e-12 else ""
        print(f"({m:2d},{s:2d}): worst rel diff {w:.3e}{flag}")
    print(f"OVERALL worst relative difference: {overall:.3e}")
    sys.exit(0 if overall <= 1e-12 else 1)


if __name__ == "__main__":
    main()
