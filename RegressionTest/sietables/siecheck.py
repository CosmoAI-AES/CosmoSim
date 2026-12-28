#! /usr/bin/env python3
# (C) 2026: Hans Georg Schaathun <georg+sprofessor@schaathun.net>

"""!
@brief Computational checks for the SIE term-table regression test.

Helper for RegressionTest/sietables/runtest.sh (which sources
bin/env.sh and provides the interpreter and the package path);
the shell script is the single entry point.  Implements the four
checks that need more than a byte comparison - see the script
header for the overall design and the division of labour with
Test/termtables (equivalence and high-precision truth filters).

+ sha  - the shipped sie15.tbl must be byte-identical to the
  validated artifact (pinned SHA-256).  Regenerating the file
  costs hours (find_exp_cof(16)), so the pin is what makes the
  shipped data a regression-tested artifact.

+ amp  - the Roulette assembly section (the gamma prefactors and
  the (Re, Im, i, j) rows of the (x+Iy)^s (x^2+y^2)^a expansion)
  is recomputed from its combinatorial definition and must match
  the file exactly.  This half of the file does not involve
  find_exp_cof at all.

+ psi  - the potential derivative sections are checked against
  the generator recurrence in two tiers.  Orders 2..8 are
  compared exactly with the freshly generated order-7 table (the
  tbl07 check's output).  The higher orders would cost hours to
  regenerate, so they are verified by re-applying the raw,
  unsimplified term rules of der_1()/der_2() (transcribed below)
  to the file's own previous row and comparing the VALUES of the
  raw and simplified rows by exact rational arithmetic on the
  constraint manifold of the base quantities - see MANIFOLD.
  The two representations differ as term lists (formula_
  simplification rewrites terms with the g-function identities)
  but must agree as functions wherever the identities hold.

+ eval - the amplitudes are evaluated through the C++ table mode
  (getSIEAmplitudes()) and compared with the committed golden
  values.  Loading the shipped file takes milliseconds, so this
  is cheap; it fails outright if sie15.tbl is missing and the
  order-10 expression fallback loads instead.

@ingroup roulettes
"""

import argparse
import hashlib
import os
import sys
import traceback
from fractions import Fraction

# SHA-256 of the shipped order-15 tables, the artifact validated by
# Test/termtables and Notes/term-table-report.md.  Any edit of the
# file fails the sha check until this pin is updated deliberately.
SIE15_SHA256 = "af2af0cb56a634e20f6caab1f23a36cbd54bc9a4f1c3c29dbad1193859b101a1"

# Tolerance for the psi recurrence check (tier 2, orders >= 9):
# the difference between the raw recurrence value and the file
# value, relative to the largest term of the row at the sample
# point.  The file's coefficients are integer-valued float64s
# from find_exp_cof's numpy arrays; at the highest derivative
# orders they exceed 2**53, so generation-time rounding can show
# up at the 1e-16 level - four orders below this tolerance.  A
# genuine defect (wrong coefficient or exponent) is orders of
# magnitude larger.
PSI_TOL = Fraction(1, 10 ** 12)

# Tolerance for the golden-value comparison: the m = 15
# amplitudes involve cancellation with amplification up to ~1e8,
# so their last digits are platform-dependent (FMA, libm); a
# tighter gate would be flaky across compilers.  Real breakage
# (a bad coefficient, a loader defect) shifts values by orders
# of magnitude.  Precision monitoring is Test/termtables' job.
EVAL_TOL = 1e-6

