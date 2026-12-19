for i in *
do
   if test -r "$i"/test.sh
   then
      ( cd "$i" && sh test.sh )
   fi
done
