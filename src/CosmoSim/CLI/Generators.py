# (C) 26: Hans Georg Schaathun <georg@schaathun.net> 

"""!
@brief Factory functions to create lenses, sources, and simulators.

+ `getSimulator`
+ `getLens`
+ `getSource`

@ingroup cli
"""

from .. import CosmoSimPy as cs
from .. import AmplitudeManager as ampmgr
from ..Sources import *
from ..Lens import *
from CosmoSim.Dictionary import *
import numpy as np
import os, sys


def getSimulator(param,lens=None,source=None,verbose=1):
    """!
    @brief Factory function to create a back end simulator according
    to the parameters object provided.

    The lens must be given to instantiate closed form point mass
    simulators, but is otherwise optional.  The source is optional.

    @param param the Parameters object; the `simulator.model` key
    selects the model (`Raytrace` or `Roulette`)
    @param lens optional lens object to attach to the simulator
    @param source optional source object to attach to the simulator
    @param verbose verbosity level for debug output
    @return the simulator object (RaytraceModel or RouletteModel)
    @throws RuntimeError if no or an unknown model is specified
    """
    model = param.get( ( "simulator", "model" ), None )
    if model is None:
        raise RuntimeError( "[getSimulator] No simulator model" )
    elif model == "Raytrace":
        sim = cs.RaytraceModel()
        if lens is not None:
            sim.setLens( lens )
    elif model == "Roulette":
        sim = cs.RouletteModel()
        if lens is not None:
            sim.setLens( lens )
    else:
        raise RuntimeError( f"[getSimulator] Unknown model: {model}" )
    if source is not None:
        sim.setSource( source )
    msk = param.get( "mask", None )
    if msk is not None:
        if verbose: print( "[getSimulator] sets mask", msk )
        sim.setMaskMode( msk )
    sim.setNterms( param.get( ( "simulator", "nterms" ), 10 ) )
    #   sim->setBGColour( bgcolour ) ;  # TODO
    #   sim->setMaskRadius( maskRadius ) ; # TODO
    return sim

def makeSourceConstellation(src,size,verbose=1):
    """!
    @brief Factory function to create a Source Constellation
    comprising several galaxies.

    This is an auxiliary for `getSource`.  The specification string
    `src` is a semicolon-separated list of member sources, each a
    slash-separated list `mode/x/y/sigma[/.../n_sersic/luminosity]`.

    @param src the constellation specification string
    @param size the image size
    @param verbose verbosity level for debug output
    @return the SourceConstellation object
    @throws Exception if a member source has an unknown mode
    """

    ss = src.split(";")
    sl = [ x.split("/") for x in ss ]
    if verbose:
        print( "makeSourceConstellation: src=", src, "size=", size, "sl=", sl )
    constellation = SourceConstellation(size)
    for s in sl:
        mode = sourceDict[s[0]]
        ltprf = lightProfileDict.get( s[0], LightProfileSpec.Gaussian ) 
        if mode == sourceDict.get( "Spherical" ):
            # optional fields: n_sersic (s[6]) and luminosity (s[7]);
            # short specs like s/x/y/sigma use the defaults.
            nsersic = float(s[6]) if len(s) > 6 else 4
            luminosity = float(s[7]) if len(s) > 7 else 10
            constituent = SphericalSource( size, float(s[3]),
                                          nsersic, luminosity, ltprf=ltprf,
                                          verbose=verbose )

        elif mode == sourceDict.get( "Ellipsoid" ):
            constituent = cs.EllipsoidSource( size, float(s[3]),
                    float(s[4]), float(s[5])*np.pi/180, ltprf )
        elif mode == sourceDict.get( "Triangle" ):
            constituent = cs.TriangleSource( size, float(s[3]), float(s[4])*np.pi/180 )
        elif mode == sourceDict.get( "Image (Einstein)" ):
            constituent = cs.ImageSource( size, getSourceFileName( ) )
        else:
            raise Exception( "Unknown Source Mode" )

        constellation.addSource( constituent, float(s[1]), float(s[2]))
    if verbose>1:
        print( "makeSourceConstellation() returns" )
    return constellation

def getLens(param,verbose=1):
    """!
    @brief Factory function to create a lens object from the
    parameters.

    The lens mode is taken from the `lens.mode` key and looked up in
    lensDict; a cluster lens is built from the `lens.cluster`
    specification string.  Roulette amplitudes are loaded from the
    `lens.amplitudefile` if given, and from the default files
    (AmplitudeManager) otherwise.  If `simulator.sampled` is set,
    the lens is wrapped in a SampledPsiFunctionLens.

    @param param the Parameters object
    @param verbose verbosity level for debug output
    @return the lens object
    @throws RuntimeError if no or an unknown lens is specified
    """
    lensmode = param.get( ( "lens", "mode" ), None )
    cluster = param.get( ( "lens", "cluster" ), None )
    fn = param.get( ( "lens", "amplitudefile" ) )
    if fn is not None:
        amp = ampmgr.getAmplitudes( fn )
    else: 
        amp = None
    if cluster is not None:
        lens = ClusterLens( cluster, verbose=verbose )
    elif lensDict[lensmode] == PsiSpec.PM:
        lens = cs.PointMass()
        lens.setEinsteinR( param.get( ( "lens", "einsteinradius" ) ) )
        if amp is None: 
            if verbose: print( "[getLens] Point Mass Amplitudes" )
            amp = ampmgr.getPointMassAmplitudes()
        if verbose: print( "[getLens] instantiated PointMass" )
    elif lensDict[lensmode] == PsiSpec.SIS:
        lens = cs.SIS()
        lens.setEinsteinR( param.get( ( "lens", "einsteinradius" ) ) )
        if amp is None: 
            if verbose: print( "[getLens] SIS Amplitudes" )
            amp = ampmgr.getSISAmplitudes()
        if verbose: print( "[getLens] instantiated SIS" )
    elif lensDict[lensmode] == PsiSpec.SIE:
        lens = cs.SIE()
        lens.setRatio( param.get( ( "lens", "ellipseratio" ) ) )
        lens.setOrientation( param.get( ( "lens", "orientation" ) ) )
        lens.setEinsteinR( param.get( ( "lens", "einsteinradius" ) ) )
        if amp is None: 
            amp = ampmgr.getSIEAmplitudes()
    elif lensmode is None:
        raise RuntimeError( "[getLens] No lens" )
    else:
        raise RuntimeError( "[getLens] Unknown lens specification" )
    if amp is not None:
        lens.setAmplitudes( amp )
    smp = param.get( ( "simulator", "sampled"), None )
    if smp is not None:
        size = param.get( ( "simulator", "imagesize" ), 512 )
        if verbose>1: print( "[getLens] Sampled mode is", smp )
        if smp: lens = SampledPsiFunctionLens( lens, size )
    return lens

