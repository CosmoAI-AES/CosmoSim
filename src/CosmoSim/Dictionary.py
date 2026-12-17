# (C) 2026: Hans Georg Schaathun <georg@schaathun.net> 

"""!
@brief Dictionaries mapping model identifiers to the specification
enumerations from CosmoSimPy.

The module provides lookup tables for the different strings used to
identify lens models, simulator models, source models, and light
profiles in configuration files and command line arguments.  The
values are the enum values from CosmoSimPy (PsiSpec, ModelSpec,
SourceSpec, LightProfileSpec), plus a few type re-exports for
convenience.

@ingroup python_package
"""

from . import CosmoSimPy as cs

ModelSpec = cs.ModelSpec
SourceSpec = cs.SourceSpec
PsiSpec = cs.PsiSpec
LightProfileSpec = cs.LightProfileSpec
Point = cs.Point 

## Lookup of lens model names to PsiSpec values.
#
#  Accepts both the short codes (`PM`, `SIS`, `SIE`) and the
#  spelled-out names (`PointMass`, `Cluster`).
lensDict = {
        "PM" : PsiSpec.PM,
        "PointMass" : PsiSpec.PM,
        "SIS" : PsiSpec.SIS,
        "SIE" : PsiSpec.SIE,
        "Cluster" : PsiSpec.Cluster,
        }

## Lens models offered by the GUI.
#
#  This is the subset of lensDict with spelled-out names, used to
#  populate the lens selector of the graphical user interface.
lensValues = {
        "PointMass" : PsiSpec.PM,
        "SIS" : PsiSpec.SIS,
        "SIE" : PsiSpec.SIE,
        }

## Simulation models offered by the GUI, mapped to ModelSpec.
modelValues = {
        "Raytrace" : ModelSpec.Raytrace,
        "Roulette" : ModelSpec.Roulette,
        }

## Lookup of simulation model names to ModelSpec values.
#
#  Includes the RouletteRegenerator model, which is only used for
#  resimulation from stored amplitudes and is not offered in the GUI.
modelDict = {
        "Raytrace" : ModelSpec.Raytrace,
        "Roulette" : ModelSpec.Roulette,
        "RouletteRegenerator" : ModelSpec.RouletteRegenerator,
        }

# Note that the source names are looked up in two dictionaries,
# both the `sourceDict` and the `lightProfileDict`.
## Lookup of source model names to SourceSpec values.
#
#  Accepts the short codes `s` (sphere), `e` (ellipsoid), and `t`
#  (triangle) in addition to the spelled-out names.  The Sersic
#  variants map to the same shapes; the light profile is determined
#  separately via lightProfileDict.
sourceDict = {
        "Spherical" : SourceSpec.Sphere,
        "Ellipsoid" : SourceSpec.Ellipse,
        "SersicSphere" : SourceSpec.Sphere,
        "SersicEllipsoid" : SourceSpec.Ellipse,
        "Image (Einstein)" : SourceSpec.Image,
        "Triangle" : SourceSpec.Triangle,
        "s" : SourceSpec.Sphere,
        "e" : SourceSpec.Ellipse,
        "t" : SourceSpec.Triangle,
        }

## Source models offered by the GUI, mapped to SourceSpec.
sourceValues = {
        "Spherical" : SourceSpec.Sphere,
        "Ellipsoid" : SourceSpec.Ellipse,
        "Image (Einstein)" : SourceSpec.Image,
        "Triangle" : SourceSpec.Triangle,
        }

## Lookup of light profile names to LightProfileSpec values.
#
#  The shape names from sourceDict also map to a default light profile
#  (Gaussian for the plain shapes, Sersic for the Sersic-named
#  variants), so that a source can be selected by a single name.
lightProfileDict = {
        "Gaussian" : LightProfileSpec.Gaussian,
        "Sersic" : LightProfileSpec.Sersic,
        "Spherical" : LightProfileSpec.Gaussian,
        "Ellipsoid" : LightProfileSpec.Gaussian,
        "SersicSphere" : LightProfileSpec.Sersic,
        "SersicEllipsoid" : LightProfileSpec.Sersic,
        # "g" : LightProfileSpec.Gaussian,
        # "s" : LightProfileSpec.Sersic,
        }


