# (C) 26: Hans Georg Schaathun <georg@schaathun.net> 

"""!
@brief Python wrappers for the Lens classes from C++.

The main purpose of the wrappers is to reference constituent objects
and prevent garbage collection: the C++ bindings do not keep Python
references to objects passed to them, so the Python wrappers store
them as attributes.

@ingroup python_package
"""

from . import CosmoSimPy as cs

SIS = cs.SIS
SIE = cs.SIE
PointMass = cs.PointMass

class SampledPsiFunctionLens(cs.SampledPsiFunctionLens):
    """!
    @brief Python wrapper for the C++ SampledPsiFunctionLens.

    The wrapper keeps a reference to the wrapped analytical lens so
    that it is not garbage collected while the sampled lens is in
    use.

    @param lens the analytical lens (PsiFunctionLens) to sample
    @param size the resolution of the sampled potential map
    @param verbose verbosity level for debug output
    """
    def __init__(self,lens,size,verbose=1):
        self.lens = lens
        return super().__init__( lens, size )
