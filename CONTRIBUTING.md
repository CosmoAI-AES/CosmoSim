# Contributing to CosmoSim

This document describes the branch policy and the path from a code
change to a release.  The policy is enforced by branch protection and
CI — not by convention.

## Branching model

`main` is the only long-lived branch.  It is the default branch, it is
always in a releasable state, and it is protected:

- no direct pushes — all changes arrive through pull requests;
- required checks must pass before merging (see below);
- force pushes and deletions are blocked, for admins included;
- head branches are deleted automatically on merge.

All development happens on short-lived branches, named by type and
issue number:

| Prefix    | Purpose        | Example             |
|-----------|----------------|---------------------|
| `bug/`    | bug fixes      | `bug/245/gil`       |
| `feature/`| new features   | `feature/243/fastersie` |
| `refactor/`| refactoring  | `refactor/197/args` |

There are no long-lived `release/*` branches — released states are
recorded by version tags, which point into `main`.

## Pull requests

1. Branch off `main`, do the work in small commits.
2. Open a PR against `main`.
3. CI runs the **required checks**: `build` and `validation-test`
   (Linux build with one Python version plus the validation suites).
   The PR cannot merge until they pass.
4. Review comments must be resolved before merging.
5. Merge and let GitHub delete the head branch.

The regression tests are **advisory**: they are known to fail
inconsistently across platforms due to numerical noise, so they do
not run on PRs and do not gate merges.  They run on pushes to `main`
for manual evaluation.  (The `roulette-vs-raytrace`
validation suite is currently excluded from the PR gate as well; it
fails deterministically until the roulette amplitudes table supports
the orders the test requests, and will be re-included once fixed.)

## Test directories

| Directory | Role | Automation |
|---|---|---|
| `Validation/` | deterministic invariant checks | gates PRs (`prbuild.yml`); runs in wheel tests |
| `RegressionTest/` | image-baseline regression tests | advisory; runs on `main` pushes and in wheel tests |
| `Test/` | ad hoc review and manual analysis — exploratory tests and report generators with no pass/fail verdict (see `Test/README.md`) | never — no CI workflow or automated test driver may reference it |

New automated tests go to `Validation/` (deterministic invariants)
or `RegressionTest/` (image baselines, advisory).  Anything that
cannot produce a pass/fail verdict belongs in `Test/` and stays out
of automation.

## Releases

Releases are **tag-driven**; the version tag is the single source of
truth for what was published.

1. Open a release PR against `main` that bumps `__version__` in
   `src/CosmoSim/__init__.py` and adds a `CHANGELOG.md` entry.
2. Merge the PR, then tag the merge commit and push the tag:

   ```bash
   git tag vX.Y.Z
   git push origin vX.Y.Z
   ```

3. The tag push triggers the release workflow, which builds the
   wheels and sdist **once**, then publishes based on the tag name:

   | Tag            | Destination |
   |----------------|-------------|
   | `vX.Y.ZbN`, `vX.Y.ZrcN` (any non-final tag) | TestPyPI |
   | `vX.Y.Z` (final, exactly) | PyPI, then a GitHub release with the sdist |

   The GitHub release is created only after the PyPI upload has
   succeeded, so the two publication records always correspond to the
   same build and commit.  A mistyped tag degrades to a TestPyPI
   upload — it can never reach PyPI.

4. Only maintainers (ruleset bypass actors) can push `v*` tags; the
   tag ruleset rejects attempts by anyone else.  If a deployment
   fails with nothing published, a maintainer may move the tag to a
   fixed commit (delete and re-push); the tag stays the single
   source of truth, and no artifact ever existed at the old
   position.

### Maintenance branches

A released minor line is maintained on its `release/X.Y` branch,
cut from the release tag and kept on origin:

```bash
git branch release/X.Y vX.Y.0
git push -u origin release/X.Y
```

Bug fixes for the line go through PRs into `release/X.Y` (the
branch is not protected; keep the PR discipline by convention)
and are released by tagging the branch tip.  A release from a
maintenance branch deliberately excludes later development on
`main`.  A fix that also applies to `main` must be mirrored
there, so no fix lives only on a release branch.

### Hotfixes

Branch from the released tag (`git checkout -b bug/NNN/desc vX.Y.Z`),
fix, open a PR against `main`, merge, and tag the patch release.
For an old minor line, fix it on its `release/X.Y` branch instead
(see Maintenance branches) and tag the patch there.

## What not to do

- Do not bump versions on side branches.
- Do not push directly to `main` (it is rejected).
- Do not push version tags pointing at commits outside `main` or
  a `release/X.Y` branch tip.
