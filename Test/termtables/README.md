# Term-table format tests

Validation of the SIE term-table format (`fastsie --tables`, the
`.tbl` files loaded by the table mode of the C++ `Amplitudes`
class).  Two tools, one per audit-trail filter:

* **`tablecheck.py`** - the equivalence filter.  Loads the same-order
  amplitude data in both formats (expressions and tables) through the
  compiled bindings and compares every amplitude at random sample
  points.  Verdict threshold 1e-5 (far above the measured
  double-noise floor of ~1e-8 at m=15, far below the
  orders-of-magnitude deviations a real defect causes); per-key
  values above 1e-12 are flagged for eyeballing.

* **`truthanchor.py`** - the high-precision anchor.  For the worst
  sample points of selected keys, evaluates the amplitude at 80-digit
  precision directly from the exact rational table data and measures
  how far each double evaluation (compiled expressions, table mode)
  sits from that truth, together with the cancellation amplification
  that sets the expected noise scale.

## Usage

Run from the repository root, with the package built and installed
into `src/` (cf. `Setup/build.sh`).  Generate a same-order pair of
files with the generator, then check:

    # order 7 pair (seconds to generate, about a minute to check)
    PYTHONPATH=src python -m CosmoSim.Roulettes.fastsie 7 4 --output /tmp/o7.txt
    PYTHONPATH=src python -m CosmoSim.Roulettes.fastsie 7 --tables /tmp/o7.tbl
    PYTHONPATH=src python Test/termtables/tablecheck.py /tmp/o7.txt /tmp/o7.tbl

    # or, through the Makefile:
    make -C Test/termtables check

    # high-precision anchor on selected keys of an order-7 pair
    # (the .txt side must be generated as above)
    PYTHONPATH=src python Test/termtables/truthanchor.py /tmp/o7.txt /tmp/o7.tbl 7 8 7 6

For the shipped data, check the tables against the order-15
expressions if a reference expression file is available - the
expression load dominates the runtime (about 15 minutes for
order 15; the table side loads in milliseconds):

    PYTHONPATH=src python Test/termtables/tablecheck.py <o15.txt> src/CosmoSim/sie15.tbl
    PYTHONPATH=src python Test/termtables/truthanchor.py <o15.txt> src/CosmoSim/sie15.tbl 15 8 15 0

Expected outcomes (measured; see `Notes/term-table-report.md`):
per-key differences growing smoothly from ~1e-16 (low orders) to
~5e-8 (m=15) in the equivalence check, and both double paths
within double-rounding distance of the high-precision truth in the
anchor - with the table path consistently the closer of the two.

## Makefile targets

* `check` - generate an order-7 pair and run the equivalence filter.
* `clean` - remove the generated files.
