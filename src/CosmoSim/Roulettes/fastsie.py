#! /usr/bin/env python3
# (C) 2024: Hans Georg Schaathun <georg@schaathun.net>

"""
Symbolically differentiate the lens potential of the SIE lens.

- `n` is the maximum number of terms
- `nproc` is the number of threads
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
    """
    Compute the roulette amplitudes (alpha,beta) for each (m,s) job
    taken from the queue `q`, and store them in `ampdict`.

    This replaces the integrals of the legacy worker (sie.py) with
    the closed form explored in sie-calculations:  each amplitude is
    a scaled sum of the (m+1)-th order derivatives of psi,

        alpha^m_s = Gamma(m,s) * sum_ij Re( c_ij ) * psi^(i,j)
        beta^m_s  = Gamma(m,s) * sum_ij Im( c_ij ) * psi^(i,j)

    where the c_ij are the coefficients of x^i y^j in the polynomial

        (x + i y)^s (x^2 + y^2)^a,    a = (m+1-s)/2,

    and Gamma(m,s) = -2^-m * binomial(m+1, a), halved when s = 0
    (only alpha^m_0 is affected - beta^m_0 vanishes).  This is the
    sum of the binomial*cfunc/sfunc terms of the legacy worker
    without any symbolic integration;  the expressions in `indict`
    (the rotated derivatives of psi) are the same.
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


class FastRoulette(RouletteManager):
    def __init__(self,thirdworker=thirdworker):
       self.mgr = mp.Manager()      
       self.psivec = psiSIE()
       self.thirdworker = thirdworker
       self.vars = sympy.symbols( "x y", real=True )

    def getDict(self,n=50,nproc=None):
        pass
    def getDiff(self,n,nproc):
        dd = find_exp_cof( order=n+1 )
        self.psidiff = symdiff( dd )

        print( "[fastsie] getDiff returns")
        return self.psidiff


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Generate roulette amplitude formulæ for CosmoSim.')
    parser.add_argument('n', metavar='N', type=int, nargs="?", default=50,
                    help='Max m (number of terms)')
    parser.add_argument('nproc', type=int, nargs="?",
                    help='Number of processes.')
    parser.add_argument('--output', help='Output filename')
    parser.add_argument('--tex', 
                    help='TeX output file')
    args = parser.parse_args()

    n = args.n
    if args.nproc is None: 
        nproc = n
    else:
        nproc = args.nproc
    print( f"Using {nproc} CPUs" )

    mgr = FastRoulette( )
    alphabeta = mgr.getAmplitudes(n,nproc )

    if args.output:
       ampPrint(alphabeta,args.output)
    if args.tex:
       texPrint(alphabeta,args.tex,latex=sympy.latex,opt="10pt,paper=a0,landscape")
    print( "sieamplitudes.py: completing" )

