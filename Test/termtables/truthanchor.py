#!/usr/bin/env python3
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>

"""!
@brief Truth anchor for the term-table format (see #284, #283).

The equivalence filter (tablecheck.py) shows that the table-mode
C++ evaluation and the compiled expression evaluation agree to
within double rounding, but the difference grows with order.  This
script settles whether that growth is inherent cancellation noise
or an evaluator defect: it evaluates the worst sample points at
high precision directly from the exact rational table data and
measures how far each double evaluation sits from that truth.

Both paths carry the same data (the expression file's binary
floats and the tables' exact rationals hold identical dyadic
values), so the correct outcome is that both doubles sit within
double-rounding distance of the truth - with the relative noise
tracking the cancellation amplification (max |term| in the psi
sums / |amplitude|), which reaches ~1e19 at m=15.  A real defect
(wrong coefficient, exponent, or gamma) shows up as orders of
magnitude, not as 1e-8.

Usage:
    python truthanchor.py <expressions.txt> <tables.tbl> [m s]...

The optional (m, s) pairs select the amplitudes to anchor;
without them, all keys of the highest order in the files are
checked.  Note that loading the expression file dominates the
runtime (about 15 minutes for an order-15 file; the table side
loads in milliseconds).

@ingroup roulettes
"""

import random
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
import mpmath
from CosmoSim.CosmoSimPy import Amplitudes

DPS = 80
NPOINTS = 20
SEED = 20261222


def parse_tbl(fn):
    """Parse a term-table file; return (psi, amp, gamma)."""
    psi, amp, gamma = {}, {}, {}
    with open(fn) as fh:
        for line in fh:
            t = line.split()
            if not t or t[0].startswith("#"):
                continue
            if t[0] == "psi":
                i, j, nt = int(t[1]), int(t[2]), int(t[3])
                rows = []
                for _ in range(nt):
                    c, *e = fh.readline().split()
                    rows.append((Fraction(c), [int(v) for v in e]))
                psi[(i, j)] = rows
            elif t[0] == "amp":
                m, s, g, nt = int(t[1]), int(t[2]), Fraction(t[3]), int(t[4])
                gamma[(m, s)] = g
                rows = []
                for _ in range(nt):
                    cr, ci, i, j = fh.readline().split()
                    rows.append((int(cr), int(ci), int(i), int(j)))
                amp[(m, s)] = rows
    return psi, amp, gamma


def psi_hp(psi, i, j, x, y, g, f, p):
    """High-precision psi^(i,j); returns (value, max |term|)."""
    d = i + j
    x1 = mpmath.cos(p) * x + mpmath.sin(p) * y
    y1 = -mpmath.sin(p) * x + mpmath.cos(p) * y
    r = mpmath.sqrt(x * x + y * y)
    f1 = mpmath.sqrt(1 - f * f)
    r1 = mpmath.sqrt(x1 * x1 + f * f * y1 * y1)
    if d == 1:
        # Theorem 1, as the retired fastsie.symdiff() evaluated it;
        # not tabulated.
        A = mpmath.asinh((f1 / f) * x1 / r)
        B = mpmath.asin(f1 * y1 / r)
        prf1 = g * mpmath.sqrt(f) / f1
        if i == 1:
            return prf1 * (mpmath.cos(p) * A - mpmath.sin(p) * B), None
        return prf1 * (mpmath.sin(p) * A + mpmath.cos(p) * B), None
    s = mpmath.mpf(0)
    mx = mpmath.mpf(0)
    for c, e in psi[(i, j)]:
        cf = mpmath.mpf(c.numerator) / mpmath.mpf(c.denominator)
        t = cf * x ** e[0] * y ** e[1] * x1 ** e[2] * y1 ** e[3] \
                 * f ** e[4] * f1 ** e[5] * r ** e[6] * r1 ** e[7]
        s += t
        mx = max(mx, abs(t))
    return g * mpmath.sqrt(f) * s / (r * r * r1) ** (2 * d - 3), mx


