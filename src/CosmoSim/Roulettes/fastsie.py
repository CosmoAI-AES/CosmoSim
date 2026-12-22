#! /usr/bin/env python3
# (C) 2024: Hans Georg Schaathun <georg@schaathun.net>

"""!
@brief Fast generation of the SIE Roulette amplitudes.

Instead of differentiating the lensing potential symbolically at
every step, the derivatives are obtained from the precomputed
exponent/coefficient tables of sie2026.find_exp_cof() and assembled
by symdiff(); only the first order derivatives are evaluated
directly from the potential.

- `n` is the maximum number of terms
- `nproc` is the number of threads
- `--tables FILE` writes the amplitude data as compact
  coefficient/exponent term tables (see writetables()) instead of
  expanded symbolic formulæ - the native, instantly-loaded format
  of the C++ Amplitudes class

@ingroup roulettes
"""

import multiprocessing as mp
import sys
import os
import time
import argparse
import queue
import traceback

import sympy
from .libamplitudes import *

from .sie import RouletteManager
from .sie2026 import find_exp_cof


def thirdworker( q, ampdict, indict, var = [] ):
    """!
    @brief Compute the roulette amplitudes (alpha, beta) for each
    (m, s) job taken from the queue @a q, and store them in
    @a ampdict.

    This replaces the trigonometric integrals of the legacy worker
    (sie.py) with the closed form of the amplitudes:  each amplitude
    is a scaled sum of the (m+1)-th order derivatives of @f$\\psi@f$,
    @f[
        \\alpha_s^m = \\Gamma(m,s)
        \\sum_{i+j=m+1} \\Re(c_{ij})\\, \\psi^{(i,j)}, \\qquad
        \\beta_s^m = \\Gamma(m,s)
        \\sum_{i+j=m+1} \\Im(c_{ij})\\, \\psi^{(i,j)},
    @f]
    where the @f$c_{ij}@f$ are the coefficients of @f$x^i y^j@f$ in
    the polynomial @f$(x+\\mathrm{i}y)^s (x^2+y^2)^{a}@f$ with
    @f$a = (m+1-s)/2@f$, and
    @f$\\Gamma(m,s) = -2^{-m}\\binom{m+1}{a}@f$, halved when @f$s=0@f$
    (only @f$\\alpha_0^m@f$ is affected - @f$\\beta_0^m@f$ vanishes).
    This is the sum of the binomial*cfunc/sfunc terms of the legacy
    worker, without any symbolic integration;  the expressions in
    @a indict (the rotated derivatives of @f$\\psi@f$) are the same.

    @param q the input queue of (m, s) jobs; a None sentinel
    terminates the worker
    @param ampdict the shared dict collecting the (m, s) ->
    (alpha, beta) results
    @param indict the derivatives of @f$\\psi@f$ rotated to the lens
    frame, as produced by RouletteManager.getDiff()
    @param var unused; kept for compatibility with the signature of
    the legacy worker
    """
    x, y = sympy.symbols( "x y", real = True )
    print( os.getpid(), "working" )
    while True:
        item = q.get()   # blocks until a job or a None sentinel is available
        if item is None: break
        m, s = item
        try:
            a = ( m + 1 - s ) // 2
            gamma = -sympy.Rational( 1, 2 ) ** m * sympy.binomial( m + 1, a )
            if s == 0:
                gamma /= 2
            poly = sympy.expand( ( x + sympy.I * y ) ** s
                                       * ( x ** 2 + y ** 2 ) ** a )
            alpha = 0
            beta = 0
            for term in sympy.Add.make_args( poly ):
                coeff = sympy.Wild( "coeff" )
                px, py = sympy.Wild( "px" ), sympy.Wild( "py" )
                match = term.match( coeff * x ** px * y ** py )
                i, j = int( match[px] ), int( match[py] )
                alpha += ( sympy.re( match[coeff] ) * gamma
                           * indict[( i, j )] )
                beta += ( sympy.im( match[coeff] ) * gamma
                           * indict[( i, j )] )
            print( "III (fast).", os.getpid(), m, s )
            sys.stdout.flush()
            ampdict[(m,s)] = ( alpha, beta )
        except Exception:
            # Report the failure and carry on with the next job; the
            # manager verifies at the end that every (m,s) was computed.
            print( "III. FAILED on", (m,s), "-", os.getpid() )
            traceback.print_exc()
            sys.stdout.flush()
    print( "III.", os.getpid(), "returning" )
    sys.stdout.flush()