# Sample points on the constraint manifold of the eight base
# quantities (x, y, x', y', f, f', R, R'), as exact rationals.
# formula_simplification() in sie2026 rewrites terms using the
# identities of match_case_formula() - f^2 + f'^2 = 1,
# x^2 + y^2 = R^2, x'^2 + y'^2 = R^2, x'^2 + y'^2 f^2 = R'^2, and
# their consequences - so the raw and simplified rows agree only
# where these hold.  Each point is a Pythagorean quadruple
# (x'^2 + y'^2 = x^2 + y^2) with a Pythagorean (f, f'); R^2 and
# R'^2 follow.  Only even powers of f, f', R, R' occur in the
# psi rows (asserted during evaluation), so every term evaluates
# as an exact rational.
MANIFOLD = [
    (3, 4, 4, 3, Fraction(3, 5), Fraction(4, 5)),
    (5, 12, 12, 5, Fraction(5, 13), Fraction(12, 13)),
    (20, 21, 21, 20, Fraction(8, 17), Fraction(15, 17)),
]


# ------------------------------------------------------------------
# File access and parsing
# ------------------------------------------------------------------

OVERRIDE = None


def package_dir():
    """!@brief Locate the CosmoSim package (source tree or wheel)."""
    for d in sys.path:
        cand = os.path.join(d or os.getcwd(), "CosmoSim")
        if os.path.isfile(os.path.join(cand, "sie15.tbl")):
            return cand
    raise RuntimeError(
            "cannot locate the CosmoSim package - run this through "
            "runtest.sh, which sources bin/env.sh" )


def shipped_file():
    """!@brief Path of the shipped sie15.tbl under test."""
    if OVERRIDE:
        return OVERRIDE
    return os.path.join( package_dir(), "sie15.tbl" )


def parse_tbl( fn ):
    """!
    @brief Parse a term-table file.

    @param fn file name
    @return (order, psi, amp, gamma): the order line, the psi
        sections keyed by (i, j), and the amp sections with their
        gamma prefactors keyed by (m, s).
    """
    psi, amp, gamma, order = {}, {}, {}, None
    with open( fn ) as fh:
        for line in fh:
            t = line.split()
            if not t or t[0].startswith( "#" ):
                continue
            if t[0] == "order":
                order = int( t[1] )
            elif t[0] == "psi":
                i, j, nt = int( t[1] ), int( t[2] ), int( t[3] )
                rows = []
                for _ in range( nt ):
                    c, *e = next( fh ).split()
                    rows.append( ( Fraction( c ), [int( v ) for v in e] ) )
                psi[( i, j )] = rows
            elif t[0] == "amp":
                m, s = int( t[1] ), int( t[2] )
                gamma[( m, s )] = Fraction( t[3] )
                nt = int( t[4] )
                rows = []
                for _ in range( nt ):
                    cr, ci, i, j = next( fh ).split()
                    rows.append( ( int( cr ), int( ci ),
                                   int( i ), int( j ) ) )
                amp[( m, s )] = rows
            else:
                raise RuntimeError( f"unknown record type {t[0]!r}" )
    if order is None:
        raise RuntimeError( "no order record" )
    return order, psi, amp, gamma


# ------------------------------------------------------------------
# The sha check
# ------------------------------------------------------------------

def check_sha():
    """!@brief Verify the shipped file against the pinned hash."""
    fn = shipped_file()
    with open( fn, "rb" ) as fh:
        h = hashlib.sha256( fh.read() ).hexdigest()
    if h == SIE15_SHA256:
        print( f"sha: {fn} matches the pinned SHA-256" )
        return 0
    print( "sha: MISMATCH - the shipped tables are not the "
           "validated artifact" )
    print( f"sha: expected {SIE15_SHA256}" )
    print( f"sha: found    {h}" )
    return 1


# ------------------------------------------------------------------
# The amp check
# ------------------------------------------------------------------

