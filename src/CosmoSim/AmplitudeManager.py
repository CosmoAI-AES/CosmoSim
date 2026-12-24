#! /usr/bin/env python3
# (C) 2023-24: Hans Georg Schaathun <georg@schaathun.net>

"""!
@brief Manager for Amplitudes objects holding the symbolic formulas
for roulette amplitudes loaded from text files.

This module exists to make sure that each file is loaded only once,
so that the suspected memory leak in symengine is minimised.  The
default amplitude files shipped with the package are also resolved
here (pm50.txt, sis50.txt, and sie10.txt).

@ingroup python_package
"""

from .CosmoSimPy import Amplitudes
from .Dictionary import *
import os

_amp = {}

def getPathFN(fn):
    """!
    @brief Get the absolute path name for a file given relative to
    the location of this module.

    @param fn file name relative to the package directory
    @return the absolute path
    """
    dir = os.path.dirname(os.path.abspath(__file__))
    return  os.path.join( dir, fn )

def getPointMassAmplitudes():
    """!@brief Get the default Amplitudes object for PointMass (pm50.txt)."""
    return getAmplitudes( getPathFN( "pm50.txt" ) )

def getSISAmplitudes():
    """!@brief Get the default Amplitudes object for SIS (sis50.txt)."""
    return getAmplitudes( getPathFN( "sis50.txt" ) )

def getSIEAmplitudes():
    """!@brief Get the default Amplitudes object for SIE.

    The term-table format (sie15.tbl, written by
    ``CosmoSim.Roulettes.sietables``) is preferred: it carries the same data
    without any expression parsing or compilation, so it loads
    in milliseconds instead of minutes.  The shipped expression
    file (sie10.txt) is the fallback and remains the format
    consumed by the symbolic test machinery.
    """
    fn = getPathFN( "sie15.tbl" )
    if not os.path.exists( fn ):
        fn = getPathFN( "sie10.txt" )
    return getAmplitudes( fn )

def getAmplitudesByMode( mode ):
    """!
    @brief Get the default Amplitudes object for the given lens mode.

    @param mode the lens mode (PsiSpec value)
    @return the shared Amplitudes object for the mode
    @throws RuntimeError if the mode has no default amplitude file
    """
    if mode == PsiSpec.PM:
        return getPointMassAmplitudes()
    elif mode == PsiSpec.SIS:
        return getSISAmplitudes()
    elif mode == PsiSpec.SIE:
        return getSIEAmplitudes()
    else:
        raise RuntimeError( "[getAmplitudesByMode] No such lens model" )

def getAmplitudes(filename):
    """!
    @brief Get an Amplitudes object created from the given file.

    The object is cached, so that each file is loaded and compiled
    only once per process.

    @param filename path of the amplitude file
    @return the (cached) Amplitudes object
    """
    if not filename in _amp:
        _amp[filename] = Amplitudes(filename)
    return _amp[filename]

