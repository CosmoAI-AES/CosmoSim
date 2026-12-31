#! /usr/bin/env python3
# (C) 2025: Hans Georg Schaathun <georg@schaathun.net>

"""!
@brief Generate random sets of lens/source parameters.

The module can be run as a script, taking a TOML file as input and
producing a CSV file as output.  Alternatively, the datasetgen()
function can be imported and used from other modules.

The TOML file defines the distributions from which the parameters are
drawn, in the sections `simulator`, `position`, `source`, and `lens`.
Each parameter accepts fixed values (`key`) as well as ranges
(`key-min`, `key-max`) and, for the exponential distribution, a rate
(`key-lambda`).

@ingroup python_package
"""

import numpy as np
import tomllib as tl
import numbers

import random 
import argparse
import pandas as pd

from . import Parameters
from .Dictionary import *
from .CLI.Generators import getLens

def isnumeric(x):
    """!@brief Test whether the argument is a number."""
    return isinstance(x, numbers.Number )
def fromPolar(R,phi): 
    """!
    @brief Convert polar coordinates to Cartesian coordinates.

    @param R radial distance
    @param phi polar angle in degrees
    @return the (x, y) pair
    """
    x = R*np.cos(np.pi*phi/180)
    y = R*np.sin(np.pi*phi/180)
    return (x,y)

def tomldefaults(toml):
    """!
    @brief Add the default (empty) sections to a TOML structure.

    The sections `simulator`, `position`, `source`, and `lens` are
    created if absent, so that subsequent code can index them
    unconditionally.

    @param toml the TOML structure, modified in place
    """
    toml["simulator"] = toml.get( "simulator", {} )
    toml["position"] = toml.get( "position", {} )
    toml["source"] = toml.get( "source", {} )
    toml["lens"] = toml.get( "lens", {} )

def simodels(toml):
    """!
    @brief Get the simulation model(s) specified in the TOML file.

    Either `model` or the plural `models` is accepted.

    @param toml the TOML structure
    @return a list of model names, or None if unspecified
    """
    r = toml["simulator"].get( "model", None )
    if r is None:
        r = toml["simulator"].get( "models", None )
    if isinstance(r, str): r = [ r ] 
    return r
def lensmodes(toml):
    """!
    @brief Get the lens model(s) specified in the TOML file.

    Either `mode` or the plural `modes` is accepted in the `lens`
    section.

    @param toml the TOML structure
    @return a list of lens model names, or None if unspecified
    """
    r = toml["lens"].get( "mode", None )
    if r is None:
        r = toml["lens"].get( "modes", None )
    if isinstance(r, str): r = [ r ] 
    return r
def configs(toml):
    """!
    @brief Get the simulation configuration(s) specified in the TOML
    file.

    Either `config` or the plural `configs` is accepted.

    @param toml the TOML structure
    @return a list of configuration names, or None if unspecified
    """
    r = toml["simulator"].get( "config", None )
    if r is None:
        r = toml["simulator"].get( "configs", None )
    if isinstance(r, str): r = [ r ] 
    return r
def srcmode(toml):
    """!
    @brief Get the source mode(s) specified in the TOML file.

    @param toml the TOML structure
    @return a list of source mode names (default `["e"]`)
    """
    r = toml["source"].get( "mode", [ "e" ] )
    if isinstance(r, str): r = [ r ] 
    return r
def uniform(toml,key,rng=(0,50)):
    """!
    @brief Draw a parameter value from a uniform distribution.

    If the key is present in the TOML section, its fixed value is
    used; otherwise a value is drawn uniformly from the range given
    by `<key>-min` and `<key>-max` (defaulting to @a rng).

    @param toml the TOML section defining the distribution
    @param key the parameter name
    @param rng the default (min, max) range
    @return the drawn value, or None if no range is given
    """
    if key in toml:
        return toml[key]
    if rng:
        mn = toml.get( f"{key}-min", rng[0] )
        mx = toml.get( f"{key}-max", rng[1] )
        return random.uniform(mn,mx)
    try:
        mn = toml.get( f"{key}-min" )
        mx = toml.get( f"{key}-max" )
        return random.uniform(mn,mx)
    except:
        return None
    