def check_amp():
    """!@brief Recompute the assembly section; compare exactly."""
    import sympy
    order, _, amp, gamma = parse_tbl( shipped_file() )
    print( f"amp: {len(amp)} amp sections, order {order}" )

    # Structural completeness: the file must carry exactly the
    # expected keys and nothing else.
    expected = { ( m, s ) for m in range( order + 1 )
                      for s in range( ( m + 1 ) % 2, m + 2, 2 ) }
    if set( amp ) != expected:
        print( "amp: KEY SET MISMATCH - "
               f"missing {sorted(expected - set(amp))[:8]}, "
               f"unexpected {sorted(set(amp) - expected)[:8]}" )
        return 1

    x, y = sympy.symbols( "x y", real = True )
    coeff = sympy.Wild( "coeff" )
    px, py = sympy.Wild( "px" ), sympy.Wild( "py" )
    bad = 0
    for ( m, s ) in sorted( amp ):
        a = ( m + 1 - s ) // 2
        g = -sympy.Rational( 1, 2 ) ** m * sympy.binomial( m + 1, a )
        if s == 0:
            g /= 2
        if gamma[( m, s )] != Fraction( g.p, g.q ):
            print( f"amp: GAMMA MISMATCH ({m},{s}): file "
                   f"{gamma[(m,s)]}, recomputed {g}" )
            bad += 1
        poly = sympy.expand( ( x + sympy.I * y ) ** s
                              * ( x ** 2 + y ** 2 ) ** a )
        rows = set()
        for term in sympy.Add.make_args( poly ):
            mt = term.match( coeff * x ** px * y ** py )
            rows.add( ( int( sympy.re( mt[coeff] ) ),
                        int( sympy.im( mt[coeff] ) ),
                        int( mt[px] ), int( mt[py] ) ) )
        if rows != set( amp[( m, s )] ):
            print( f"amp: ROW MISMATCH ({m},{s}): file "
                   f"{sorted(amp[(m,s)])[:4]}..., "
                   f"recomputed {sorted(rows)[:4]}..." )
            bad += 1
    if bad:
        print( f"amp: {bad} discrepancies" )
        return 1
    print( f"amp: all {len(amp)} sections match the combinatorial "
           "definition exactly" )
    return 0


# ------------------------------------------------------------------
# The psi check
# ------------------------------------------------------------------

def raw_terms( ls, dparam, axis ):
    """!
    @brief The unsimplified term rules of der_1()/der_2() in
    sie2026 (the Theorem 3 recurrence), transcribed verbatim
    except that no optimisation or g-function rewriting is
    applied and the coefficient arithmetic is exact (Fraction).

    der_1/der_2 spend their cost in optimize_function (whose
    iterative merging is what makes find_exp_cof(16) take hours);
    the raw rules are linear in the input terms, so this
    transcription covers the recurrence itself in seconds.

    @param ls the previous row, as a list of (coeff, exponents)
    @param dparam the d-1 parameter of der_1/der_2 (one less than
        the derivative order of the row being built)
    @param axis 0 for the d/dx rules (der_1), 1 for d/dy (der_2)
    @return the raw (unmerged) term list
    """
    shift = ( 0, 0, 0, 0, 0, 0, 2, 2 )
    out = []
    for cof, e in ls:
        e = tuple( e )
        if axis == 0:
            cands = [ ( e[0] * cof, ( -1, 0, 0, 0, 0, 0, 2, 0 ) ),
                      ( ( e[2] + e[3] + e[6] + e[7] ) * cof,
                        ( 1, 0, 0, 0, 0, 0, 0, 0 ) ),
                      ( e[2] * cof, ( 0, 1, -1, 1, 0, 0, 0, 0 ) ),
                      ( -e[3] * cof, ( 0, 1, 1, -1, 0, 0, 0, 0 ) ),
                      ( e[7] * cof, ( 0, 1, 1, 1, 0, 2, 0, -2 ) ) ]
            conv = [ ( -( 2 * dparam - 3 ) * cof * 3,
                       ( 1, 0, 0, 0, 0, 0, 2, 2 ) ),
                     ( -( 2 * dparam - 3 ) * cof,
                       ( 0, 1, 1, 1, 0, 2, 2, 0 ) ) ]
        else:
            cands = [ ( e[1] * cof, ( 0, -1, 0, 0, 0, 0, 2, 0 ) ),
                      ( ( e[2] + e[3] + e[6] + e[7] ) * cof,
                        ( 0, 1, 0, 0, 0, 0, 0, 0 ) ),
                      ( -e[2] * cof, ( 1, 0, -1, 1, 0, 0, 0, 0 ) ),
                      ( e[3] * cof, ( 1, 0, 1, -1, 0, 0, 0, 0 ) ),
                      ( -e[7] * cof, ( 1, 0, 1, 1, 0, 2, 0, -2 ) ) ]
            conv = [ ( -( 2 * dparam - 3 ) * cof * 3,
                       ( 0, 1, 0, 0, 0, 0, 2, 2 ) ),
                     ( ( 2 * dparam - 3 ) * cof,
                       ( 1, 0, 1, 1, 0, 2, 2, 0 ) ) ]
        # The five g-terms are shifted by R^2 R'^2 (the `rr` list
        # of der_1/der_2); the two conversion terms are not.
        for c, dl in cands:
            if c != 0:
                out.append( ( c, tuple( a + b + c2
                              for a, b, c2 in zip( e, dl, shift ) ) ) )
        for c, dl in conv:
            out.append( ( c, tuple( a + b for a, b in zip( e, dl ) ) ) )
    return out


