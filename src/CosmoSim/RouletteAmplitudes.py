#! /usr/bin/env python3
# (C) 2023-24: Hans Georg Schaathun <georg@schaathun.net>

"""!
@brief Class to handle datasets of roulette amplitudes.

@ingroup python_package
"""

class RouletteAmplitudes:
    """!
    @brief Parse the CSV headers to find which amplitudes are defined
    in the file.

    Making it a class may be excessive, but done in case we need other
    information extracted from the process.

    @param s the list of column names from the CSV header
    """
    def __init__(self,s):
        self.coeflist = parseCols(s)
        self.maxm = max( [ m for (_,_,(m,_)) in self.coeflist ] )
    def getNterms(self):
        """!@brief The highest Roulette order @f$m@f$ found in the dataset."""
        return self.maxm

def parseAB(s):
    """!
    @brief Parse one amplitude column name of the form
    `alpha[m][s]` or `beta[m][s]`.

    @param s the column name
    @return a tuple `(type, name, (m, s))` where type is `alpha`
    or `beta`, or None if the name does not match
    """
    a = s.split("[")
    if len(a) < 2:
        return None
    elif not a[0] in [ "alpha", "beta" ]:
        return None
    elif len(a) == 2:
       a, bracket = a
       idxstring, = bracket.split("]")
       l = [ int(i) for i in idxstring.split(",") ]
    elif len(a) == 3:
       l = [ int(x.split("]")[0]) for x in a[1:] ]
       a = a[0]
    else:
        return None
    return (a,s,tuple(l))

def parseCols(l,verbose=0):
    """!
    @brief Parse a list of column names, keeping only the amplitude
    columns.

    @param l the list of column names
    @param verbose print the parsed list if verbose
    @return a filter object yielding the parsed amplitude columns, as
    returned by parseAB()
    """
    r = [ parseAB(s) for s in l ]
    if verbose: print( r )
    r = filter( lambda x : x != None, r )
    return r