def exponential(toml,key,rng=(0,50),lam=0.8):
    """!
    @brief Draw a parameter value from an exponential distribution.

    If the key is present in the TOML section, its fixed value is
    used; otherwise a value is drawn from an exponential
    distribution with rate `<key>-lambda` (default @a lam), mapped
    linearly onto the range given by `<key>-min` and `<key>-max`.

    @param toml the TOML section defining the distribution
    @param key the parameter name
    @param rng the default (min, max) range
    @param lam the default rate of the exponential distribution
    @return the drawn value, or None if no range is given
    """
    if key in toml:
        return toml[key]
    lambd = toml.get( f"{key}-lambda", lam )
    x = random.expovariate(lambd)
    u = 1 - np.exp(-lambd * x)

    if rng:
        mn = toml.get( f"{key}-min", rng[0] )
        mx = toml.get( f"{key}-max", rng[1] )
        return mn + (mx - mn) * u
    try:
        mn = toml.get( f"{key}-min" )
        mx = toml.get( f"{key}-max" )
        return mn + (mx - mn) * u
    except:
        return None

def rndsource(toml,einstein=50,lens=None,verbose=1):
    """!
    @brief Draw a random source specification.

    The source position is drawn in the coordinate system selected by
    the `position` key of the `source` section: `cartesian` (the
    default), `polar`, `relative` (polar relative to the Einstein
    radius), or `critical` (relative to the critical curve of the
    given lens).

    @param toml the TOML structure defining the distributions
    @param einstein the Einstein radius used by the `relative`
    coordinate system
    @param lens the lens object required by the `critical` coordinate
    system
    @param verbose verbosity level for debug output
    @return a pandas Series with the source parameters
    @throws RuntimeError if the `critical` system is used without a
    lens, or if no ray resolves the critical curve of a sampled lens
    whose curve lies within the central cut-out of the tabulated
    potential (#303) - getline() then skips and redraws the lens
    (#316)
    """
    src = random.choice( srcmode(toml) )

    sigma = uniform( toml["source"], "sigma", (1,60) )
    sigma2 = uniform( toml["source"], "sigma2", (1,40) )
    theta = uniform( toml["source"], "theta", (0,179) )
    coor = toml["source"].get( "position", "cartesian" )
    n_sersic = uniform(toml["source"], "n_sersic", (1,5))
    luminosity = exponential(toml["source"], "luminosity", (1,20), 2.0)

    if coor == "polar":
        # Polar Source Co-ordinates
        phi = uniform( toml["position"], "phi", (0,359) )
        rmin = toml["position"].get( "r-min" )
        rmax = toml["position"].get( "r-max" )
        if not isnumeric(rmin): rmin = einstein
        if not isnumeric(rmax): rmax = 2.5*rmin

        R =  random.uniform(rmin,rmax)

        # Cartesian Co-ordinates
        (x,y) = fromPolar(R,phi)
    elif coor == "critical":
        phi = uniform( toml["position"], "phi", (0,359) )
        if lens is None:
            raise RuntimeError( "Cannot use critical curve without a known lens." )
        # A sampled lens whose critical curve lies within the central
        # cut-out of the tabulated potential cannot resolve the curve
        # on some or all rays (issue #303); retry with another angle,
        # and fail with a clear message if no ray succeeds.
        for _ in range(10):
            try:
                einstein = lens.criticalXi( phi )
                break
            except RuntimeError:
                phi = uniform( toml["position"], "phi", (0,359) )
        else:
            raise RuntimeError( "The critical curve of this lens cannot "
                  "be resolved: it lies within the central cut-out of the "
                  "sampled potential (about five map units; issue #303).  "
                  "Use a larger Einstein radius, an analytic (unsampled) "
                  "lens, or another position system." )
        rmin = toml["position"].get( "r-min", 1 )
        rel = toml.get( "r-relativemax", 1.2 )
        R =  random.uniform(rmin,rel*einstein)
        (x,y) = fromPolar(R,phi)
    elif coor == "relative":
        # Polar coordinates relative to the Einstein radius.
        phi = uniform( toml["position"], "phi", (0,359) )
        rmin = toml["position"].get( "r-min", 1 )
        rel = toml.get( "r-relativemax", 1.2 )
        R =  random.uniform(rmin,rel*einstein)
        (x,y) = fromPolar(R,phi)
    else:
        # Cartesian Co-ordinates
        (x,y) = (0,0)
        while (x,y) == (0,0):
            x = uniform( toml["position"], "x", (-100,+100) )
            y = uniform( toml["position"], "y", (-100,+100) )
        R = np.sqrt( x*x + y*y )
        phi = np.atan2(x,y)

    return pd.Series(
        data=[ src, R, phi, sigma, sigma2, theta, n_sersic, luminosity, x, y ],
        index=[ "source", "R", "phi", "sigma", "sigma2", "theta", "n_sersic", "luminosity", "x", "y" ]
        )

