#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net>
#
# Compose image panels into a grid with ImageMagick, replacing the
# montage loops that used to be written out inline in the test
# scripts with raw convert composition.
#
# Usage:  montage.sh COLUMNS OUTFILE PANEL [PANEL ...]
#
# The panels are laid out row-major with COLUMNS panels per row and
# no gaps, labels, or frames - exactly what the inline loops built
# with convert's +append (rows) and -append (stack) operations.
# Rows are composed into temporary files (POSIX sh has no arrays);
# a final partial row is stacked as its own, shorter row.
#
# Requires $CONVERT to be set (see env.sh / config.sh); exits 1 if
# it is not.

test -n "$CONVERT" || {
   echo "montage.sh: CONVERT is not set - is env.sh sourced?" >&2
   exit 1
}

cols=$1
out=$2
shift 2
test "$#" -gt 0 || { echo "montage.sh: no panels given" >&2 ; exit 1; }
test "$cols" -gt 0 || { echo "montage.sh: bad column count $cols" >&2 ; exit 1; }

tmp=`mktemp -d`
trap 'rm -rf "$tmp"' EXIT

rowimgs=""
rowlist=""
r=0
n=0
for img in "$@"
do
   rowimgs="$rowimgs $img"
   n=$((n+1))
   if test "$n" -eq "$cols"
   then
      $CONVERT $rowimgs +append "$tmp/row$r.png" || exit 2
      rowlist="$rowlist $tmp/row$r.png"
      r=$((r+1))
      n=0
      rowimgs=""
   fi
done
if test "$n" -gt 0
then
   $CONVERT $rowimgs +append "$tmp/row$r.png" || exit 2
   rowlist="$rowlist $tmp/row$r.png"
fi

exec $CONVERT $rowlist -append "$out"