def merge( terms ):
    """!@brief Merge raw terms by exponent vector (exact sums)."""
    acc = {}
    for cof, e in terms:
        acc[e] = acc.get( e, 0 ) + cof
    return acc


class ManifoldPoint:
    """!
    @brief A sample point on the base-quantity constraint
    manifold, with cached powers for term evaluation.
    """

    def __init__( self, spec ):
        x, y, xp, yp, f, fp = spec
        if x * x + y * y != xp * xp + yp * yp:
            raise ValueError( "manifold point violates x'^2+y'^2 = R^2" )
        if f * f + fp * fp != 1:
            raise ValueError( "manifold point violates f^2+f'^2 = 1" )
        R2 = Fraction( x * x + y * y )
        Rp2 = Fraction( xp * xp ) + Fraction( yp * yp ) * f * f
        self.base = [ Fraction( x ), Fraction( y ),
                      Fraction( xp ), Fraction( yp ),
                      f * f, fp * fp, R2, Rp2 ]
        self.cache = [ {} for _ in range( 8 ) ]

    def term( self, cof, e ):
        """!@brief Value of one term (coefficient, exponents)."""
        t = cof
        for k in range( 4 ):
            t *= self._pow( k, e[k] )
        for k in range( 4, 8 ):
            if e[k] % 2:
                raise ValueError( "odd exponent on f, f', R, or R' - "
                                 "not covered by the manifold "
                                 f"evaluation: {(cof, e)}" )
            t *= self._pow( k, e[k] // 2 )
        return t

    def _pow( self, k, e ):
        c = self.cache[k]
        v = c.get( e )
        if v is None:
            v = self.base[k] ** e
            c[e] = v
        return v


def eval_row( row, pt, scaled = False ):
    """!
    @brief Evaluate a term row at a manifold point.

    @param row iterable of (coefficient, exponents)
    @param pt a ManifoldPoint
    @param scaled also return the largest |term| (the scale for
        the relative tolerance)
    @return the value (or (value, max |term|))
    """
    val = Fraction( 0 )
    mt = Fraction( 0 )
    for cof, e in row:
        t = pt.term( cof, e )
        val += t
        if scaled and ( t > mt or -t > mt ):
            mt = t if t > 0 else -t
    return ( val, mt ) if scaled else val


def check_psi( ref_fn ):
    """!@brief Check the psi sections against the recurrence."""
    order, psi, _, _ = parse_tbl( shipped_file() )
    nterms = sum( len( r ) for r in psi.values() )
    print( f"psi: {shipped_file()}: order {order}, "
           f"{len(psi)} psi sections, {nterms} terms" )

    # Structure: every derivative order 2..order+1 must be
    # present, with integer coefficients and even exponents on
    # f, f', R, R' (the manifold evaluation relies on both).
    expected = { ( i, j ) for d in range( 2, order + 2 )
                      for j in range( d + 1 ) for i in [d - j] }
    if set( psi ) != expected:
        print( "psi: SECTION SET MISMATCH - "
               f"missing {sorted(expected - set(psi))[:8]}, "
               f"unexpected {sorted(set(psi) - expected)[:8]}" )
        return 1
    for ( i, j ), rows in psi.items():
        for c, e in rows:
            if c.denominator != 1 or any( e[k] % 2 for k in ( 4, 5, 6, 7 ) ):
                print( f"psi: MALFORMED ROW in section {(i,j)}: {(c,e)}" )
                return 1
    print( "psi: structure OK (all sections present, integer "
           "coefficients, even f/f'/R/R' exponents)" )

    # Tier 1: exact comparison with the freshly generated order-7
    # table (covers derivative orders 2..8).
    _, rpsi, _, _ = parse_tbl( ref_fn )
    maxd = max( i + j for ( i, j ) in rpsi )
    bad = 0
    for key in sorted( rpsi ):
        a = sorted( ( tuple( e ), c ) for ( c, e ) in psi[key] )
        b = sorted( ( tuple( e ), c ) for ( c, e ) in rpsi[key] )
        if a != b:
            print( f"psi: TIER 1 MISMATCH at {key}" )
            bad += 1
    if bad:
        print( f"psi: tier 1 - {bad} of {len(rpsi)} rows differ from "
               f"the generated reference {ref_fn}" )
        return 1
    print( f"psi: tier 1 (exact): all {len(rpsi)} rows of orders "
           f"2..{maxd} identical to {ref_fn}" )

    # Tier 2: the raw recurrence applied to the file's own
    # previous rows, compared by value on the constraint
    # manifold.  This is the affordable substitute for
    # regenerating the high orders (find_exp_cof({})) - see the
    # module docstring.
    pts = [ ManifoldPoint( p ) for p in MANIFOLD ]
    bad = 0
    worst, worst_key = Fraction( 0 ), None
    for d in range( maxd + 1, order + 2 ):
        for j in range( d + 1 ):
            i = d - j
            if i >= j:
                prev, axis = psi[( i - 1, j )], 0
            else:
                prev, axis = psi[( i, j - 1 )], 1
            raw = merge( raw_terms( prev, d - 1, axis ) )
            row = psi[( i, j )]
            for pt in pts:
                v1 = eval_row( ( ( c, e ) for e, c in raw.items() ), pt )
                v2, mt = eval_row( row, pt, scaled = True )
                diff = abs( v1 - v2 )
                rel = Fraction( 0 ) if ( mt == 0 and diff == 0 ) \
                        else ( diff / mt if mt else None )
                if rel is None or rel > PSI_TOL:
                    print( f"psi: TIER 2 MISMATCH at {(i,j)}: "
                           f"raw {float(v1):.6e}, file {float(v2):.6e}, "
                           f"relative {rel}" )
                    bad += 1
                if rel is not None and rel > worst:
                    worst, worst_key = rel, ( i, j )
    if bad:
        return 1
    print( f"psi: tier 2 (recurrence values, orders {maxd+1}..{order+1}): "
           f"{len(psi) - len(rpsi)} rows at "
           f"{len(pts)} manifold points" )
    print( f"psi: tier 2 worst relative difference "
           f"{float(worst):.3e} at {worst_key}" )
    return 0


# ------------------------------------------------------------------
# The eval check
# ------------------------------------------------------------------

# Fixed evaluation points (x, y, einsteinR, ellipseratio, theta)
# and amplitude keys.  The committed baseline records the values;
# changing either list requires regenerating the baseline.
EVAL_POINTS = [
    ( 0.5, 0.3, 1.0, 0.6, 0.5 ),
    ( 1.7, -0.9, 2.0, 0.8, 0.1 ),
    ( -0.4, 1.2, 0.7, 0.5, 1.9 ),
    ( 0.05, -0.02, 1.0, 0.9, 0.0 ),
]
EVAL_KEYS = [ ( 0, 1 ), ( 1, 0 ), ( 2, 1 ), ( 3, 2 ), ( 5, 4 ),
              ( 7, 6 ), ( 8, 5 ), ( 10, 9 ), ( 12, 7 ), ( 14, 3 ),
              ( 15, 0 ), ( 15, 8 ), ( 15, 16 ) ]


def eval_lines( a ):
    """!@brief The evaluation records: params then alpha, beta."""
    lines = []
    for ( m, s ) in EVAL_KEYS:
        if not a.isDefined( m, s ):
            raise RuntimeError( f"amplitude ({m},{s}) is not defined" )
        for ( x, y, R, ell, th ) in EVAL_POINTS:
            lines.append(
                f"{m} {s} {x!r} {y!r} {R!r} {ell!r} {th!r} "
                f"{a.alpha( x, y, m, s, R, ell, th )!r} "
                f"{a.beta( x, y, m, s, R, ell, th )!r}" )
    return lines


def check_eval( baseline_fn, generate ):
    """!@brief Compare evaluations with the golden baseline."""
    from CosmoSim.AmplitudeManager import getSIEAmplitudes
    import math
    a = getSIEAmplitudes()
    if a.getMaxOrder() != 15:
        print( f"eval: FAIL - max order is {a.getMaxOrder()}, not 15 "
               "(is sie15.tbl missing, loading the order-10 "
               "expression fallback?)" )
        return 1
    lines = eval_lines( a )
    print( f"eval: order-15 tables loaded, {len(lines)} evaluations" )
    if generate:
        with open( baseline_fn, "w" ) as fh:
            fh.write( "\n".join( lines ) + "\n" )
        print( f"eval: baseline written to {baseline_fn}" )
        return 0
    with open( baseline_fn ) as fh:
        ref = [ l.strip() for l in fh if l.strip() ]
    if len( ref ) != len( lines ):
        print( f"eval: FAIL - baseline has {len(ref)} records, "
               f"expected {len(lines)}" )
        return 1
    bad = 0
    for got, want in zip( lines, ref ):
        gf, wf = got.split(), want.split()
        if gf[:7] != wf[:7]:
            print( f"eval: PARAMETER MISMATCH: {got!r} vs {want!r}" )
            bad += 1
            continue
        for k in ( 7, 8 ):
            if not math.isclose( float( gf[k] ), float( wf[k] ),
                                  rel_tol = EVAL_TOL,
                                  abs_tol = EVAL_TOL ):
                print( f"eval: VALUE MISMATCH at {' '.join(wf[:7])}: "
                       f"baseline {wf[k]}, evaluated {gf[k]}" )
                bad += 1
    if bad:
        print( f"eval: {bad} discrepancies" )
        return 1
    print( f"eval: all {len(lines)} values match the baseline "
           f"(tolerance {EVAL_TOL:g})" )
    return 0


# ------------------------------------------------------------------
# Entry point
# ------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
            description = "SIE term-table regression checks "
                          "(helper for runtest.sh)" )
    parser.add_argument( "check",
                         choices = [ "sha", "amp", "psi", "eval" ] )
    parser.add_argument( "--file",
                         help = "override the shipped sie15.tbl "
                                "(debugging)" )
    parser.add_argument( "--reference",
                         help = "freshly generated order-7 table "
                                "(psi tier 1)" )
    parser.add_argument( "--baseline",
                         help = "golden-value baseline file (eval)" )
    parser.add_argument( "--generate", action = "store_true",
                         help = "(eval) write the baseline instead "
                                "of comparing" )
    args = parser.parse_args()

    global OVERRIDE
    OVERRIDE = args.file
    try:
        if args.check == "sha":
            return check_sha()
        if args.check == "amp":
            return check_amp()
        if args.check == "psi":
            if not args.reference:
                parser.error( "psi needs --reference" )
            return check_psi( args.reference )
        if args.check == "eval":
            if not args.baseline:
                parser.error( "eval needs --baseline" )
            return check_eval( args.baseline, args.generate )
    except Exception:
        traceback.print_exc()
        return 1
    return 1


if __name__ == "__main__":
    sys.exit( main() )
