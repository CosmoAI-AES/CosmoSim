# (C) 2026: Hans Georg Schaathun <georg@schaathun.net> 

"""!
@brief Entry point for the bulk generation script.

The CosmoSim script generates synthetic images of gravitational
lensing systems in bulk, driven by CSV datasets or TOML
configuration files.  It is run as `python -m CosmoSim`.

@ingroup python_package
"""


import os
import tomllib as tl

from . import __version__
from .roulettegen import rgen
from .datagen import datagen,makeSingle
from .CLI.Arguments import CosmoParser,Parameters

def main(args,cfg):
    """!
    @brief Run the requested batch job.

    The mode is selected by the parsed command line arguments: a
    roulette resimulation dataset (`args.roulette`), a CSV dataset or
    a random dataset (`args.rnd`/`args.csvfile`), or a single image
    from the configuration otherwise.

    @param args the parsed command line arguments (CosmoParser)
    @param cfg the configuration as a nested dict
    """
    if args.toml:
        with open(args.toml, 'rb') as f:
            toml = tl.load(f)
    else:
        toml = {}

    param = Parameters( cfg, toml )

    if args.directory:
            os.makedirs( args.directory, exist_ok=True )
    if args.roulette:
            rgen(args,param)
    elif args.rnd or args.csvfile:
           datagen(args,param)
    else:
        imsim = makeSingle(param,verbose=args.verbose)

if __name__ == "__main__":
    print( "[CosmoSim] batch generator ..." )
    parser = CosmoParser(
          prog = 'CosmoSim makeimage',
          description = 'Bulk simulation of gravitational lensing',
          epilog = '')

    args = parser.parse_args()

    if args.version:
        print( "CosmoSim version", __version__ )
    else:
        cfg = parser.getConfig( verbose=args.verbose )
        main( args, cfg )
        print( "[CosmoSim] done." )
