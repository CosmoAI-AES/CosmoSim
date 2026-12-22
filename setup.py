from skbuild_conan import setup
from setuptools import find_packages

import os, sys
print( "[setup.py]", os.name, sys.platform )

kw = {}
if sys.platform == "linux":   # Linux
    kw["conan_env"] = {
        "CC": "gcc",
        "CXX": "g++",
      }
if sys.platform == "win32":   # Windows
    # conan's profile detect defaults to compiler.cppstd=14 on MSVC, which
    # current conancenter recipes reject (e.g. openexr requires C++17), so
    # pin the standard explicitly.  The project itself builds C++17
    # (CMAKE_CXX_STANDARD 17 in CMakeLists.txt).
    kw["conan_profile_settings"] = {
        "compiler.cppstd": "17",
      }

setup(  # https://scikit-build.readthedocs.io/en/latest/usage.html#setup-options
    name="CosmoSim",
    packages=find_packages("src"),  # Include all packages in `./src`.
    # packages=[ "CosmoSim", "CosmoSim/CosmoSimPy" ],
    description="Simulator of Gravitational Lenses",
    author='Hans Georg Schaathun et al',
    license="MIT",
    package_dir={"": "src"},  # The root for our python package is in `./src`.
    include_package_data=True,
    conan_requirements=[ "symengine/0.14.0", "opencv/4.12.0" ], 
       # C++ Dependencies
    cmake_minimum_required_version="3.15",
    cmake_install_dir="src/",
    package_data={ "CosmoSim" : [ "*.txt", "*.tbl", "*.png", "*.so", "*.pyd" ] },
    **kw
)

