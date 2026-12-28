#! /usr/bin/env python3
# (C) 2026: Hans Georg Schaathun <georg+professor@schaathun.net>

"""!
@brief Test whether two roulette amplitude tables are algebraically
equivalent.

Deprecated: this tool compares expression-format tables and will
be retired in v3.6.0 (issue #287), together with the SIE
expression generators.  The term-table format (sietables) is
validated by Test/termtables and RegressionTest/sietables.

Each line of an amplitude table (see libamplitudes.ampWrite) has the
format

    m:s:alpha:beta

where (m,s) identifies the amplitude and alpha and beta are symbolic
expressions in the symbols x, y, p (the image rotation angle), f
(the axis ratio), and g (the Einstein radius).

Two tables are equivalent when they define the same (m,s) keys and,
for every key, algebraically equal alpha and beta.  Syntactic
differences are irrelevant - the generators write equal expressions
in different forms.  Each amplitude is therefore checked with a
hybrid test:

1. a high-precision numeric evaluation of the difference at several
   random sample points in the physical domain (fast, and
   conclusive in practice); and
2. a symbolic simplification of the difference (exact, but neither
   complete nor always fast).  The axis ratio is substituted as
   f = 1/(1+u) with u positive, which makes sympy able to prove
   equalities that rely on 0 < f < 1.

The symbolic check runs by default for amplitudes of low order only,
and always when the numeric test fails - a difference that
simplifies to zero rescues a (highly unlikely) numeric false alarm.
The reverse - numerically equal but not provably equal - is only
reported as a note, since simplify is not complete.

Usage:
    python -m CosmoSim.Roulettes.ampcompare [options] FILE1 FILE2

Options:
    --symbolic      symbolically simplify every difference
    --numeric-only  skip the symbolic checks entirely
    --points N      number of sample points (default 8)
    --symorder M    symbolic check by default for m <= M (default 1)
    --nproc N       compare keys in parallel with N worker processes
                    (default 1, serial).  Each worker parses its own
                    keys, so parsing large tables is parallel too.

Exit status is 0 when the tables are equivalent, 1 when they are not
(or cannot be compared), and 2 on usage or parse errors.

@ingroup roulettes
"""

import argparse
import multiprocessing
import random
import sys
import time

import mpmath
import sympy

# Precision of the numeric test: values are evaluated with 60
# significant digits and the difference is accepted as zero when it
# is smaller than 10^-40 relative to the magnitude of the amplitudes.
DPS = 60
TOL = 40

# The symbols that may occur in amplitude expressions, with the
# assumptions of the physical domain.  The same symbols are used for
# parsing and for evaluation, so that they compare equal.
VARS = ( "x", "y", "p", "f", "g" )
VARSYM = { "x": sympy.Symbol( "x", real = True ),
           "y": sympy.Symbol( "y", real = True ),
           "p": sympy.Symbol( "p", real = True ),
           "f": sympy.Symbol( "f", positive = True ),
           "g": sympy.Symbol( "g", positive = True ) }

# The substitution f = 1/(1+u) with u positive, which exactly
# characterises the axis-ratio domain 0 < f < 1 and lets sympy prove
# equalities depending on it.
FSUB = { VARSYM["f"]: 1 / ( 1 + sympy.Symbol( "u", positive = True ) ) }

# Defaults for the hybrid strategy.
NPOINTS = 8      # random sample points per amplitude
SYMORDER = 1      # symbolic check for m <= SYMORDER by default.
                  # The full simplification is fast for identical
                  # expressions, but can be extremely slow for
                  # equal-but-different forms of higher order, so
                  # by default it only covers the lowest orders.


