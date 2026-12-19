#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Test cluster lenses by comparing roulettes and raytrace.

cd `dirname $0` || exit 1
sh ../../bin/validation.sh validation.conf
