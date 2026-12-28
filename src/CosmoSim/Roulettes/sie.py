#! /usr/bin/env python3
# (C) 2024: Hans Georg Schaathun <georg@schaathun.net>

"""!
@brief Symbolically compute the derivatives and the roulette
amplitudes of the lens potential of the SIE lens.

This is the legacy implementation, used until v3.3.  The
computation is organised in three stages of worker processes:

1. firstworker() differentiates the potential recursively
   (Theorem 2 of the Roulettes framework);
2. secondworker() rotates the derivatives into the lens frame;
3. thirdworker() combines the derivatives into the amplitudes
   @f$\\alpha_{m,s}@f$ and @f$\\beta_{m,s}@f$ (Theorem 4).

RouletteManager and the workers are reused by other generator
modules; the new `fastsie` module has its own, much faster
thirdworker based on the closed form of the amplitudes.

This module and `fastsie` are deprecated and will be retired in
v3.6.0 (issue #287); the term-table generator `sietables`
replaces them for SIE amplitude data.

- `n` is the maximum number of terms
- `nproc` is the number of threads

@ingroup roulettes
"""

import multiprocessing as mp
import sys
import os
import time
import argparse
import traceback

import sympy
from .libamplitudes import *
from sympy import symbols, diff, sin, cos, asin, atan2, asinh, binomial

def firstworker(q,resDict,maxm=6):
    """!
    @brief Computes the next partial derivatives of psi.

    The function takes the order to be computed from the queue `q`,
    and submits new jobs for the subsequent order if required.

    This is stage one of the pipeline, implementing the recursion of
    Theorem 2: jobs carry tuples (i, j, psi, x, y) and the worker
    differentiates with respect to x (i > 0) or y (i = 0).

    @param q the job queue
    @param resDict shared dict receiving the derivatives
    @param maxm the maximum order to compute
    """
    print ( os.getpid(),"working" )
    while True:
        i,j,psi,x,y = q.get(True)   # Blocks until there is a job on the queue
        if i == 0:
           res = sympy.simplify( diff( psi, y ) )
        else:
           res = sympy.simplify( diff( psi, x ) )
        resDict[(i,j)] = res
        if i+j <= maxm:     # Submit jobs for next round
            q.put( (i+1, j, res, x, y) ) 
            if i==0:
               q.put( (0, j+1, res, x, y) ) 
        print( "I.", os.getpid(), i, j )
        q.task_done()     # Tell the queue that the job is complete

        # Note that new jobs are submitted to the queue before 
        # `q.task_done()` is called.  Hence the queue will not be
        # empty if the current job should spawn new ones. 
    print ( "I.", os.getpid(),"returning" )
def secondworker(q,psidiff,diff1,vars):
    """!
    @brief Stage two of the pipeline: rotate the derivatives into
    the lens frame.

    Jobs are (m, n) index pairs; each derivative is rewritten in the
    rotated coordinates using the binomial expansion, and stored in
    `psidiff`.

    @param q the job queue of (m, n) pairs
    @param psidiff shared dict receiving the rotated derivatives
    @param diff1 the unrotated derivatives from firstworker()
    @param vars the (x, y) symbols
    """
    print ( "secondworker", os.getpid(),"working" )
    theta = symbols("p",real=True)
    x,y = vars
    x1,y1 = symbols("x1 y1",real=True)
    while True:
        item = q.get()   # blocks until a job or a None sentinel is available
        if item is None: break
        m,n = item
        res = sum( [
                  binomial( m, i )*
                  binomial( n, j )*
                  cos(theta)**(m-i+j)*
                  sin(theta)**(n-j+i)*
                  (-1)**i
                  * diff1[(m+n-i-j,j+i)]
                  for i in range(m+1) for j in range(n+1) ] ) 
        res = res.subs([ ( x, x1 ), ( y, y1 ) ])
        res = res.subs([ ( x1, cos(theta)*x+sin(theta)*y ),
                   ( y1, -sin(theta)*x+cos(theta)*y ) ] )
        # res = sympy.expand( res )  # This is too slow
        # res = sympy.simplify( res )  # This is too slow
        print( "II.", os.getpid(), m, n )
        psidiff[(m,n)] = res
    print ( "II.", os.getpid(),"returning" )
