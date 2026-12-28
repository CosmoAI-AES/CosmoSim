#! /usr/bin/env python3
# (C) 2023: Hans Georg Schaathun <georg@schaathun.net>

"""!
@brief Library functions for the Roulette amplitude generation.

This module provides the zeroth order data (the lensing potentials
and their first derivatives) for the different lens models, the
integral helpers used to convert derivatives to amplitudes, and
the output routines writing the amplitude files.  It is shared by
the generators in the Roulettes submodule.

@ingroup roulettes
"""

import multiprocessing as mp
import sys
import time
import argparse

import sympy
from sympy import symbols, sqrt, diff, sin, cos, asin, atan2, asinh, pi, log

def identity(f): 
    """!@brief The identity function."""
    return f

def listener(fn,q):
    """!
    @brief Listens for messages on the Queue q and writes to file
    `fn`.

    The loop terminates when the message `kill` is received.

    @param fn the output file name
    @param q the queue to listen to
    """
    print( "Listener starts with file ", fn ) 
    with open(fn, 'w') as f:
        print( "Opened file", fn ) 
        cont = True
        while cont:
            # print(f'Jobs running: {}')
            m = q.get()
            # print("got write job:", m)
            if m == 'kill':
                print("Done")
                cont = False
            else:
                f.write(str(m) + '\n')
                f.flush()
        print( "File writer terminated", fn ) 
        f.close()
    if hit_except: print( "Failed to open file ", fn )

def psiSIS():
    """!
    @brief The SIS lensing potential and its first derivatives.

    The potential is @f$\\psi = g\\sqrt{x^2+y^2}@f$, where @f$g@f$ is
    the Einstein radius.

    @return the tuple (psi, alpha, beta, x, y) with sympy
    expressions and symbols
    """
    print( "psiSIS()" )
    # g is the Einstein radius and (x,y) coordinates in the lens plane
    x, y = symbols('x, y', real=True)
    g = symbols("g", positive=True, real=True)
    psi = g * sqrt(x ** 2 + y ** 2)
    alpha = sympy.factor(diff(psi, x))
    beta = sympy.factor(diff(psi, y))
    return (psi,alpha,beta,x,y)
def psiPM():
    """!
    @brief The point-mass (PM) lensing potential and its first
    derivatives.

    The potential is @f$\\psi = g^2 \\ln\\sqrt{x^2+y^2}@f$, where
    @f$g@f$ is the Einstein radius.

    @return the tuple (psi, alpha, beta, x, y) with sympy
    expressions and symbols
    """
    print( "psiPM()" )
    # g is the Einstein radius and (x,y) coordinates in the lens plane
    x, y = symbols('x, y', real=True)
    g = symbols("g", positive=True, real=True)
    psi = g ** 2 * log( sqrt ( x ** 2 + y ** 2 ) )
    alpha = sympy.factor(diff(psi, x))
    beta = sympy.factor(diff(psi, y))
    return (psi,alpha,beta,x,y)
def psiSIE():
    """!
    @brief The SIE lensing potential and its first derivatives.

    The potential is expressed in terms of @f$\\operatorname{asinh}@f$
    and @f$\\arcsin@f$ in the rotated coordinates, with @f$g@f$ the
    Einstein radius and @f$f@f$ the ellipse ratio.

    @return the tuple (psi, alpha, beta, x, y) with sympy
    expressions and symbols
    """
    print( "psiSIE()" )
    # g is the Einstein radius and (x,y) coordinates in the lens plane
    x, y = symbols('x, y', real=True)
    g = symbols("g", positive=True, real=True)
    f = symbols("f", positive=True, real=True)
    r = sqrt(x ** 2 + y ** 2)
    alpha = g * sqrt( f/(1-f*f) ) * asinh( ( sqrt( 1-f*f ) / f ) * x/r )
    beta = g * sqrt( f/(1-f*f) ) * asin( sqrt( 1-f*f )* y/r )
    psi = g * sqrt( f/(1-f*f) ) * (
                y * asin( sqrt( 1-f*f )* y/r )
                + x * asinh( ( sqrt( 1-f*f )/f) * x/r ) )
    return (psi,alpha,beta,x,y)


