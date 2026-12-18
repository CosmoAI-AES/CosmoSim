# (C) 2022-26: Hans Georg Schaathun <georg@schaathun.net> 

"""!
@brief The simulator back end object used by the GUI.

The CosmoSim class wraps the C++ simulator models and manages the
worker thread that recalculates the images when the parameters
change.

@ingroup gui
"""

from .. import CosmoSimPy as cs, AmplitudeManager as ampmgr
from ..Sources import *
from ..Lens import *
from ..Dictionary import *
from ..CosmoSimPy import RouletteModel,RaytraceModel
from .. import Image as csimg
import numpy as np
import threading as th
import os, sys
import cv2

class CosmoSim:
    """!
    @brief Simulator for gravitational lensing.

    This wraps the CosmoSim library written in C++.  In particular,
    it wraps functions returning images, to convert the data to 
    numpy arrays.

    @param maxm unused in the present implementation
    @param verbose verbosity level for debug output
    """
    def __init__(self,*a,maxm=50,verbose=1,**kw):
        super().__init__(*a,**kw)
        self.verbose = verbose
        if self.verbose>1: print( f"[CosmoSim] init (verbose={self.verbose}) ..." )

        # Default parameters
        self.bgcolour = 0
        self.imagesize = 512
        self.resolution = self.imagesize
        self._sampling = False

        self.simparam = { "nterms" : 10
             , "maskmode" : False
             } 
        self.lensparam = { "einsteinradius" : 30
             , "ellipseratio" : 0.6
             , "orientation" : 45
             } 
        self.srcparam = { "source" : "Spherical", "sigma" : 10 }

        # Instantiate simulator and objects
        self._sim = None
        self._lens = None
        self._psilens = None
        self._amp = None
        self._src = None
        self.setLensMode( PsiSpec.SIS )
        self.makeSource( )
        self.setModelMode( "Raytrace" )

        # Set up thread management
        self._continue = True
        self.updateEvent = th.Event()
        self.simEvent = th.Event()
        self._simThread = th.Thread(target=self.simThread)
        self._simThread.start()

    # Simulator
    def setModelMode(self,model):
        """!
        @brief Instantiate the simulator using the given model.

        It assumes that the lens and source have already been
        instantiated.

        @param model the model name (`Raytrace` or `Roulette`)
        @throws RuntimeError if the model is invalid
        """
        
        simmode = modelValues[model]
        if self.verbose:
            print( f"[setModelMode ({model})] instantiate new simulator")

        if simmode == ModelSpec.Raytrace:
            sim = RaytraceModel()
        elif simmode == ModelSpec.Roulette:
            sim = RouletteModel()
        else:
            raise RuntimeError( "Invalid simulator mode" )
        self._sim = sim
        self.setSimParameters()
        sim.setLens( self._lens )
        if self.verbose:
            print( f"[setModelMode ({model})] returns")
    def setSimParameters(self, param=None ):
        """!
        @brief Push the simulator parameters (number of terms, mask
        mode, mask radius) to the back end simulator.

        The number of terms is never set higher than the maximum
        order available in the amplitudes file of the current lens.

        @param param the parameter dict; the object attribute is
        used when omitted
        """
        if param is None:
            param = self.simparam 
        else:
            self.simparam = param
        nterms = param.get( "nterms", None ) 
        if nterms is not None:
              maxorder = self.getMaxOrder()
              if maxorder is not None and nterms > maxorder:
                  print( f"[setSimParameters] nterms reduced to {maxorder}"
                      " (highest order in the amplitudes file)" )
                  nterms = maxorder
              self._sim.setNterms( nterms )
        mm = param.get( "maskmode", None ) 
        if mm is not None:
              self._sim.setMaskMode( mm )
        mr = param.get( "maskradius", None )
        if mr is not None:
              self._sim.setMaskRadius( mr )
    def setImageParameters(self, param=None ):
        """!
        @brief Set the image parameters (resolution, background
        colour, image size).

        @param param the parameter dict; the object attribute is
        used when omitted
        """
        self.resolution = param.get( "resolution", self.resolution )
        self.bgcolour = param.get( "bgcolour", self.bgcolour )
        self.imagesize = param.get( "imagesize", self.imagesize )

    # Lens
    def setLensMode(self,lensmode,*a,**kw):
        """!
        @brief Instantiate a new lens of the given mode.

        If a simulator is defined, the new lens is added thereto.

        @param lensmode the lens mode (PsiSpec value)
        @param a unused extra positional arguments
        @param kw unused extra keyword arguments
        @throws RuntimeError if the lens mode is invalid
        """
        if self.verbose:
            print( f"[setLensMode({lensmode})] instantiate" )
        if lensmode == PsiSpec.PM:
            lens = PointMass()
        elif lensmode == PsiSpec.SIS:
            lens = SIS()
        elif lensmode == PsiSpec.SIE:
            lens = SIE()
        else:
            raise RuntimeError( "Invalid lens mode" )
        self._psilens_ = self._psilens # backup to prevent garbage collection
        self._psilens = lens
        self._amp = ampmgr.getAmplitudesByMode( lensmode )
        lens.setAmplitudes( self._amp )
        self.setLensParameters()
        if self._sim is not None:
            if self.verbose:
                print( f"[setLensMode({lensmode})] add lens to simulator" )
            self._sim.setLens( self._lens )
        if self.verbose:
            print( f"[setLensMode({lensmode})] returns" )
    def getMaxOrder(self):
        """
        Get the highest Roulette order available in the amplitudes
        file of the current lens mode.

        Returns None if the order cannot be determined, e.g. if
        CosmoSimPy was built before getMaxOrder() was introduced;
        in that case the number of terms cannot be limited.
        """
        if self._amp is None:
            return None
        try:
            return self._amp.getMaxOrder()
        except AttributeError:
            print( "[CosmoSim] warning: getMaxOrder() is not available in"
                , "CosmoSimPy; the number of terms cannot be limited."
                , "Rebuild the module to enable the limit." )
            return None

    def setLensParameters(self, param=None ):
        """!
        @brief Push the lens parameters (Einstein radius, ellipse
        ratio, orientation) to the lens, and update the sampled lens
        if sampling is enabled.

        @param param the parameter dict; the object attribute is
        used when omitted
        """
        if param is None:
            param = self.lensparam 
            if self.verbose:
                print( "[setLensParameters]", param )
        else:
            self.lensparam = param
            if self.verbose:
                print( "[setLensParameters] new parameters" )
                print( param )
        einsteinradius = param.get( "einsteinradius", None )
        if einsteinradius is not None:
              self._psilens.setEinsteinR( einsteinradius )
        ratio = param.get( "ellipseratio", None ) 
        if ratio is not None:
              self._psilens.setRatio( ratio )
        orientation = param.get( "orientation", None ) 
        if orientation is not None:
              self._psilens.setOrientation( orientation )
        self.setSampled()
        if self.verbose:
            print( "[setLensParameters] returns" )
    def setSampled(self,sampling=None,**kw):
        """!
        @brief Enable or disable the sampled lens.

        If `sampling` is given, the setting is updated.
        Then, if sampling is true, a sampled lens is created.
        The lens attribute is updated; if there is no sampled lens,
        it is set equal to `psilens`.

        @param sampling the new sampling setting; the current
        setting is used when omitted
        @param kw unused extra keyword arguments
        """
        if sampling is None:
            sampling = self._sampling
        else:
            self._sampling = sampling
        _lens_ = self._lens  # Prevent garbage collection
        if sampling:
            size = self.imagesize
            if self.verbose>1: print( f"[initLens] Sampling (imagesize {size})" )
            self._lens = SampledPsiFunctionLens( self._psilens, size )
        else:
            self._lens = self._psilens

    # Source
    def makeSource(self,param=None):
        """!
        @brief Instantiate a new source according to the given
        parameters `param`.

        If a simulator is defined, the new source is added thereto.

        @param param the parameter dict; the object attribute is
        used when omitted
        """
        if param is None:
            param = self.srcparam
        else:
            self.srcparam = param
        if param.get( "imagesize" ) == None:
           param.__setitem__( "imagesize", self.imagesize )
        _src_ = self._src # backup to prevent garbage collection
        self._src = getSource(param,verbose=self.verbose)

    # Source Position
    def setXY(self,x,y):
        """!
        @brief Set the source position using Cartesian coordinates.

        @param x the x-coordinate
        @param y the y-coordinate
        """
        return self._sim.setXY(x,y)
    def setPolar(self,x,y): 
        """!
        @brief Set the source position using polar coordinates.

        @param x the radial distance
        @param y the polar angle in degrees
        """
        return self._sim.setPolar(x,y)


    def close(self):
        """!
        @brief Terminate the worker thread.

        This should be called before terminating the program,
        because stale threads would otherwise block.
        """
        self._continue = False
        self.simEvent.set()
        self._simThread.join()
    def getUpdateEvent(self):
        """!@brief The event set when the simulator has new images."""
        return self.updateEvent
    def maskImage(self,scale=1):
        """!@brief Mask the image outside `scale` times the mask
        radius.

        @param scale the scaling factor for the mask radius
        """
        return super().maskImage( float(scale) )

    def setBGColour(self,s):
        """!@brief Set the background colour (greyscale value).

        @param s the greyscale value
        """
        self.bgcolour = s
    def simThread(self):
        """!
        @brief This function repeatedly runs the simulator when the
        parameters have changed.  It is intended to run in a
        dedicated thread.

        Errors in the simulation (e.g. requesting more Roulette terms
        than the amplitudes file provides) are reported on standard
        output; the thread survives so that the GUI stays responsive.
        """
        while self._continue:
            self.simEvent.wait()
            if self._continue:
               self.simEvent.clear()
               try:
                   _src = self._src
                   self._sim.setSource( _src )
                   self._sim.update()
                   self.updateEvent.set()
               except Exception as err:
                   print( "[CosmoSim] simulation failed:", err )
    def runSimulator(self):
        """!
        @brief Run the simulator; that is, tell it that the
        parameters have changed.

        This triggers an event which will be handled when the
        simulator is idle.
        """
        if self.verbose: print( "CosmoSim.runSimulator() [python]" )
        self.simEvent.set()
        if self.verbose: print( "CosmoSim.runSimulator() triggered event" )

    def getActualImage(self,reflines=True,caustics=False):
        """!
        @brief Return the actual (undistorted) source image as a
        numpy array.

        @param reflines draw an axis cross on the image
        @param caustics draw the caustics on the image
        @return the source image as a numpy array
        """
        im = self._sim.getActual()
        if self.resolution < self.imagesize:
            im = cv2.resize( im, ( self.resolution, self.resolution ) )
        if caustics:
            self._sim.drawCaustics( im )
        im = np.array(im)
        if reflines:
            csimg.drawAxes( im )
        if im.shape[2] == 1 :
            im.shape = im.shape[:2]
        return np.maximum(im,self.bgcolour)
    def showMask(self): 
        """!@brief Draw the outline of the mask on the image."""
        return self._sim.markMask()
    def maskImage(self,scale): 
        """!@brief Mask the image outside `scale` times the mask radius."""
        return self._sim.maskImage( scale )
    def getDistortedImage(self,reflines=False,critical=False,mask=False,showmask=False):
        """!
        @brief Return the distorted (lensed) image as a numpy array.

        @param reflines draw an axis cross on the image
        @param critical overlay the critical curve
        @param mask mask the image outside the mask radius
        @param showmask draw the outline of the mask
        @return the distorted image as a numpy array
        """
        if self.verbose:
            print( "[getDistortedImage] Einstein Radius", self._psilens.getEinsteinR() )
        try:
            if mask: self.maskImage()
            if showmask: self.showMask()
        except:
            print( "Masking not supported for this lens model." )
        imob = self._sim.getDistorted()
        if self.resolution < self.imagesize:
            imob = cv2.resize( imob, ( self.resolution, self.resolution ) )
        im = np.array(imob)
        if im.shape[2] == 1:
            im = cv2.cvtColor( im, cv2.COLOR_GRAY2BGR )
        if reflines:
            csimg.drawAxes( im )
        if im.shape[0]*im.shape[1] == 0:
            print( "[getDistortedImage] No image yet" )
        if critical:
            crit = np.array( self._sim.getCritical( ) )
            z = np.zeros_like( crit )
            crit = cv2.merge( (crit,z,z) )
            im = csimg.overlay( im, crit )
        return np.maximum(im,self.bgcolour)