def cworker(q,psidiff,diff1,vars):
    """!
    @brief Circular variant of secondworker(), for the symmetric
    (circular) lens.

    @param q the job queue of (m, n) pairs
    @param psidiff shared dict receiving the derivatives
    @param diff1 the derivatives from firstworker()
    @param vars the (x, y) symbols
    """
    print ( "cworker", os.getpid(),"working" )
    x,y = vars
    while True:
        item = q.get()   # blocks until a job or a None sentinel is available
        if item is None: break
        m,n = item
        res = sum( [
                  binomial( m, i )*
                  binomial( n, j )*
                  1**(m-i+j)*
                  0**(n-j+i)*
                  (-1)**i
                  * diff1[(m+n-i-j,j+i)]
                  for i in range(m+1) for j in range(n+1) ] ) 
        res = sympy.expand( res )    # This is too slow
        # res = sympy.simplify( res )  # This is too slow
        print( "II. (circular)", os.getpid(), m, n )
        psidiff[(m,n)] = res
    print ( "II. (circular)", os.getpid(),"returning" )

def thirdworker(q,ampdict,indict, var=[] ):
    """!
    @brief Stage three of the pipeline: compute the amplitudes
    @f$\\alpha_{m,s}@f$ and @f$\\beta_{m,s}@f$ from the rotated
    derivatives (Theorem 4).

    Jobs are (m, s) index pairs; the results are collected in
    `ampdict`.

    @param q the job queue of (m, s) pairs
    @param ampdict shared dict receiving the amplitudes
    @param indict the rotated derivatives from secondworker()
    @param var the symbols to collect the terms by
    """
    print ( os.getpid(),"working" )
    while True:
        item = q.get()   # blocks until a job or a None sentinel is available
        if item is None: break
        m,s = item
        try:
            a = - sympy.collect( sum( [
                      binomial( m, k ) *
                      ( cfunc(m,k,s)*indict[(m-k+1,k)]
                      + cfunc(m,k+1,s)*indict[(m-k,k+1)] )
                      for k in range(m+1) ] ),
                      var )
            b = - sympy.collect( sum( [
                      binomial( m, k ) *
                      ( sfunc(m,k,s)*indict[(m-k+1,k)]
                      + sfunc(m,k+1,s)*indict[(m-k,k+1)] )
                      for k in range(m+1) ] ),
                      var )
            if s == 0:
                   a /= 2
            print( "III (Chris).", os.getpid(), m, s )
            sys.stdout.flush()
            ampdict[(m,s)] = (a,b)
        except Exception:
            # Report the failure and carry on with the next job; the
            # manager verifies at the end that every (m,s) was computed.
            print( "III. FAILED on", (m,s), "-", os.getpid() )
            traceback.print_exc()
            sys.stdout.flush()
    print ( "III.", os.getpid(),"returning" )
    sys.stdout.flush()

class RouletteManager():
    """!
    @brief Manages the three-stage pipeline of worker processes
    generating the Roulette amplitudes for a lens.

    @param psivec optional zeroth order data; the SIE potential is
    used when omitted
    @param secondworker the stage two worker (circular lenses use
    cworker instead)
    @param thirdworker the stage three worker
    """
    def __init__(self,psivec=None,secondworker=secondworker,thirdworker=thirdworker):
       self.mgr = mp.Manager()      
       if psivec == None:
           self.psivec = psiSIE()
       else:
           self.psivec = psivec
       self.secondworker = secondworker
       self.thirdworker = thirdworker

    def getDict(self,n=50,nproc=None):
        """!
        @brief Stage one: compute the partial derivatives of the
        potential recursively.

        @param n the maximum order
        @param nproc the number of worker processes
        @return a shared dict of (i, j) -> derivative
        """
        q = mp.JoinableQueue()  # Input queue.  It is joinable to control completion.
        resDict = self.mgr.dict()     # Output data structure

        # Get and store the initial case m+s=1
        (psi,a,b,x,y) = self.psivec
        self.vars = x,y
        resDict[(0,0)] = psi
    
        # Submit first round of jobs
        q.put( (1,0,psi,x,y) )
        q.put( (0,1,psi,x,y) )

        # Create a pool of workers to process the input queue.
        with mp.Pool(nproc, firstworker,(q,resDict,n,)) as pool: 

            q.join()   # Block until the input jobs are completed
            print( "I getDict() joined queue" )

        self.diff1 = resDict

        print( "I getDict returns" )
        sys.stdout.flush()
        return resDict, x, y
    def getDiff(self,n,nproc):
        """!
        @brief Stage two: rotate the derivatives into the lens
        frame.

        @param n the maximum order
        @param nproc the number of worker processes
        @return a shared dict of (m, n) -> rotated derivative
        """
        q = mp.Queue()          # Input queue
        psidiff = self.mgr.dict()     # Output data structure

        for k in self.diff1.keys():
           q.put( k )
        # One None sentinel per worker, so that workers keep running
        # until they are explicitly told to stop instead of exiting on
        # a transiently empty queue and losing remaining jobs.
        for _ in range(nproc):
           q.put( None )
        # All jobs are submitted before the Pool starts
        pool = mp.Pool(nproc, self.secondworker,(q,psidiff,self.diff1,self.vars))

        pool.close()
        pool.join()

        # Verify that every job was actually computed
        missing = [ k for k in self.diff1.keys() if k not in psidiff ]
        if missing:
            raise RuntimeError( "getDiff: derivatives were not computed for "
                  + str( sorted(missing) ) )

        self.psidiff = psidiff

        print( "II. getDiff returns")
        sys.stdout.flush()
        return psidiff
    def getAmplitudes(self,n,nproc):
        """!
        @brief Run all three stages and return the amplitudes.

        @param n the maximum order
        @param nproc the number of worker processes
        @return a shared dict of (m, s) -> (alpha, beta) pairs
        """

        start = time.time()
        self.getDict(n,nproc)
        print( "Time spent:", time.time() - start)

        self.getDiff(n,nproc)
        print( "Time spent:", time.time() - start)

        q = mp.Queue()         # Input queue
        rdict = self.mgr.dict()     # Output data structure
        rdict[(0,1)] = (-self.psidiff[1,0],
                        -self.psidiff[0,1] )

        expected = [ (m,s) for m in range(1,n+1)
                    for s in range((m+1)%2,m+2,2) ]
        for (m,s) in expected:
            q.put((m,s))
        # One None sentinel per worker, so that workers keep running
        # until they are explicitly told to stop instead of exiting on
        # a transiently empty queue and losing remaining jobs.
        for _ in range(nproc):
            q.put( None )
        pool = mp.Pool(nproc, self.thirdworker,(q,rdict,self.psidiff,self.vars))

        pool.close()
        pool.join()

        # Verify that every amplitude was actually computed
        missing = [ ms for ms in expected if ms not in rdict ]
        if missing:
            raise RuntimeError( "getAmplitudes: no amplitudes were computed "
                  "for " + str( sorted(missing) ) )

        print( "III getAmplitudes returns" )
        sys.stdout.flush()
        self.rdict = rdict
        print( "Time spent:", time.time() - start)
        return rdict