def rndlens(toml,verbose=1):
    """!
    @brief Draw a random lens specification.

    The Einstein radius is drawn from a uniform distribution; the
    orientation and ellipse ratio use the distributions from the
    `lens` section (no default range).

    @param toml the TOML structure defining the distributions
    @param verbose verbosity level for debug output
    @return a pandas Series with the lens parameters
    """
    einsteinradius = uniform( toml["lens"], "einstein", (10,50) )
    orientation = uniform( toml["lens"], "orientation", rng=None )
    ellipseratio = uniform( toml["lens"], "ellipseratio", rng=None )

    return pd.Series(
        data=[  einsteinradius, ellipseratio, orientation ],
        index=[ "einsteinradius", "ellipseratio", "orientation" ]
        )

def lensSpec(toml,verbose=0):
    """!
    @brief Draw a random lens position and parameters, and format
    them as a lens specification list.

    The position is drawn uniformly within a circle of radius
    `maxrelativelocation` (from the `cluster` section) times the
    Einstein radius.  Only the `SIE` and `SIS` lens models are
    supported.

    @param toml the TOML structure defining the distributions
    @param verbose verbosity level for debug output
    @return a list `[mode, x, y, einsteinradius, ...]` with the
    model-specific parameters appended
    @throws RuntimeError if the lens model is undefined or unknown
    """
    param = rndlens(toml,verbose)
    eR = param["einsteinradius"]
    c = toml.get( ("cluster","maxrelativelocation"), 1.2 )
    rmax = c*eR
    phi = random.uniform(0,359)
    r = random.uniform(0,rmax)
    (x,y) = fromPolar( r, phi )
    try:
       lens = toml["lens"].get( "mode" )
    except:
        raise RuntimeError( "Lens model undefined" )
    ls = [ lens, x, y, eR ]
    if lens == "SIE":
        ls.extend( [ param["ellipseratio"], param["orientation"] ] )
    elif lens == "SIS":
        pass
    else:
        raise RuntimeError( f"Unknown lens model {lens}" )
    return ls
def lensSpec2String(ls,verbose=0):
    """!
    @brief Convert a lens specification list to a string.

    The fields are joined with `/` separators, as expected by the
    cluster lens specifications.

    @param ls the lens specification list from lensSpec()
    @param verbose verbosity level for debug output
    @return the lens specification string
    """
    r = [ ls[0] ] + [ str(x) for x in ls[1:] ]
    return "/".join( r )
def lensString(toml,verbose=0):
    """!
    @brief Draw a random lens specification and format it as a
    string.

    @param toml the TOML structure defining the distributions
    @param verbose verbosity level for debug output
    @return the lens specification string
    """
    return lensSpec2String( lensSpec( toml, verbose=verbose ) )

def drawlens(toml,verbose=1):
    """!
    @brief Draw the lens parameters (singleton or cluster) as a row
    Series, with the effective Einstein radius.

    A cluster is drawn as the component specifications joined into
    one string, with the effective Einstein radius the largest
    component distance-plus-radius; a singleton lens is drawn by
    rndlens() with its mode drawn from the `lens` section.
    getline() redraws with this function when a critical-positioned
    source cannot resolve its lens (issue #316).

    @param toml the TOML structure defining the distributions
    @param verbose verbosity level for debug output
    @return the pair (lens Series, effective Einstein radius)
    @throws RuntimeError if a malformed cluster lens is requested
    """
    cluster = toml.get( "cluster", None )
    if cluster:
        nc = toml["cluster"].get( "count", 1 )
        if verbose > 1: print( "[drawlens] Cluster", toml["cluster"] )
        if nc > 1:
            ls0 = [ lensSpec(toml,verbose=verbose) for i in range(nc) ]
            ls1 = [ lensSpec2String( x, verbose=verbose ) for x in ls0 ]
            eRs = [ np.sqrt(x[1]**2+x[2]**2) + x[3] for x in ls0 ]
            eR = max( eRs )
            l = pd.Series( { "cluster" : ";".join( ls1 ) } )
        else:
            raise RuntimeError( "[dataset.py] Singleton or malformed cluster lens" )
        if verbose > 1: print( "[drawlens] Cluster", l)
    else:
        cfg = lensmodes(toml)
        l =  rndlens( toml, verbose )
        if cfg is not None: l["lens"] = random.choice( cfg )
        eR = l["einsteinradius"]
        if verbose > 1: print( "[drawlens] Singleton lens", l )
    return l, eR

