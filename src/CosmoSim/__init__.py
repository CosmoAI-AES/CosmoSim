# (C) 2022-26: Hans Georg Schaathun <georg@schaathun.net> 

"""!
@brief The CosmoSim Python package: a streamlined API on top of the
C++ core.

The package comprises several components, including scripts, a GUI,
and the API.  The root module provides wrappers around most of the
C++ classes, to make the Python API more streamlined, and re-exports
the parameters of the C++ types (Dictionary) and the Parameters
class used throughout the package.

@ingroup python_package
"""

from . import CosmoSimPy as cs

from .CLI import Arguments

Parameters = Arguments.Parameters
setDebug = cs.setDebug

__version__ = "3.5.0b2"

def getMS(minm,maxm=None):
    """!
    @brief List the Roulette index pairs @f$(m,s)@f$ for orders
    @a minm to @a maxm.

    Only the admissible pairs are included, where @f$m@f$ is the
    order, @f$s@f$ has the same parity as @f$m@f$, and
    @f$0 < s \\le m+1@f$.

    @param minm the lowest order @f$m@f$ if maxm is given;
    otherwise the highest order (and the lowest is 0)
    @param maxm the highest order @f$m@f$ (optional)
    @return a list of @f$(m,s)@f$ index pairs
    @throws RuntimeError if minm is None
    """
    if minm is None:
        raise RuntimeError( "None argument to getMS()." )
    if maxm is None:
        maxm = minm
        minm = 0
    return [ (m,s) for m in range(minm,maxm+1)
                                    for s in range(1-m%2,m+2,2) ]