def amp_hp(psi, amp, gamma, m, s, x, y, g, f, p, isbeta):
    """High-precision amplitude; returns (value, amplification)."""
    csel = (lambda cr, ci: ci) if isbeta else (lambda cr, ci: cr)
    tot = mpmath.mpf(0)
    pmax = mpmath.mpf(0)
    for (cr, ci, i, j) in amp[(m, s)]:
        c = csel(cr, ci)
        pv, pterm = psi_hp(psi, i, j, x, y, g, f, p)
        tot += c * gamma[(m, s)] * pv
        if pterm is not None:
            pmax = max(pmax, abs(c * gamma[(m, s)]) * pterm)
    return tot, (pmax / abs(tot) if tot else None)


def samplepoints(n, seed):
    """Random sample points in the smooth domain (as the retired
    ampcompare used)."""
    rng = random.Random(seed)
    return [(rng.uniform(0.1, 1.5), rng.uniform(0.1, 1.5),
             rng.uniform(0.5, 2.0), rng.uniform(0.25, 0.85),
             rng.uniform(0.1, 1.4)) for _ in range(n)]


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    fn1, fn2 = sys.argv[1], sys.argv[2]
    keys = []
    rest = sys.argv[3:]
    for k in range(0, len(rest), 2):
        keys.append((int(rest[k]), int(rest[k + 1])))

    mpmath.mp.dps = DPS
    print(f"loading {fn1} (expressions - this is the slow part)")
    sym = Amplitudes(fn1)
    tab = Amplitudes(fn2)
    if not keys:
        keys = [(sym.getMaxOrder(), s)
                for s in range((sym.getMaxOrder() + 1) % 2,
                               sym.getMaxOrder() + 2, 2)]
    pts = samplepoints(NPOINTS, SEED)
    psi, amp, gamma = parse_tbl(fn2)

    worst_overall = 0.0
    for (m, s) in keys:
        for isbeta in (False, True):
            name = "beta" if isbeta else "alpha"
            worst, wpt = 0.0, None
            for pt in pts:
                x, y, g, f, p = pt
                if isbeta:
                    va = sym.beta(x, y, m, s, g, f, p)
                    vb = tab.beta(x, y, m, s, g, f, p)
                else:
                    va = sym.alpha(x, y, m, s, g, f, p)
                    vb = tab.alpha(x, y, m, s, g, f, p)
                rel = abs(va - vb) / max(1.0, abs(va), abs(vb))
                if rel > worst:
                    worst, wpt = rel, pt
            print(f"=== {name}({m},{s}): worst |expr-tab|/scale {worst:.3e}")
            if wpt is None:
                # every difference was exactly zero (e.g. beta == 0)
                print("    identical at every sample point - nothing to"
                      " anchor.\n")
                continue
            worst_overall = max(worst_overall, worst)
            x, y, g, f, p = wpt
            X, Y, G, F, P = (mpmath.mpf(v) for v in (x, y, g, f, p))
            true, ampl = amp_hp(psi, amp, gamma, m, s, X, Y, G, F, P,
                               isbeta)
            if isbeta:
                va = sym.beta(x, y, m, s, g, f, p)
                vb = tab.beta(x, y, m, s, g, f, p)
            else:
                va = sym.alpha(x, y, m, s, g, f, p)
                vb = tab.alpha(x, y, m, s, g, f, p)
            scale = max(1.0, abs(va), abs(vb))
            print(f"    expression double : {va!r}")
            print(f"    tables double     : {vb!r}")
            print(f"    high precision    : {mpmath.nstr(true, 25)}")
            print(f"    |expr-true|/scale = "
                  f"{float(abs(va - true) / scale):.3e}")
            print(f"    |tab -true|/scale = "
                  f"{float(abs(vb - true) / scale):.3e}")
            print(f"    psi cancellation  : "
                  f"{'n/a' if ampl is None else mpmath.nstr(ampl, 4)}")
    print(f"OVERALL worst |expr-tab|/scale: {worst_overall:.3e}")
    print("Verdict: compare each |*-true| deviation with the"
          " double-rounding scale implied by the cancellation;"
          " both paths should sit within it.")


if __name__ == "__main__":
    main()
