# (C) 2026: Hans Georg Schaathun <georg@schaathun.net> 

"""!
@brief Factory functions for source objects.

The factory getSource() builds the source model selected by the
`source` parameter, using the model identifier dictionaries from
Dictionary.

@ingroup python_package
"""

from . import CosmoSimPy as cs
from .Dictionary import *
import numpy as np
import os


def getSourceFileName():
    """!
    @brief Get the file name of the built-in image source.

    @return the absolute path of the `einstein.png` image shipped
    with the package
    """
    dir = os.path.dirname(os.path.abspath(__file__))
    return( os.path.join( dir, f"einstein.png" ) )

def getSource(param,verbose=1):
    """!
    @brief Factory function to create a Source object given the
    parameter list.

    The source model is selected by the `source` parameter, looked up
    in sourceDict; the light profile (`lightprofile`) is looked up in
    lightProfileDict.  If the source string contains a slash, it is
    interpreted as a source constellation specification and built by
    makeSourceConstellation() instead.

    @param param the parameters, either a flat dict, a CSV row, or a
    Parameters object
    @param verbose verbosity level for debug output
    @return a CosmoSimPy source object
    @throws Exception if the source model is unknown
    """
    size = int( param.get( "imagesize" ) )
    src = param.get("source")
    ltprf0 = param.get( "lightprofile", None )
    if verbose:
        print( f"[getSource] src={src}, ltprf0={ltprf0}, verbose={verbose}" )
    if src.find("/") < 0:
       mode = sourceDict[src]
       if ltprf0 is None:
           ltprf = lightProfileDict.get( src, LightProfileSpec.Gaussian ) 
           if verbose > 1: print( "[getSource] Lightprofile:", src, ltprf )
       else:
           ltprf = lightProfileDict.get( ltprf0, LightProfileSpec.Gaussian ) 
           if verbose > 1: print( "[getSource] Lightprofile:", ltprf0, ltprf )
       if mode == sourceDict.get( "Spherical" ):
           nsersic = float(param.get("n_sersic",4))
           luminosity = float(param.get("luminosity",10))
           r = SphericalSource( size, float(param.get( "sigma" )),
                               nsersic, luminosity, ltprf=ltprf,
                               verbose=verbose)
       elif mode == sourceDict.get( "Ellipsoid" ):
           r = cs.EllipsoidSource( size, float(param.get( "sigma" )),
                   float(param.get( "sigma2" )),
                   float(param.get( "theta" ))*np.pi/180, 
                   ltprf,
                   float(param.get( ("source","luminosity" ),20) ),
                   float(param.get( ("source","n_sersic" ),4) ),
                   )
       elif mode == sourceDict.get( "Triangle" ):
           r = cs.TriangleSource( size, float(param.get( "sigma" )),
                   float(param.get( "theta" ))*np.pi/180 )
       elif mode == sourceDict.get( "Image (Einstein)" ):
           r = cs.ImageSource( size, getSourceFileName( ) )
       else:
           raise Exception( "Unknown Source Mode" )
    else:
        from .CLI.Generators import makeSourceConstellation
        r = makeSourceConstellation(src,size)
        if verbose:
            print( "[getSource] - makeSourceConstellation() has returned" )
    if verbose>1:
        print( "getSource() returns" )
    return r 

class SphericalSource(cs.SphericalSource):
    """!
    @brief Python wrapper for the C++ SphericalSource.

    This is a wrapper around the C++ class to provide default
    arguments to the constructor.

    @param size image size (the image is size x size pixels)
    @param sigma standard deviation (Gaussian) or effective radius
    (Sersic) of the light profile
    @param idx Sersic index (default 0)
    @param lum total luminosity (default 0)
    @param ltprf the light profile to use
    @param verbose verbosity level for debug output
    """
    def __init__( self, size, sigma, idx=0, lum=0,
                 ltprf=LightProfileSpec.Gaussian,
                 verbose=1 ):
        super().__init__( size, sigma, idx, lum, ltprf )
        if verbose: print( "[SphericalSource] constructor done" )

