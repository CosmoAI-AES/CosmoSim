# SIE amplitude cross-check

Slow and careful comparison of the SIE roulette amplitudes.

Note.  There is also an amplitudes regression test, which is
faster, but unsuitable when the implementation changes.
This test is intended to be run manually, when needed.

The included files are supposed to be algebraically equivalent
for all indices included.

Two kinds of table are compared, in both cases algebraically by
CosmoSim.Roulettes.ampcompare - the generators write equal
expressions in different syntactic forms, so a plain diff cannot
be used:

1. The committed release reference tables, named with the version
   they come from (see README.md):
+ sie05-v3.3.0.txt from v3.3.0
+ sie10-v3.4.0.txt from v3.4.0
+ sie07fastsie.txt (from v3.5.0 fastsie implementation)
+ sie07sie.txt (from v3.5.0 legacy sie implementation)

The python interpreter is the shared testing environment selected
by bin/env.sh (see Validation/README.md).  Make runs recipes with
$0 set to the shell itself, where env.sh's rootdir detection
cannot work, so the root is computed here and passed on - env.sh
keeps a rootdir that is already set.

## Test results

The test is not able to prove algebraic equivalence for $\beta_1^2$
between the old sie calculation and the newer fastsie, even though
they are clearly equivalent by manual inspection.
There seems to be some obvious simplifications that sympy will not
make, and therefor it is unable to prove the equivalence.
