#! /bin/sh
# (C) 2023,2026: Hans Georg Schaathun <georg@schaathun.net>

echo Running: $0
bindir=`dirname $0`
echo Running from $bindir

. $bindir/config.sh

dir=$1
test $dir || dir=`date "+%Y%m%d"`
mkdir -p montage

test $2 && baseline=$2
test $baseline || baseline=baseline20230705

if test -z "$CONVERT"
then
     echo ImageMagick is not installed
     exit 6
elif test ! -d $baseline
then
   echo $baseline does not exist
   exit 5
elif test ! -d $dir
then
   echo Images have not been generated in $dir
   exit 5
elif test ! -d diff
then
   echo Difference images have not been generated in diff/
   exit 5
else
    for f in diff/*
    do
          ff=`basename $f`
          $bindir/montage.sh 3 montage/$ff $baseline/$ff diff/$ff $dir/$ff
    done
fi
