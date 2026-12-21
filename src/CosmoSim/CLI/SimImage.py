# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>

"""!
@brief Simulation of a single image and extraction of image metadata.

The SimImage class combines the factories from Generators with the
GenericSim driver, and provides the metadata (including the roulette
amplitudes) for the dataset output.

@ingroup cli
"""

import cv2 as cv
import sys
import os
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

from ..Image import crop, annotatePoint, annotateCircle
from .. import Image as csimg
from .. import getMS

from .Generators import getSimulator, getLens, getSource
from .Parser import RouletteParser

from .Simulator import GenericSim
from .Arguments import Parameters

class SimImage(GenericSim):
    """!
    @brief This class simulates a single image.

    Once the simulation has been run, various kinds of image and
    metadata can be retrieved from the object.

    @param param the Parameters object with the simulation settings
    """
    def __init__(self,param,**kw):
        """!
        @brief Construct and run the simulation.

        In the present implementation, all the parameters must be
        passed as a `Parameters` object.  The settings cannot be
        updated in an existing instance.
        """
        super().__init__(param,**kw)
        if self.verbose: print( f"[SimImage] init (verbose={self.verbose}) ..." )
        self.initSim()
        self.runSim()
    def getXiOffset(self,centrepoint):
        """!
        @brief The reference point @f$\\nu@f$ relative to the given
        centre point.

        @param centrepoint the centre point as an (x, y) pair
        @return the offset of the apparent position from
        centrepoint
        """
        nu = self.sim.getNu()
        a = np.array(nu)
        return ( a[0] - centrepoint[0], a[1] - centrepoint[1] )

    def getData(self,precision=None,fn=None,verbose=None):
        """!
        @brief Get the data generated from the simulation,
        particularly the roulette amplitudes.

        The amplitudes are anchored at the apparent position
        (xireference mode, the default) or at the centre point,
        depending on the `xireference` parameter.  With @a precision,
        the amplitudes are re-evaluated from the amplitudes file with
        RouletteParser in arbitrary precision, instead of using the
        values from the lens.

        @param precision optional number of digits for the
        high-precision amplitude evaluation
        @param fn optional amplitudes file for the high-precision
        evaluation
        @param verbose verbosity level for debug output
        @return the metadata as a pandas `Series` object
        """
        if verbose is None: verbose = self.verbose
        sim = self.sim
        if self.param.get( "centred" ):
            centrepoint = self.centrepoint
        else:
            centrepoint = (0,0)
        maxm = self.param.get( ( "simulator", "nterms" ), 10 )
        xireference = self.param.get( "xireference", True )

        releta = np.array(sim.getRelativeEta(centrepoint[0],centrepoint[1]))
        if xireference:
            # The amplitudes are anchored at the apparent position, where
            # the corresponding source point coincides with the source
            # centre by definition; the offset is zero.
            offset = np.array(sim.getOffset())
        else:
            # In no-xireference mode the amplitudes are anchored at
            # centrepoint.  The offset between the corresponding source
            # point and the actual source centre has to be evaluated at
            # the same point; it is required by the resimulator to
            # place the source (cf. Resim.initSim).
            gx = self.lens.psiXvalue(centrepoint[0],centrepoint[1])
            gy = self.lens.psiYvalue(centrepoint[0],centrepoint[1])
            eta = np.array(sim.getEta())
            offset = np.array(centrepoint) - np.array([gx,gy]) - eta
        if verbose: print( f"[getData] offset={offset}, centre={centrepoint}" )

        xioffset = self.getXiOffset(centrepoint)
        if verbose>1:
            print( f"[xireference={xireference}] nterms={maxm}, precision={precision}" )
        if precision is None:
            if xireference:
                ab = self.getAlphaBetas(maxm)
            else:
                ab = self.getAlphaBetas(maxm,pt=centrepoint)
        else:
            if xireference:
                xi = sim.getNu()
            else:
                xi = centrepoint
            if fn is None:
                fn = self.getAmplitudeFile() 
            g = self.param.get( ( "lens", "einsteinradius" ) )
            rp = RouletteParser( fn, g=g, verbose=self.verbose )
            ab = rp.getAlphaBetas(xi,maxm=maxm)

        r1 = pd.Series(
                { "filename" : self.param.get( "filename" )
                , "source" : self.param.get( "source" )
                , "x" : self.param.get( "x" )
                , "y" : self.param.get( "y" )
                , "sigma" : self.param.get( "sigma" )
                , "sigma2" : self.param.get( "sigma2" )
                , "theta" : self.param.get( "theta" )
                , "luminosity" : self.param.get( "luminosity" )
                , "n_sersic" : self.param.get( "n_sersic" )
                , "lensX" : -centrepoint[0]
                , "lensY" : -centrepoint[1]
                , "centreX" : centrepoint[0]
                , "centreY" : centrepoint[1]
                , "reletaX" : releta[0]
                , "reletaY" : releta[1]
                , "offsetX" : offset[0]
                , "offsetY" : offset[1]
                , "xiX" : xioffset[0]
                , "xiY"  : xioffset[1]
                } )
        r1 = pd.concat( [ r1, ab ] )
        r1.name = self.param.get( "filename" )

        if verbose > 1:
            print( f"New row (verbosity={verbose})" )
            print( r1 )
        return r1
    def initSim(self):
        """!
        @brief Initialise the simulator, using the settings from the
        `param` attribute.

        The source, lens, and simulator are created by the factory
        functions in Generators, and the source position is set from
        the `x`/`y` or `x`/`phi` parameters.
        """
        param = self.param
        self.src = getSource(self.param,verbose=self.verbose)
        self.lens = getLens(self.param,verbose=self.verbose)
        self.sim = getSimulator(self.param,lens=self.lens,source=self.src,
                                verbose=self.verbose)
        if param.get("y") is not None:
            if self.verbose > 1:
                print( "[initSim] XY", param.get( "x" ), param.get( "y" ) )
            self.sim.setXY( param.get( "x" ), param.get( "y" ) )
        elif param.get("phi",None) != None:
            if self.verbose > 1: 
                print( "[initSim] Polar", param.get( "x" ), param.get( "phi" ) )
            self.sim.setPolar( param.get( "x" ), param.get( "phi" ) )

    def getAmplitudeFile(self):
        """!
        @brief Get the amplitudes file name from the parameters.

        @return the value of the `lens.amplitudefile` parameter
        @throws NotImplementedError if no amplitudes file is set
        """
        fn = self.param.get( ( "lens", "amplitudefile" ) )
        if fn is None: 
            raise NotImplementedError( "Not implemented lookup of default amplitudes file." )
        return fn
    def getAlphaBetas(self,maxm=10,pt=None):
        """!
        @brief Get the roulette amplitudes for a given point in the
        source plane.

        The amplitudes are read from the cache of the lens (when no
        point is given) or evaluated at the given point via the
        Python-friendly lens methods.

        @param maxm the highest order @f$m@f$ to include
        @param pt optional point as an (x, y) pair; the cached
        amplitudes are used when omitted
        @return a pandas Series with the amplitudes as
        `alpha[m][s]` and `beta[m][s]` fields
        """
        if self.verbose>1:
            print ( "[getAlphaBetas] pt=", pt, "in Planar Co-ordinates"  )
        if pt is None:
           # RaytraceModel computes the amplitudes lazily; make sure
           # they are cached for the current reference point.  For
           # models that compute them during update() (RouletteModel)
           # this is a no-op.
           self.sim.ensureAlphaBeta()
           ab1 = { f"alpha[{m}][{s}]" : self.lens.getAlphaXi(m,s) 
                   for (m,s) in getMS(maxm) }
           ab2 = { f"beta[{m}][{s}]" : self.lens.getBetaXi(m,s)
                   for (m,s) in getMS(maxm) }
        else:
            (x,y) = pt
            # Scaling is done in getAlpha/getBeta
            ab1 = { f"alpha[{m}][{s}]" : self.lens.getAlphaPy(x,y,m,s)
                    for (m,s) in getMS(maxm) }
            ab2 = { f"beta[{m}][{s}]" : self.lens.getBetaPy(x,y,m,s)
                    for (m,s) in getMS(maxm) }
        return pd.concat( [ pd.Series( ab1 ), pd.Series( ab2 ) ] )

    def getAnnotated(self,
                     critical=(128,128,64),
                     centrePoint=(255,64,64),
                     xiOffset=(64,64,255),
                     convergenceRing=(64,64,255),
                     actualPosition=None,
                     centred=None,cropsize=None):
        """!
        @brief Get an image with annotations showing key points and
        the convergence ring.

        The critical curve, the centre point, the offset of the
        reference point, and the convergence ring can each be
        drawn in a configurable colour; passing None for a colour
        disables the corresponding annotation.

        @param critical colour for the critical curve overlay
        @param centrePoint colour for the centre point marker
        @param xiOffset colour for the reference point offset marker
        @param convergenceRing colour for the convergence ring
        @param actualPosition colour for the actual source position
        marker
        @param centred not implemented; must be None
        @param cropsize crop the annotated image to this size
        @return the annotated image as a numpy array
        @throws NotImplementedError if the centred option is used
        """
        if centred is not None:
            raise NotImplementedError("centred option for getAnnotated() is not implemented yet.")
        im = self.getDistortedImage( )
        if critical is not None:
            crit = np.array( self.sim.getCritical() )
            crit = crit.astype( np.float64 )
            crit /= 255
            r,g,b = critical
            crit = np.dstack( [ crit*r, crit*g, crit*b ] )
            crit = crit.astype( np.uint8 )
            im = csimg.overlay( im, crit )
        
        if centrePoint is not None:
            im = annotatePoint( im, self.centrepoint, colour=centrePoint )
        pt = self.getXiOffset( (0,0) )
        x, y = pt
        if xiOffset is not None:
            im = annotatePoint( im, pt, colour=xiOffset )
        if convergenceRing is not None:
            convradius = np.sqrt( x*x + y*y )
            im = annotateCircle( im, pt, radius=convradius, colour=( 64, 64, 255 ) )
        if actualPosition is not None:
            eta = np.array( self.sim.getEta() )
            im = annotatePoint( im, eta, colour=actualPosition )
        if cropsize is None:
            cropsize = self.param.get( "cropsize" )
        if cropsize:
            im = crop(im,int( cropsize ), verbose=self.verbose  )
        return im