def symdiff( dd ):
    """!
    @brief Assemble the derivatives of the SIE potential from the
    exponent/coefficient tables.

    The higher order derivatives are computed from the tables
    @a dd using Theorem 3; the first order derivatives are
    evaluated directly from the potential using Theorem 1.

    @param dd the tables from sie2026.find_exp_cof()
    @return a dict of (i, j) -> derivative expression
    """
    x, y = sympy.symbols( "x y", real=True )
    f = sympy.symbols("f", positive=True, real=True)
    g = sympy.symbols( "g", positive=True, real=True )

    theta = sympy.symbols( "p", real=True )
    x1 = sympy.cos(theta)*x+sympy.sin(theta)*y
    y1 = -sympy.sin(theta)*x+sympy.cos(theta)*y 
    r = sympy.sqrt( x**2 + y**2 )
    f1 = sympy.sqrt( 1 - f**2 )
    r1 = sympy.sqrt( r**2 - f1**2*y1**2 )

    ss = [ x, y, x1, y1, f, f1, r, r1 ]
    prf = g*sympy.sqrt( f )

    # Compute higher order derivatives using Theorem 3.
    res = { k : prf*sum( [ c*sympy.prod( [ a**b for a,b in zip(ss,e) ] ) 
                      for (c,e) in dd[k] ] )
                   / (r*r*r1)**(2*sum(k)-3)
           for k in dd }

    # Add the first order derivatives using Theorem 1.
    prf1 = prf/f1
    a = sympy.asinh( ( f1 / f ) * x1/r )
    b = sympy.asin( f1* y1/r )
    res[(1,0)] = prf1*(sympy.cos(theta)*a - sympy.sin(theta)*b)
    res[(0,1)] = prf1*(sympy.sin(theta)*a + sympy.cos(theta)*b)

    return res


def writetables( fn, n ):
    """!
    @brief Write the SIE amplitude data as coefficient/exponent
    term tables (the fast native format of the C++ Amplitudes
    class).

    The file contains, instead of expanded algebraic formulæ,
    the compact tables the amplitudes are built from:

    + the potential derivative term tables of
      sie2026.find_exp_cof() (Theorem 3 form): for each
      derivative order pair (i, j), the list of
      (coefficient, exponents) rows over the eight base
      quantities (x, y, x', y', f, f', R, R'); and
    + the Roulette assembly (the same expansion thirdworker()
      uses): for each amplitude (m, s), the gamma prefactor and
      the (Re, Im, i, j) rows of the expansion of
      (x + Iy)^s (x^2 + y^2)^a with a = (m+1-s)//2.

    All numbers are written as exact rationals p/q, so the file
    is a loss-free rendering of the generated data: nothing is
    rounded in the conversion.  (The first-order derivatives
    are not tabulated; they are evaluated directly in C++
    using Theorem 1, as in symdiff().)

    The file starts with a comment header (required: the C++
    loader recognises the format by it).

    @param fn output file name
    @param n maximum Roulette order m to include
    """
    import datetime
    from fractions import Fraction
    x, y = sympy.symbols( "x y", real = True )
    dd = find_exp_cof( order = n + 1 )
    coeff = sympy.Wild( "coeff" )
    px, py = sympy.Wild( "px" ), sympy.Wild( "py" )
    with open( fn, "w" ) as fh:
        fh.write( "# CosmoSim SIE Roulette amplitude tables\n" )
        fh.write( f"# order {n}; generated by "
                  "CosmoSim.Roulettes.fastsie --tables\n" )
        fh.write( f"# {datetime.date.today().isoformat()}\n" )
        fh.write( f"order {n}\n" )

        # Potential derivative term tables (Theorem 3 form).
        for ( i, j ) in sorted( dd ):
            terms = dd[(i, j)]
            fh.write( f"psi {i} {j} {len(terms)}\n" )
            for ( c, e ) in terms:
                q = Fraction( c )
                exps = " ".join( str( int( v ) ) for v in e )
                fh.write( f"{q.numerator}/{q.denominator} {exps}\n" )

        # Roulette assembly: gamma and the (x+Iy)^s (x^2+y^2)^a
        # expansion, exactly as thirdworker() evaluates it.
        for m in range( 0, n + 1 ):
            for s in range( (m+1)%2, m+2, 2 ):
                a = ( m + 1 - s ) // 2
                gamma = -sympy.Rational( 1, 2 ) ** m \
                        * sympy.binomial( m + 1, a )
                if s == 0:
                    gamma /= 2
                poly = sympy.expand( ( x + sympy.I * y ) ** s
                                      * ( x ** 2 + y ** 2 ) ** a )
                termlist = []
                for term in sympy.Add.make_args( poly ):
                    match = term.match( coeff * x ** px * y ** py )
                    termlist.append(
                            ( int( sympy.re( match[coeff] ) ),
                              int( sympy.im( match[coeff] ) ),
                              int( match[px] ), int( match[py] ) ) )
                fh.write( f"amp {m} {s} {gamma.p}/{gamma.q} "
                          f"{len(termlist)}\n" )
                for ( cr, ci, i, j ) in termlist:
                    fh.write( f"{cr} {ci} {i} {j}\n" )