def getline(toml,idx=0,fn=None,verbose=1):
    """!
    @brief Get random parameters for one lensing system, using the
    distribution defined by argument `toml`.

    The return value is a pandas Series object, which includes the
    index `idx` and filename `fn` as fields.

    @param toml the TOML structure defining the distributions
    @param idx the index (row number) of the system
    @param fn the file name for the simulated image
    @param verbose verbosity level for debug output
    @return a pandas Series with the parameters of one lensing system
    @throws RuntimeError if a malformed cluster lens is requested,
    or if no drawn lens resolves its critical curve at the data's
    sampling rate (issues #303, #316)
    """

    if verbose:
        print( f"[getline] idx={idx}" )

    if fn is None: fn = f"image-{idx:06}.png"

    r = pd.Series ( { "index" : idx
                    , "filename" : fn
                    } )

    cfg = simodels(toml) 
    if cfg is not None: r["model"] = random.choice( cfg )
    cfg = configs(toml)
    if cfg is not None: r["config"] = random.choice( cfg )

    nterms = toml["simulator"].get( "nterms", None )
    if nterms is not None: r["nterms"] = nterms


    l, eR = drawlens( toml, verbose )
    coor = toml["source"].get( "position", "cartesian" )
    if coor == "critical":
        # The positioning lens must match the simulated system, in
        # particular its sampling setting (#303): a sampled lens
        # whose critical curve lies within the central cut-out of
        # the tabulated potential cannot resolve the curve on any
        # ray.  Per the generator's semantics, such a lens is
        # skipped and redrawn (bounded, reported); the run only
        # fails when no drawn lens resolves (issues #303, #316).
        sim = { k: v for k, v in toml["simulator"].items()
                if k in ( "sampled", "imagesize" ) }
        for attempt in range( 1, 11 ):
            lcfg = Parameters( { "lens" : dict(l), "simulator" : sim } )
            if verbose > 1: print( "[getline] Critical positioning", lcfg )
            lens = getLens( lcfg )
            try:
                s = rndsource( toml, lens=lens, verbose=verbose )
                break
            except RuntimeError as e:
                print( f"[getline] idx={idx}: skipping unresolvable lens "
                       f"(attempt {attempt} of 10): {e}" )
                if attempt < 10: l, eR = drawlens( toml, verbose )
        else:
            raise RuntimeError( "No lens drawn in 10 attempts "
                  "resolves its critical curve at the data's sampling "
                  "rate (issues #303, #316).  Use a larger Einstein "
                  "radius, an analytic (unsampled) lens, or another "
                  "position system." )
    else:
        s = rndsource( toml, einstein=eR, verbose=verbose )

    return pd.concat( [ r, l, s ] )

def readtoml(infile,verbose=1):
    """!
    @brief Load a TOML file for dataset generation.

    The return value is a nested dict, with the default sections
    added by tomldefaults().

    @param infile path of the TOML file
    @param verbose verbosity level for debug output
    @return the TOML structure as a nested dict
    """
    with open(infile, 'rb') as f:
        toml = tl.load(f)
    tomldefaults(toml)
    return toml
def datasetgen(infile,outfile=None,verbose=1):
    """!
    @brief Generate a dataset of random lensing systems.

    A total of `simulator.size` systems (default 10000) are drawn and
    written to the output file.

    @param infile path of the TOML file defining the distributions
    @param outfile optional path of the CSV output file
    @param verbose verbosity level for debug output
    @return the dataset as a pandas DataFrame
    """
    toml = readtoml(infile,verbose)
    if verbose > 0:
       print( "[datasetgen]", configs(toml))
       print( "[datasetgen]", srcmode(toml))
    if verbose > 1:
       print(toml)

    n = toml["simulator"].get( "size", 10000 )
    df = pd.DataFrame( [ getline(toml,i+1,verbose=verbose) for i in range(n) ] )
    if outfile:
        if verbose:
            print( "[datasetgen] Output", outfile )
        df.to_csv( outfile, float_format="%.4f", index=False )
    return df

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
          prog = 'Dataset generator for CosmoSim',
          description = 'Generate CSV files for the datagen image generator',
          epilog = '')
    parser.add_argument('infile',help="Input file")
    parser.add_argument('outfile',help="Output file")
    args = parser.parse_args()
    datasetgen(args.infile,args.outfile)

