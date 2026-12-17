for i in *
do
   if test -d "$i"
   then
      ( cd "$i" && sh test.sh )
   fi
done