class FastRoulette(RouletteManager):
    """!
    @brief RouletteManager variant for the fast SIE generator.

    The derivative stage is replaced by the table-based symdiff()
    computation, bypassing the slow symbolic recursion of the
    legacy generator.

    @param thirdworker the stage three worker to use
    """
    def __init__(self,thirdworker=thirdworker):
       self.mgr = mp.Manager()      
       self.psivec = psiSIE()
       self.thirdworker = thirdworker
       self.vars = sympy.symbols( "x y", real=True )

    def getDict(self,n=50,nproc=None):
        """!@brief Not used by the fast generator."""
        pass
    def getDiff(self,n,nproc):
        """!
        @brief Compute the derivatives from the precomputed tables.

        @param n the maximum order
        @param nproc the number of worker processes (unused)
        @return a dict of (i, j) -> derivative expression
        """
        dd = find_exp_cof( order=n+1 )
        self.psidiff = symdiff( dd )

        print( "[fastsie] getDiff returns")
        return self.psidiff


if __name__ == "__main__":
    # The pool workers are callables defined in this module and in
    # sie.py (which this generator reuses), and the pool
    # initialisers take raw multiprocessing queues, so the workers
    # must inherit the parent process: the fork start method is
    # required.  Pin it explicitly - Python 3.14 changed the default
    # to forkserver on Linux and spawn on macOS, where the workers
    # cannot resolve the __main__-qualified references and the pool
    # deadlocks.  On Windows (spawn only) this raises ValueError
    # instead of hanging.
    mp.set_start_method("fork", force=True)
    parser = argparse.ArgumentParser(description='Generate roulette amplitude formulæ for CosmoSim.')
    parser.add_argument('n', metavar='N', type=int, nargs="?", default=50,
                    help='Max m (number of terms)')
    parser.add_argument('nproc', type=int, nargs="?",
                    help='Number of processes.')
    parser.add_argument('--output', help='Output filename')
    parser.add_argument('--tex', 
                    help='TeX output file')
    parser.add_argument('--tables',
                    help='Write coefficient/exponent term tables '
                         '(native C++ format) to this file')
    args = parser.parse_args()

    n = args.n
    if args.nproc is None: 
        nproc = n
    else:
        nproc = args.nproc
    print( f"Using {nproc} CPUs" )

    if args.tables:
        writetables( args.tables, n )
        print( "tables written to", args.tables )

    if args.output or args.tex:
        mgr = FastRoulette( )
        alphabeta = mgr.getAmplitudes(n,nproc )

        if args.output:
           ampPrint(alphabeta,args.output)
        if args.tex:
           texPrint(alphabeta,args.tex,latex=sympy.latex,opt="10pt,paper=a0,landscape")
    print( "sieamplitudes.py: completing" )