def main(f=thirdworker):
    """!
    @brief The entry point of the SIE amplitudes generator.

    Parses the command line, runs the RouletteManager pipeline, and
    writes the amplitudes to the output file (`--output`) and/or a
    LaTeX document (`--tex`).

    @param f the stage three worker to use
    """
    print( "Warning: CosmoSim.Roulettes.sie (the SIE expression "
           "generator) is deprecated and will be retired in "
           "v3.6.0 (issue #287).  Use "
           "`python -m CosmoSim.Roulettes.sietables` to generate "
           "SIE amplitude data.", file = sys.stderr )
    parser = argparse.ArgumentParser(description='Generate roulette amplitude formulæ for CosmoSim.')
    parser.add_argument('n', metavar='N', type=int, nargs="?", default=50,
                    help='Max m (number of terms)')
    parser.add_argument('nproc', type=int, nargs="?",
                    help='Number of processes.')
    parser.add_argument('--output', help='Output filename')
    parser.add_argument('--diff', default=False,action="store_true",
                    help='Simply differentiate psi')
    parser.add_argument('--lens', default="SIE",
                    help='Lens model')
    parser.add_argument('--circular', default=False,action="store_true",
                    help='Circular (symmetric) lens')
    parser.add_argument('--tex', 
                    help='TeX output file')
    args = parser.parse_args()

    n = args.n
    if args.nproc is None: 
        nproc = n
    else:
        nproc = args.nproc
    print( f"Using {nproc} CPUs" )

    psivec = zeroth( args.lens )
    
    if args.circular:
        mgr = RouletteManager( psivec=psivec,secondworker=cworker,thirdworker=f )
    else:
        mgr = RouletteManager( psivec=psivec,thirdworker=f )
    alphabeta = mgr.getAmplitudes(n,nproc )

    if args.output:
       ampPrint(alphabeta,args.output)
    if args.tex:
       texPrint(alphabeta,args.tex,latex=sympy.latex,opt="10pt,paper=a0,landscape")
    print( "sieamplitudes.py: completing" )

if __name__ == "__main__":
    # The pool workers are callables defined in this module, and the
    # pool initialisers take raw multiprocessing queues, so the
    # workers must inherit the parent process: the fork start method
    # is required.  Pin it explicitly - Python 3.14 changed the
    # default to forkserver on Linux and spawn on macOS, where the
    # workers cannot resolve the __main__-qualified references and
    # the pool deadlocks.  On Windows (spawn only) this raises
    # ValueError instead of hanging.
    mp.set_start_method("fork", force=True)
    main()
