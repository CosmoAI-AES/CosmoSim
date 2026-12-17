#!/bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>

# Build the Doxygen API documentation for CosmoSim.
#
# Requirements:  doxygen (mandatory), graphviz (optional, enables the
# class diagrams).  The HTML documentation is generated in
# build/doxygen/html.

set -e

# Run from the repository root
cd "$(dirname "$0")/../.."

if ! command -v doxygen >/dev/null 2>&1 ; then
   echo "error: doxygen is not installed." >&2
   echo "       Install it with your package manager or from" >&2
   echo "       https://www.doxygen.nl/download.html" >&2
   exit 1
fi

# Remove stale pages, e.g. after files have moved or been renamed,
# and make sure the output directory exists; doxygen does not create
# nested directories itself.
rm -rf build/doxygen/html
mkdir -p build/doxygen

if ! command -v dot >/dev/null 2>&1 ; then
   echo "note: graphviz (dot) not found - generating docs without diagrams." >&2
   { cat docs/doxygen/Doxyfile ; echo 'HAVE_DOT = NO' ; } | doxygen -
else
   doxygen docs/doxygen/Doxyfile
fi

echo
echo "Documentation generated in build/doxygen/html/index.html"
