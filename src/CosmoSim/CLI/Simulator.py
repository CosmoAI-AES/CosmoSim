#! /usr/bin/env python3
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>

"""!
@brief Abstract simulator class to manage bulk image generation.

Different subclasses are required for different backend simulators,
like `RouletteRegenerator` and `CosmoSim`.  The `GenericSim`
superclass contains shared methods.

Subclasses should override the constructor, calling the superclass
constructor first and `initSim()` last.  In the middle, the
`self.sim` must be set with a backend simulator.

The `initSim` method reconfigures the backend simulator, and
generates the distorted image.  Since the object retains much of
the simulation data, extensive information and annotated images
may be retrieved as well.

@ingroup cli
"""

import cv2 as cv
import sys
import os
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

from .. import setDebug
from ..Image import centreImage, drawAxes, crop, annotatePoint, annotateCircle, translateImage, overlay
from .Arguments import CosmoParser, Parameters

class GenericSim:
    """!
    @brief This is a generic superclass for shared methods.

    It holds the parameter object, the backend simulator, and the
    simulated image, and provides the methods to run the simulation
    and retrieve images and metadata.

    @param param the Parameters object; a default object is created
    if omitted
    @param outcols columns to include in the metadata output
    @param verbose verbosity level for debug output
    """
    def __init__(self,param=None,outcols=None,verbose=1):
        """!
        @brief Normally the constructor should be overridden, calling
        the superclass constructor first and `initSim()` last.
        """
        if verbose is None: verbose=1
        self.verbose = verbose
        setDebug( verbose )
        if verbose > 1: print( f"[GenericSim] init (verbose={verbose}) ..." )
        sys.stdout.flush()

        self.outcols = outcols

        if param is None: 
            if verbose: print( "[GenericSim] No parameters given. Using defaults" )
            param = Parameters()
        self.param = param
        if self.verbose > 2:
            print( "[GenericSim]", self.param )

        if self.verbose > 2:
            print( "[GenericSim] xireference =", self.param.get( "xireference" ) )
    def runSim(self):
        """!
        @brief Run the simulator in the present state.

        The distorted image is updated, and the centre of luminence
        is computed for later use by getImage().
        """
        self.sim.update()
        self.image = self.getDistortedImage( )

        (self.centreimage,self.centrepoint) = centreImage(self.image)
        if self.verbose>1: 
            print( "[Simulator] Centre Point",
                f"({self.centrepoint[0]:.2f},{self.centrepoint[1]:.2f})",
                "(Centre of Luminence in Planar Co-ordinates)" )

    def getDistortedImage(self):
        """!
        @brief Get the distorted image from the simulator.

        @return the distorted image as a numpy array
        """
        im = np.array(self.sim.getDistorted(),copy=False)
        if len(im.shape) > 2 and im.shape[-1] == 1:
            im.shape = im.shape[:2]
        self.image = im
        return  im
    def getActualImage(self,caustics=None):
        """!
        @brief Get the actual (undistorted) source image.

        Reference lines are added if requested by the `reflines`
        parameter, and the caustics may be drawn on the source
        image in a colour of choice.

        @param caustics colour (B, G, R) for the caustics overlay,
        or None to return the source image unannotated
        @return the source image as a numpy array
        """
        param = self.param
        try:
           im = self.sim.getActualImage( reflines=param.get( "reflines" ) )
        except:
           im = np.array( self.sim.getActual() )
           if self.verbose: print( "actual image", type(im) )
           if im.shape[2] == 1 : im.shape = im.shape[:2]
        if caustics is not None:
           # The caustics live in the source plane, so they are
           # drawn on the source image.  The mask is the twin of
           # the critical-curve mask that getAnnotated() overlays
           # on the distorted image, and is overlaid in the
           # requested colour the same way.
           mask = np.array( self.sim.getCaustics() )
           if mask.shape[:2] != im.shape[:2]:
              mask = cv.resize( mask, (im.shape[1], im.shape[0]) )
           mask = mask.astype( np.float64 )
           mask /= 255
           b, g, r = caustics
           mask = np.dstack( [ mask*b, mask*g, mask*r ] )
           mask = mask.astype( np.uint8 )
           im = overlay( im, mask )
        return im
    def getActual(self):
        """!
        @brief Write the source image to file.

        The file name is the same as for saveImage(), prefixed with
        `actual-`.
        """
        param = self.param
        # Use the same file name as saveImage(), prefixed with 'actual-'
        name = os.path.splitext( str( param.get( ( "management", "filename" ), "test.png" ) ) )[0]
        fn = os.path.join(param.get("directory"),"actual-" + str(name) + ".png" ) 
        im = self.getActualImage()
        cv.imwrite(fn,im)

    def getImage(self,centred=None,cropsize=None,reflines=None,verbose=None):
        """!
        @brief Get the simulated image with the requested
        post-processing applied.

        @param centred centre the image on the centre of luminence;
        defaults to the `centred` parameter
        @param cropsize crop the image to this size; defaults to the
        `cropsize` parameter
        @param reflines draw an axis cross on the image; defaults to
        the `reflines` parameter
        @param verbose verbosity level for debug output
        @return the post-processed image as a numpy array
        """
        if verbose is None: verbose = self.verbose
        if centred is None:
            centred = self.param.get( "centred" )
            if verbose: print( "[getImage] centring from parameters:", centred )
        if reflines is None:
            reflines = self.param.get( "reflines" )
        if centred:
            im = self.centreimage.copy()
        else:
            im = self.image.copy()
        if cropsize is None:
            cropsize = self.param.get( "cropsize" )
        if cropsize:
            im = crop(im,int( cropsize ), verbose=self.verbose  )
        if reflines:
            drawAxes(im)
        return im
    def saveImage(self):
        """!
        @brief Save the simulated image to file.

        The file name is taken from the `management.filename`
        parameter, relative to the `dataset.directory` parameter if
        that is set.
        """
        im = self.getImage()
        fn = self.param.get( ( "management", "filename" ), "test.png" )
        dir = self.param.get( ( "dataset", "directory" ) )
        if dir is not None:
            fn = os.path.join(dir, fn )
        if self.verbose: print( "[saveImage] saving to", fn)
        cv.imwrite(fn,im)