class ClusterLens(cs.ClusterLens):
    def __init__(self,s,fn=None,verbose=1):
        """!
        @brief Factory function to create a cluster lens.

        This is an auxiliary for `getLens()`.  The specification
        string `s` is a semicolon-separated list of constituent
        lenses, each a slash-separated list
        `mode/x/y/einsteinradius[/ellipseratio/orientation]`.

        @param s the cluster specification string
        @param fn optional amplitude file shared by the components
        @param verbose verbosity level for debug output
        @throws Exception if a component lens has too few parameters
        or an unsupported type
        """
        super().__init__()
        self.verbose = verbose
        if self.verbose: print( f"[CosmoSim/py] setCluster({s})")

        ll = [ x.split("/") for x in s.split(";") ]
        self.lenslist = []
        self.fn = fn
        if fn is not None:
            amp = ampmgr.getAmplitudes( fn )
        else:
            amp = None
        for lens in ll:
            lenstype = lens[0]
            lensparam = [ float(x) for x in lens[1:] ]
            if self.verbose>1: print( lenstype, ":", lensparam )
            sys.stdout.flush()
            nl = len(lensparam)
            if nl < 3:
                raise Exception( f"Too few parameters for constituent lens" )
            x, y = lensparam[0], lensparam[1] ;
            if lenstype == "SIS":
                l = cs.SIS()
                if amp is None: 
                    amp = ampmgr.getSISAmplitudes()
            elif lenstype == "SIE":
                l = cs.SIE()
                if nl < 5:
                    raise Exception( f"Too few parameters for SIE lens" )
                l.setRatio( lensparam[3] )
                l.setOrientation( lensparam[4] )
                if amp is None: 
                    amp = ampmgr.getSIEAmplitudes()
            elif lenstype == "PointMass":
                l = cs.PointMass()
                if amp is None: 
                    amp = ampmgr.getPointMassAmplitudes()
            else:
                raise Exception( f"Lens Type not Supported {lenstype}" )
            if amp is not None:
                l.setAmplitudes( amp )
            l.setEinsteinR( lensparam[2] )
            self.addLens( l, x, y )
            if verbose > 2: 
                print( "[ClusterLens] component lens instantiated" )
                print( "[ClusterLens]", lensparam  )
    def addLens(self,l,x,y):
        """!@brief Add a component lens at the given offset, keeping a
        Python reference to it to prevent garbage collection.

        @param l the component lens
        @param x horizontal offset in the lens plane
        @param y vertical offset in the lens plane
        """
        super().addLens( l, x, y )
        self.lenslist.append( l )
        if self.verbose > 1:
            print( "[ClusterLens] addLens", (x,y), l )

class RouletteRegenerator(cs.RouletteRegenerator):
    """!
    @brief The roulette regenerator simulates gravitational lenses
    based on pre-computed roulette amplitudes.

    This class is a wrapper around the corresponding C++ class.

    The parameter `xi` is the reference point for the roulette formalism,
    and controls where the distorted image is drawn.

    @param xi optional reference point, given as an (x, y) pair;
    sets the reference position nu when given
    @param verbose verbosity level for debug output
    """
    def __init__(self,*a,xi=None,verbose=1,**kw):
        super().__init__(*a,**kw)
        if xi is not None:
            self.setNu( *xi )
        self.verbose = verbose
        self.bgcolour = 0
    def makeSource(self,param):
        """!
        @brief Build a source from the parameters and attach it to
        the regenerator.

        @param param the Parameters object; `imagesize` must be set
        @throws Exception if no image size is specified
        """
        if param.get( "imagesize" ) is None:
            raise Exception( "Image size not specified" )
        self._src = makeSource(param,verbose=self.verbose)
        self.setSource( self._src )
        if self.verbose>1:
            print( "RouletteRegenerator.makeSource() returns" )

class SourceConstellation(cs.SourceConstellation):
    """!
    @brief Python wrapper for the C++ SourceConstellation.

    The wrapper keeps a list of the member sources, so that they are
    not garbage collected while the constellation is in use.

    @param size the image size
    @param verbose verbosity level for debug output
    """
    def __init__(self,size,verbose=1):
        self._sources = []
        self.verbose = 1
        if verbose: print( "SourceConstellation.__init__" )
        super().__init__(size)
    def addSource(self,src,*a):
        """!@brief Add a member source, keeping a Python reference to
        it to prevent garbage collection.

        @param src the member source
        @param a the (xshift, yshift) offset, forwarded to the C++
        method
        """
        self._sources.append(src)
        return super().addSource(src,*a)