def readTable( fn ):
    """!
    @brief Read an amplitude table and return { (m,s) : (alpha,beta) }.

    The keys are taken from the file, so the line order is
    irrelevant.

    @param fn the file name
    @return a dict of (m, s) -> (alpha, beta) expressions
    @throws ValueError on malformed lines or duplicate keys
    """
    table = { }
    with open( fn ) as fh:
        for lineno, line in enumerate( fh, 1 ):
            line = line.strip()
            if not line:
                continue
            parts = line.split( ":", 3 )
            if len( parts ) != 4:
                raise ValueError(
                    f"{fn}:{lineno}: malformed line: {line[:50]}..." )
            key = ( int( parts[0] ), int( parts[1] ) )
            if key in table:
                raise ValueError( f"{fn}:{lineno}: duplicate key {key}" )
            table[key] = ( sympy.sympify( parts[2], locals = VARSYM ),
                           sympy.sympify( parts[3], locals = VARSYM ) )
    return table

def readRawTable( fn ):
    """!
    @brief Read an amplitude table without parsing the expressions.

    Like readTable(), but alpha and beta are kept as strings, for
    parsing in worker processes (--nproc).  The line format and the
    validation (malformed lines, duplicate keys) are identical.

    @param fn the file name
    @return a dict of (m, s) -> (alpha, beta) strings
    @throws ValueError on malformed lines or duplicate keys
    """
    table = { }
    with open( fn ) as fh:
        for lineno, line in enumerate( fh, 1 ):
            line = line.strip()
            if not line:
                continue
            parts = line.split( ":", 3 )
            if len( parts ) != 4:
                raise ValueError(
                    f"{fn}:{lineno}: malformed line: {line[:50]}..." )
            key = ( int( parts[0] ), int( parts[1] ) )
            if key in table:
                raise ValueError( f"{fn}:{lineno}: duplicate key {key}" )
            table[key] = ( parts[2], parts[3] )
    return table

def samplePoints( npoints, seed=None ):
    """!
    @brief Generate random rational sample points as mpmath values.

    The points are chosen in the domains where the SIE amplitudes
    are smooth and real: 0 < f < 1 (away from the extremes),
    0 < p < pi/2, and positive x, y, and g.  The default seed is
    fixed to make the test reproducible.

    @param npoints the number of sample points
    @param seed the seed of the random generator
    @return a list of dicts of variable name -> mpmath value
    """
    if seed is None:
        rng = random.Random( )
    else:
        rng = random.Random( seed )
    points = []
    for _ in range( npoints ):
        points.append( {
            "x": mpmath.mpf( rng.randint( 10, 150 ) ) / 97,
            "y": mpmath.mpf( rng.randint( 10, 150 ) ) / 97,
            "p": mpmath.mpf( rng.randint( 10, 140 ) ) / 100,
            "f": mpmath.mpf( rng.randint( 25, 85 ) ) / 100,
            "g": mpmath.mpf( rng.randint( 50, 200 ) ) / 100,
            } )
    return points

def evaluate( expr, points ):
    """!
    @brief Evaluate expr at every sample point.

    @param expr the sympy expression to evaluate
    @param points the sample points, as returned by samplePoints()
    @return a list of mpmath values, with None where the evaluation
    failed (e.g. outside the domain of an inverse trigonometric
    function)
    """
    args = [ VARSYM[v] for v in VARS ]
    fun = sympy.lambdify( args, expr, modules="mpmath" )
    vals = []
    for pt in points:
        try:
            vals.append( fun( *( pt[v] for v in VARS ) ) )
        except Exception:
            vals.append( None )
    return vals

def numericallyEqual( e1, e2, points ):
    """!
    @brief Compare e1 and e2 at every sample point with high
    precision.

    @param e1 the first sympy expression
    @param e2 the second sympy expression
    @param points the sample points, as returned by samplePoints()
    @return True when at least one point was evaluated successfully
    in both and no discrepancy was found, and False otherwise
    """
    v1 = evaluate( e1, points )
    v2 = evaluate( e2, points )
    compared = False
    tol = mpmath.mpf( 10 ) ** ( -TOL )
    for a, b in zip( v1, v2 ):
        if a is None or b is None:
            continue
        compared = True
        diff = abs( a - b )
        scale = max( 1, abs( a ), abs( b ) )
        if diff > scale * tol:
            return False
    return compared

