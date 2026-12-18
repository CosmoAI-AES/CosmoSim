# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>

"""!
@brief Resimulation of images from stored roulette amplitudes.

The Resim class drives the RouletteRegenerator to rebuild images
from the amplitude columns of a dataset.

@ingroup cli
"""

import numpy as np
import pandas as pd

from .Arguments import Parameters
from .Simulator import GenericSim 

from ..Image import translateImage
from ..RouletteAmplitudes import RouletteAmplitudes 
from .Generators import RouletteRegenerator, getSource

class Resim(GenericSim):
    """!
    @brief Infrastructure to resimulate from roulette amplitudes.

    The class sets up the infrastructure, and provides the methods to
    run the simulator for each image on a CSV file.

    @param row the dataset row with the amplitude columns
    @param param the Parameters object providing global settings
    """
    def __init__(self,row,param=None,**kw):
        """!
        @brief Build the resimulator for one dataset row.

        The draw mode (from the `resimulation.drawmode` parameter)
        selects where the image is anchored: the stored reference
        point (`xi`, the default in xireference mode), the centre of
        the image (`centre`), or the origin (`origin`).

        Note that `args` overrides Boolean parameters.
        """
        if param is None:
            param = Parameters()
        super().__init__(param,**kw)
        if self.verbose>2: print( "[Resim.__init__]" )

        drawmode = param.get( ( "resimulation", "drawmode" ) )
        self.xireference = self.param.get( "xireference", True )

        if drawmode is None:
            if self.xireference: drawmode = "xi"
            else: drawmode = "centre"
        if drawmode == "xi":
            xi = ( row["xiX"], row["xiY"] )
        elif drawmode == "centre":
            xi = None
        elif drawmode == "origin":
            xi = None
        else:
            raise RuntimeError( f"Unknown drawmode: {drawmode}" )

        self.sim = RouletteRegenerator(xi=xi,verbose=self.verbose)
        self.nterms = self.param.get( "nterms" )
        if self.verbose>1: print( "[Resim] nterms =", self.nterms )

        self.loadData( row )
        self.initSim()
        self.runSim()

        im = self.image
        if drawmode == "xi":
            self.image = im
        elif drawmode == "origin":
            self.image = translateImage( im, (-row["xiX"],-row["xiY"]) )
    def initSim(self):
        """!
        @brief Initialise the simulator with the given data row.

        The stored amplitudes are transferred to the regenerator, and
        the source is built from the parameters.  The centre point is
        the origin in xireference mode, or the stored
        `offsetX`/`offsetY` otherwise.
        @throws RuntimeError if the offsetX/offsetY columns are
        missing in no-xireference mode
        """
        param = self.param
        row = self.row

        fn = param.get( "filename" )
        if fn is None: fn = row.name
        if self.verbose > 1: print( "[initSim] item ", fn)

        if self.verbose>2: print( "[initSim]" )
        maxm = self.coefs.getNterms()
        
        if self.xireference:
            if self.verbose:
                print( "xi", row["xiX"], row["xiY"], row["sigma"] )
            pt = (0,0)
        else:
            try:
                pt = ( row["offsetX"], row["offsetY"] )
            except:
                raise RuntimeError( "offsetX/offsetY missing from dataset [no-xireference-mode]" )
            if self.verbose:
                print( "Offset", row["offsetX"], row["offsetY"], row["sigma"] )
                print( row )
        self.sim.setCentrePy( *pt )
        if self.verbose: print( "Initialised simulator at point", pt )

        for m in range(maxm+1):
            for s in range((m+1)%2, m+2, 2):
                if self.verbose>1: print( "row is",  type( row ) )
                alpha = row.get( f"alpha[{m}][{s}]", 0.0 )
                beta = row.get( f"beta[{m}][{s}]", 0.0 )
                if self.verbose>1:
                    print( "alpha/beta are",  type( alpha ), type( beta ) )
                    print( f"alpha[{m}][{s}] = {alpha}\t\tbeta[{m}][{s}] = {beta}." )
                self.sim.setAlphaXi( m, s, alpha )
                self.sim.setBetaXi( m, s, beta )
        if self.verbose>1:
            print( "Source spec:", self.param.get( "source" ) )
            print( self.param.get( ( "source", ) ) )
        self.src = getSource( param )
        self.sim.setSource( self.src )

    def loadData( self, row ):
        """!
        @brief Load data as a row from the dataset.

        The `Parameters` class does not support roulette amplitudes,
        and hence they are handled separately.  The number of terms is
        deduced from the amplitude columns unless given explicitly in
        the parameters.

        @param row the dataset row as a pandas Series
        @throws RuntimeError if the row is not a pandas Series
        """
        if self.verbose>2: print( "[loadData]" )
        if not isinstance(row,pd.Series):
            raise RuntimeError( "Should have a pandas Series as a row object." )
        cols = row.axes[0]
        if self.verbose>1: print( "columns:", cols )
    
        coefs = RouletteAmplitudes(cols)

        nterms = self.param.get( ( "simulator", "nterms" ) )
        if nterms is None:
            if self.verbose: print( "[loadData] deducing nterms =", nterms )
            nterms = coefs.getNterms()
        else:
            if nterms > coefs.getNterms():
                raise RuntimeError( "[loadData] nterms="
                        + str(nterms)
                        + " exceeds the highest order in the dataset ("
                        + str(coefs.getNterms()) + ")" )
            if self.verbose: print( "[loadData] nterms =", nterms )

        self.sim.setNterms( int(nterms) )

        self.param.setRow( row )
        self.coefs = coefs
        self.cols = cols
        self.row = row
