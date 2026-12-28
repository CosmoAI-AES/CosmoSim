# SIE amplitude reference data

Published reference tables for the SIE roulette amplitudes,
named with the release they come from:

+ `sie05-v3.3.0.txt` from v3.3.0
+ `sie10-v3.4.0.txt` from v3.4.0
+ `sie07fastsie.txt` (the v3.5.0 `fastsie` implementation)
+ `sie07sie.txt` (the v3.5.0 legacy `sie` implementation)

The comparison machinery - `CosmoSim.Roulettes.ampcompare`,
which proved the algebraic equivalence of these files against
each other and against the shipped tables - was retired in
v3.6.0 together with the SIE expression generators (issue #287).
The shipped SIE data is now the term-table file `sie15.tbl`,
and its regression test is `RegressionTest/sietables/`.  These
files are retained as reference data for the published tables.

## Historical note

The test that ran here compared the files algebraically
(ampcompare), because the generators write equal expressions in
different syntactic forms, so a plain diff cannot be used.  It
could not prove algebraic equivalence for $\beta_1^2$ between
the old `sie` calculation and the newer `fastsie`, even though
they are clearly equivalent by manual inspection: there are
obvious simplifications that sympy will not make, and it is
therefore unable to prove the equivalence.