def symbolicallyEqual( e1, e2 ):
    """!
    @brief Exact test: simplify the difference and check it is zero.

    The axis ratio is substituted as f = 1/(1+u) with u positive
    before the simplification, so that equalities relying on
    0 < f < 1 can be proven.

    @param e1 the first sympy expression
    @param e2 the second sympy expression
    @return True when the difference simplifies to zero
    """
    return sympy.simplify( ( e1 - e2 ).subs( FSUB ) ) == 0


def compareAmplitudes( key, name, e1, e2, points,
                       symbolic, numeric_only, symorder=SYMORDER ):
    """!
    @brief Compare one component of one amplitude.

    @param key the (m, s) identifier, used for messages and to
    select the default symbolic check
    @param name the component name ("alpha" or "beta")
    @param e1 the expression from the first table
    @param e2 the expression from the second table
    @param points the sample points, as returned by samplePoints()
    @param symbolic force the symbolic check for all orders
    @param numeric_only skip the symbolic checks entirely
    @return a pair (problem, note):  problem is a message when the
    expressions are NOT equivalent (else None), and note is a
    message worth reporting even though the verdict is equivalent
    (else None)
    """
    m, s = key
    allowed = set( VARSYM.values() )
    unknown = ( e1.free_symbols | e2.free_symbols ) - allowed
    if unknown:
        return ( f"{key} {name}: unknown symbols {unknown}", None )

    numeq = numericallyEqual( e1, e2, points )

    if numeric_only:
        # The numeric test is the whole verdict.
        if not numeq:
            return ( f"{key} {name}: numeric discrepancy", None )
        return ( None, None )

    # Symbolic double-check: always when the numeric test failed
    # (to weed out false alarms) and, by default, for low orders.
    if symbolic or not numeq or m <= symorder:
        if symbolicallyEqual( e1, e2 ):
            return ( None, None )
        if numeq:
            # Numerically equal, but simplify cannot prove it.
            # simplify is not complete, so this is not a failure.
            return ( None, f"{key} {name}: numerically equal; "
                           "the difference could not be simplified "
                           "to zero" )
        return ( f"{key} {name}: symbolic and numeric discrepancy",
                 None )

    # High order and numerically equal: accept.
    return ( None, None )

def printindices( ls ):
    """@brief Print index pairs binned by first index."""
    ms = { m for (m,_) in ls }
    for m0 in ms:
        print( [ (m,s) for (m,s) in ls if m == m0 ] )

def _compareKey( task ):
    """!
    @brief Pool worker: parse one key from both tables and compare it.

    The expressions arrive as raw strings and are parsed here, so
    the parse cost of large tables is distributed across the pool.
    mpmath precision is a process-global setting, so it is set here
    rather than inherited from the parent.

    @param task (key, (alpha1, beta1), (alpha2, beta2), points,
                 symbolic, numeric_only, symorder)
    @return (key, problems, notes) for this key
    """
    key, rec1, rec2, points, symbolic, numeric_only, symorder = task
    mpmath.mp.dps = DPS
    problems, notes = [ ], [ ]
    for idx, name in ( (0, "alpha"), (1, "beta") ):
        e1 = sympy.sympify( rec1[idx], locals = VARSYM )
        e2 = sympy.sympify( rec2[idx], locals = VARSYM )
        problem, note = compareAmplitudes(
                key, name, e1, e2, points, symbolic, numeric_only,
                symorder )
        if problem is not None:
            problems.append( problem )
        if note is not None:
            notes.append( note )
    return key, problems, notes