def cfunc(m,k,s):
    """!
    @brief The cosine integral @f$c_{mks}@f$ of the Roulettes
    framework.

    @param m the first index (order)
    @param k the summation index
    @param s the second index
    @return the integral of
    @f$\\sin^k\\phi\\cos^{m-k+1}\\phi\\cos(s\\phi)@f$ over
    @f$[-\\pi,\\pi]@f$, divided by @f$\\pi@f$
    """
    p = symbols("phi", real=True)
    f = sin(p)**k*cos(p)**(m-k+1)*cos(s*p)
    return sympy.integrate(f,(p,-pi,+pi))/pi
def sfunc(m,k,s):
    """!
    @brief The sine integral @f$s_{mks}@f$ of the Roulettes
    framework.

    @param m the first index (order)
    @param k the summation index
    @param s the second index
    @return the integral of
    @f$\\sin^k\\phi\\cos^{m-k+1}\\phi\\sin(s\\phi)@f$ over
    @f$[-\\pi,\\pi]@f$, divided by @f$\\pi@f$
    """
    p = symbols("phi", real=True)
    f = sin(p)**k*cos(p)**(m-k+1)*sin(s*p)
    return sympy.integrate(f,(p,-pi,+pi))/pi

def zeroth(lens="SIS"):
    """!
    @brief Get the zeroth order data for the given lens model.

    @param lens the lens model name (`SIS`, `SIE`, or `PM`)
    @return the tuple (psi, alpha, beta, x, y) from the
    model-specific psi*() function
    """
    if lens == "SIS":
        return psiSIS()
    if lens == "SIE":
        return psiSIE()
    if lens == "PM":
        return psiPM()
    raise "Unknown lens model"

def ampWrite(alphabeta,f):
    """!
    @brief Write the amplitudes to the given file object.

    Each pair @f$(m,s)@f$ is written on one line with four
    colon-separated fields `m:s:alpha:beta`.

    @param alphabeta dict of (m, s) -> (alpha, beta) pairs
    @param f the file object to write to
    """
    for (m,s) in alphabeta.keys():
            alpha,beta = alphabeta[(m,s)]
            res = f'{m}:{s}:{alpha}:{beta}'
            print ( f'{m}:{s}' )
            f.write(str(res) + '\n')
    f.close()
def ampPrint(alphabeta,fn=None):
    """!
    @brief Write the amplitudes to a file, or to standard output.

    @param alphabeta dict of (m, s) -> (alpha, beta) pairs
    @param fn optional file name; standard output is used when
    omitted
    """
    if fn is None:
        ampWrite(alphabeta,sys.stdout)
    else:
        print( "ampPrint" )
        # newline="\n": generator output must be LF on every
        # platform (issue #294) - the byte-exact regression
        # baselines are LF.
        with open(fn, 'w', newline="\n") as f:
            print( "Opened file", fn ) 
            ampWrite(alphabeta,f)


def latex(x): 
    """!@brief Simplify the expression and return it as LaTeX."""
    return sympy.latex(sympy.simplify(x))
def texPrint(alphabeta,fn,latex=latex,opt="12pt,paper=a4"):
    """!
    @brief Write the amplitudes to a LaTeX document.

    Each amplitude is rendered as a displayed equation.

    @param alphabeta dict of (m, s) -> (alpha, beta) pairs
    @param fn the output file name
    @param latex the function converting an expression to LaTeX
    @param opt the document class options
    """
    print( "texPrint" )
    with open(fn, 'w', newline="\n") as f:
        print( "Opened TeX file", fn ) 
        f.write( "\\documentclass["+opt+"]{scrartcl}\n" )
        f.write( "\\usepackage{amsmath}\n" )
        f.write( "\\usepackage[margin=5mm]{geometry}\n" )
        f.write( "\\begin{document}\n" )
        for (m,s) in alphabeta.keys():

            alpha,beta = alphabeta[(m,s)]
            f.write( f"$$\\alpha_{{{s}}}^{{{m}}} = {latex(alpha)}$$\n" )
            f.write( f"$$\\beta_{{{s}}}^{{{m}}} = {latex(beta)}$$\n" )
        f.write( "\\end{document}\n" )
        f.close()
