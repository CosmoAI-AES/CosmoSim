#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Remove the generated output of test.sh.  The list of files and
# directories is kept in one place, the clean() function of test.sh;
# this wrapper just invokes it (--clean needs no python).

d=`dirname "$0"`
exec sh "$d/test.sh" --clean