def main():
    """!
    @brief Parse the arguments, compare the two tables, and exit
    with the verdict.
    """
    print( "Warning: CosmoSim.Roulettes.ampcompare is deprecated "
           "and will be retired in v3.6.0 (issue #287), together "
           "with the SIE expression generators whose output "
           "format it compares.", file = sys.stderr )
    parser = argparse.ArgumentParser(
        description = "Test that two roulette amplitude tables are "
                      "algebraically equivalent." )
    parser.add_argument( "file1", help = "first amplitude table" )
    parser.add_argument( "file2", help = "second amplitude table" )
    parser.add_argument( "--symbolic", default = False,
                        action = "store_true",
                        help = "symbolically simplify every difference" )
    parser.add_argument( "--numeric-only", default = False,
                        action = "store_true",
                        help = "skip the symbolic checks entirely" )
    parser.add_argument( "--points", type = int, default = NPOINTS,
                        help = f"number of sample points "
                               f"(default {NPOINTS})" )
    parser.add_argument( "--seed", type = int, default = None,
                        help = "seed for the PRNG" )
    parser.add_argument( "--symorder", type = int, default = SYMORDER,
                        help = f"symbolic check by default for m <= M "
                               f"(default {SYMORDER})" )
    parser.add_argument( "--nproc", type = int, default = 1,
                        help = "number of worker processes for the "
                               "comparison (default 1: serial)" )
    args = parser.parse_args()
    if args.symbolic and args.numeric_only:
        parser.error( "--symbolic and --numeric-only are exclusive" )

    mpmath.mp.dps = DPS
    try:
        if args.nproc > 1:
            t1 = readRawTable( args.file1 )
            t2 = readRawTable( args.file2 )
        else:
            t1 = readTable( args.file1 )
            t2 = readTable( args.file2 )
    except ( ValueError, sympy.SympifyError ) as err:
        print( f"Error: {err}" )
        sys.exit( 2 )

    problems = []
    notes = []

    k1, k2 = set( t1 ), set( t2 )
    missing2 = k1 - k2
    missing1 = k2 - k1

    points = samplePoints( args.points, seed=args.seed )
    if args.nproc > 1:
        # Keys are independent, so each worker parses and compares
        # one key of both tables.  The start method is pinned to
        # spawn (cf. the fork pin in the amplitudes generators,
        # PR #277 / issue #257); the worker is a top-level module
        # function, which spawn handles under python -m.  Results
        # are sorted by key so the verdict text matches the serial
        # path; only the progress lines follow completion order.
        tasks = [ ( key, t1[key], t2[key], points, args.symbolic,
                    args.numeric_only, args.symorder )
                  for key in sorted( k1 & k2 ) ]
        results = [ ]
        ctx = multiprocessing.get_context( "spawn" )
        with ctx.Pool( args.nproc ) as pool:
            for key, kproblems, knots in pool.imap_unordered(
                    _compareKey, tasks, chunksize = 1 ):
                results.append( ( key, kproblems, knots ) )
                print( ".", key, flush = True )
        results.sort( )
        for key, kproblems, knots in results:
            problems.extend( kproblems )
            notes.extend( knots )
    else:
        for key in sorted( k1 & k2 ):
            start = time.time()
            for idx, name in ( (0, "alpha"), (1, "beta") ):
                problem, note = compareAmplitudes(
                        key, name, t1[key][idx], t2[key][idx], points,
                        args.symbolic, args.numeric_only, args.symorder )
                if problem is not None:
                  problems.append( problem )
                if note is not None:
                  notes.append( note )
            print( ".", key, f"{time.time()-start:.1f}s", flush = True )

    for note in notes:
        print( "Note:", note )
    if missing1:
        print( f"There are also indices missing in {args.file1}." )
        printindices( missing1 )
    if missing2:
        print( f"There are also indices missing in {args.file2}." )
        printindices( missing2 )
    if problems:
        print( "There are points which DO NOT match:" )
        for p in problems:
            print( "  ", p )
        sys.exit( 1 )
    if len(missing1) + len(missing2) == 0:
        print( f"Amplitude tables are algebraically equivalent: "
               f"{args.file1} == {args.file2}" )
    else:
        print( f"Included points are algebraically equivalent " 
               f"{args.file1} and {args.file2}" )


if __name__ == "__main__":
    main()
