# The `task/255/20261223` Branch: Validation, Squash, and Cherry-Pick Guide

**23 December 2026** -- analysis and step-by-step guide; related: #248, #255, #283, #284, and `Notes/term-table-report.md`

---

## 1. Branch analysis

### 1.1 Topology

`task/255/20261223` consists of the 17 commits of the `bug/248/sie15`
work topped by the removal commit `0ece48ce` ("Removed sie15"), and it
**departs exactly from the current `origin/main` tip** (`1568b278`,
the #278 merge).  There is nothing else on main to account for, so
"the commits following its departure from main" is precisely this
chain, and squashing onto that base is a clean operation.

### 1.2 The net change versus main

Squashing means the new single commit carries the *net* diff of the
chain.  Verified against the merge base:

| File | Net change |
|---|---|
| `bin/simplify_amp.py` | new: sympy simplifier (exact rational parse, `--method`, `--nproc`, per-key persistence) |
| `src/CosmoSim/Roulettes/ampcompare.py` | `--nproc` parallel comparison; `--symorder` and `--points` fixes |
| `Test/amplitudes/Makefile` | symbolic/numeric target split; `pipefail`; zcat rule; `REF` = `sie10.txt`; sie15fastsie target dropped |
| `Test/amplitudes/.gitignore` | + `sie15fastsie.txt` (harmless: ignores a file no longer generated) |
| `src/CosmoSim/AmplitudeManager.py` | SIE default switched `sie10.txt` -> `sie15.txt` (**see 1.3**) |
| `src/CosmoSim/Makefile` | build targets switched to `sie15.txt` (**see 1.3**) |
| `Notes/issue-283-284-options.md` | the options report |

The sie15 files themselves (`sie15.txt`, `Test/amplitudes/
sie15fastsie.txt.gz`) do **not** appear in the net diff: they were
added and later removed inside the chain, so the squashed tree is
free of them -- which is the point: after the squash, the pushed
history contains none of the 121.6 MB (or intermediate) blobs.

### 1.3 Consistency findings (the dangling references)

The removal commit deleted the files but did not revert two earlier
commits that had retargeted code at them:

1. **`src/CosmoSim/AmplitudeManager.py`** -- `getSIEAmplitudes()`
   returns `Amplitudes("sie15.txt")`, which no longer exists.  Any
   SIE-mode run fails at runtime with "Could not open file".
2. **`src/CosmoSim/Makefile`** -- `all: pm50.txt sis50.txt sie15.txt`
   and the matching generation rule: `make` in `src/CosmoSim` fails.

Two ways to treat these, both legitimate:

* **(A) Patch before the squash.**  Revert both to `sie10.txt` (the
  file that is shipped on this branch).  The branch is then fully
  self-consistent: SIE mode silently uses the order-10 amplitudes.
  Two tiny diffs, easiest to fold into the squash itself.
* **(B) Accept as a known interim.**  SIE-mode defaults are broken
  until the term-table work lands (the cherry-pick in section 4
  restores them via `sie15.tbl`).  Document in the squash message;
  note that the `src/CosmoSim/Makefile` reference stays broken after
  the cherry-pick either way (none of the picked commits touches it)
  and needs a small follow-up (retarget the rule to the `.tbl`
  emitter).

The rest of the tree is clean: `git grep sie15` finds no other
references outside `Notes/` and the three files above.

## 2. Validation before the squash

Run all of this on the unsquashed tip (the branch as it stands).

    # 1. Rebuild the C++ extension from this branch's sources
    #    (the working .so may come from another branch's build)
    cmake --build build -j8 && cmake --install build --prefix "$PWD/src"

    # 2. The substantive gate: four comparisons against REF=sie10.txt
    cd Test/amplitudes && make clean && make
    #    Expect: all four .status targets pass, make exits 0.
    #    Runtime ~10-30 min (sie10.txt loads in seconds; the symbolic
    #    targets run sympy.simplify on the differences).
    #    Watch especially sie05-v3.3.0.symbolic and sie07sie.symbolic:
    #    their verdicts depend on the retargeted REF, so these are the
    #    ones that could genuinely change.

    # 3. Smoke: default lens (SIS) must render
    PYTHONPATH=src python -m CosmoSim -x 10 -y 5

    # 4. SIE default: fails under option (B), renders under option (A)
    PYTHONPATH=src python -m CosmoSim --lens SIE -x 10 -y 5

    # 5. The gz rule still resolves (only the sie15fastsie chain is gone)
    cd Test/amplitudes && make -n all

With option (B), step 4 failing is *expected* -- it documents the
interim, it does not fail the validation.

## 3. The squash, step by step

The idea: a squash collapses the chain into one commit whose tree is
identical to the current tip and whose parent is the merge base.  The
mechanism is a *soft reset*: it moves the branch pointer without
touching the working tree or the index, so the entire net change of
the chain appears staged, ready to commit as one.

    # 0. Safety net: keep the unsquashed chain reachable by name.
    #    This costs nothing and makes every step below reversible.
    git branch backup/task-255-unsquashed task/255/20261223

    # 1. Confirm the departure point (should be 1568b278 = origin/main)
    git merge-base task/255/20261223 origin/main

    # 2. Point the branch at the merge base, keeping all content staged
    git switch task/255/20261223
    git reset --soft $(git merge-base task/255/20261223 origin/main)

    # 3. Everything the 17 commits changed is now one staged diff.
    git status          # the full net change from section 1.2, staged
    git diff --cached --stat

    # 4. Commit it as one (draft message below)
    git commit

    # 5. Verify: the squashed tree must be IDENTICAL to the tip
    git diff backup/task-255-unsquashed task/255/20261223   # must print nothing

Step 5 is the non-negotiable check: an empty diff means the squash
lost nothing.  Only after that is the history rewrite "true".

Why this purges the blobs: the new commit's parent is the main tip,
so the history the push would transmit is main + exactly one commit.
The 121.6 MB blob and its intermediate variants are reachable only
through the old chain -- the `backup/` branch and the reflog, both
purely local.  Delete the backup branch once the PR is merged (and
after that, `git gc` will eventually drop the blobs from the local
store too; nothing was ever pushed).

Common pitfalls: `--soft` keeps the index (use it); `--mixed` (the
default) would unstage everything and invite mistakes; never push the
chain before the squash; do not delete the backup branch until the
squash is verified (step 5) and the work is safely merged.

### Draft squash message

> SIE amplitude test infrastructure and simplification tooling
>
> Net change of the sie15 work, squashed (issue #248, #255):
>
> - ampcompare: parallel key-by-key comparison with --nproc
>   (spawn-pinned pool, parsing distributed across workers); fix the
>   dead --symorder option and the --points docstring default.
> - New bin/simplify_amp.py: simplify amplitude files with sympy.
>   Expressions are parsed with rational=True so the transformation
>   cannot round (parsing float coefficients as sympy Floats instead
>   silently shifts the high-order amplitudes by ~1e-10 relative);
>   --method selects factor_terms or full simplify, --nproc
>   parallelises, and per-key persistence lets interrupted runs
>   resume without recomputing finished keys.
> - Test/amplitudes: comparisons split into symbolic targets
>   (sie05-v3.3.0, sie07sie) and numeric-only targets (sie07fastsie,
>   sie10-v3.4.0) against the shipped tables; run with --nproc 16.
> - Test/amplitudes Makefile: recipes run under bash -o pipefail so
>   a failing comparison fails make (tee no longer masks ampcompare's
>   exit status); the gz extraction rule uses `zcat $< > $@` instead
>   of `gunzip $<`, so the compressed reference survives -- make
>   treats the extracted .txt as an intermediate and deletes it, and
>   match-anything rules cannot chain through it, so the .gz must
>   remain for the rule to fire on the next run.
> - The experimental sie15 tables are removed: the 121.6 MB
>   generation, its simplified variants, and the test reference.
>   The SIE data ships separately via the term-table format
>   (follow-up).
>
> Known interim: getSIEAmplitudes() and the src/CosmoSim build rule
> still name the removed sie15.txt; both are restored by the
> term-table follow-up.

(The last paragraph applies to option (B); drop it if you patch the
two references first, and mention the sie10.txt interim default
instead.)

## 4. The cherry-pick, step by step

Cherry-picking takes a commit's *diff* (what it changed relative to
its own parent) and applies it as a new commit on the current branch.
Hashes change, content and messages carry over.  Order matters,
because each commit's diff assumes the files the earlier ones left
behind.

The five commits from `try/284/sie-termtables`, in order:

| Order | Commit | Brings |
|---|---|---|
| 1 | `503f646d` | `fastsie --tables`: the term-table emitter |
| 2 | `ecb48c5e` | C++ `Amplitudes` table mode; `alpha`/`beta` bindings |
| 3 | `348f2145` | `getSIEAmplitudes()` prefers `sie15.tbl`; `bin/tablecheck.py` |
| 4 | `97189c2a` | `src/CosmoSim/sie15.tbl` (3.2 MB, the order-15 data) |
| 5 | `e2fe7f8c` | `tablecheck` order-aware threshold |

    git switch task/255/20261223      # the squashed tip
    git cherry-pick 503f646d ecb48c5e 348f2145 97189c2a e2fe7f8c

Expected cleanliness (verified against the diffs): none of the five
touches the three files the removal commit changed
(`Test/amplitudes/Makefile`, the `.gz`, `sie15.txt`), and
`AmplitudeManager.py` on the squashed branch is identical to the
parent of these commits, so all five should apply without conflicts.
If one does conflict anyway:

    git status                 # shows the conflicted paths
    # edit each path, then:
    git add <paths>
    git cherry-pick --continue
    # or abandon the whole pick:
    git cherry-pick --abort

Note what the pick fixes and what it does not: commit 3 retargets
`getSIEAmplitudes()` to prefer `sie15.tbl` (with commit 4 supplying
the file), which resolves dangling reference 1 from section 1.3 under
either option (A) or (B).  Dangling reference 2
(`src/CosmoSim/Makefile`) is *not* touched by any of the five
commits -- retarget its rule to the `--tables` emitter as a small
follow-up commit.

## 5. Verification after the cherry-pick

    # 1. Rebuild: the pick changes C++ sources
    cmake --build build -j8 && cmake --install build --prefix "$PWD/src"

    # 2. Quick equivalence check (order 7, seconds)
    PYTHONPATH=src python -m CosmoSim.Roulettes.fastsie 7 4 --output /tmp/o7.txt
    PYTHONPATH=src python -m CosmoSim.Roulettes.fastsie 7 --tables /tmp/o7.tbl
    PYTHONPATH=src python bin/tablecheck.py /tmp/o7.txt /tmp/o7.tbl 20

    # 3. The SIE lens now loads the tables (milliseconds, not minutes)
    PYTHONPATH=src python -c "
from CosmoSim.AmplitudeManager import getSIEAmplitudes
a = getSIEAmplitudes(); print(a.getMaxOrder())"
    PYTHONPATH=src python -m CosmoSim --lens SIE -x 10 -y 5

    # 4. Optional, thorough: the full order-15 equivalence check
    #    (~15 min; the expression side pays the load, not the tables)
    zcat Test/amplitudes/sie15fastsie.txt.gz > /tmp/sie15fastsie.txt
    PYTHONPATH=src python bin/tablecheck.py /tmp/sie15fastsie.txt src/CosmoSim/sie15.tbl 20
    #    Expected verdict: pass at the 1e-5 threshold, per-key values
    #    growing smoothly from ~1e-16 to ~5e-8 (see the term-table
    #    report for the full analysis and the high-precision anchor).

    # 5. The amplitude tests still pass with the picked code
    cd Test/amplitudes && make

## 6. Follow-ups (after the cherry-pick)

1. `src/CosmoSim/Makefile`: retarget the SIE rule to
   `fastsie --tables`.
2. Provenance hardening: generator commit hash and content hash in
   the `.tbl` header; CI regenerates and hash-pins.
3. `find_exp_cof` performance (~3.3 h at order 16; doubles per
   order; clear O(n^2) inefficiencies).
4. The #284 reference-policy decision (orthogonal to all of this).
5. `AmplitudeManager` module docstring: list the shipped files
   accurately once the interim settles.

## 7. Summary of the sequence

1. Validate the tip (section 2) -- optionally patch the two
   dangling references first (section 1.3, option A).
2. Squash to one commit on top of main (section 3), verify the
   empty diff.
3. Manual review.
4. Cherry-pick the five term-table commits (section 4) -- `sie15.tbl`
   included per the shipping decision.
5. Verify (section 5); push only what you have reviewed.
