#!/usr/bin/env python3
# (C) 2026: Hans Georg Schaathun <georg+professor@schaathun.net>
"""
@brief cibuildwheel test driver: runs the CosmoSim test suites
against the installed wheel.  See GitHub issue #185.

This is the cibuildwheel `test-command` (see pyproject.toml).  After
cibuildwheel has built a wheel, it installs the wheel with all its
dependencies into a fresh virtual environment and runs this script
with that environment's interpreter.  Note that cibuildwheel runs the
test command in a temporary directory, not in the project directory,
so pyproject.toml invokes it as `python {project}/bin/cibw_test.py`;
the project root is derived from this script's own location.  The
script then exercises the *installed* package - not the source tree
in src/ - on every platform cibuildwheel builds for (Linux, macOS,
Windows).

What it does, in order:

1. Smoke check: import CosmoSim (which imports the compiled
   CosmoSimPy module) and verify that it resolves from site-packages
   rather than the source tree, then run a tiny single-image render.
   A failure here is always fatal - it usually means a packaging
   problem (missing data files or modules in the wheel).

2. Regression tests: every RegressionTest/ subdirectory with a
   committed test - either a runtest.sh (self-contained tests
   that provide their own single entry point, used by hand, by
   the regressiontest.yml workflow, and here alike) or a
   baseline.config (image tests; the same set the
   regressiontest.yml workflow runs in its image matrix).
   Image tests generate today's output via bin/makeimages.sh
   and compare it with the stored baseline via
   bin/comparetest.sh, through bin/compareimages.sh.  The
   self-contained tests are amplitudes (plain diff of the sorted
   generated amplitude tables against the committed baselines,
   issue #257) and rouletteoutput (the shared makeimages.sh and
   comparetest.sh wrapped in a single entry point, so the
   CSV-output test needs no per-test special cases in the
   workflows - issue #265; the comparison is bin/csvcompare.py's
   row-scaled tolerance, since byte-exact float comparison
   cannot pass on any compiler but the one that made the
   baseline, and the highest-order amplitudes are
   compiler-dependent cancellation noise - issue #262).  The
   amplitudes generators require the fork start method and are
   skipped on Windows (see run_regression).  The
   verdict is the exit status of the comparison.  Regression
   failures are fatal (COSMOSIM_TEST_REGRESSION, default hard);
   see below.

3. Validation tests: every Validation/ subdirectory with a test.sh.
   The included tests check mathematical
   invariants and are expected to pass deterministically, so a
   failure is always fatal.

Per-wheel results (summary, logs, difference images) are collected
in cibw-test-results/<build-id>/ for upload as a CI artifact.

Environment variables:
  COSMOSIM_TEST_REGRESSION  hard (default) - regression failures fail
                            the build, like validation failures
                            soft - run regression tests, record
                            failures without failing the build
                            off  - skip the regression tests
  COSMOSIM_TEST_DIRS        optional space-separated list of test
                            directory names (regression or
                            validation); default: all of them.  Every
                            entry must name a test directory the
                            driver could run - an entry matching
                            nothing, or a selection that leaves no
                            test to run, is fatal rather than a
                            silent no-op (issue #268)
  COSMOSIM_TEST_EXCLUDE     optional space-separated test directories
                            to skip (default: none).  Kept for
                            expected-to-fail probes like roulettes-5
                            before its dataset was pruned (December
                            2026) to exclude the systems where the
                            coarse series exceeds the bound.

The child test scripts are the same POSIX shell scripts used by the
regressiontest.yml workflow.  On Linux and macOS they run under the
system bash; on Windows under Git Bash (bundled with the runner
image), located by find_bash().

Usage:  python bin/cibw_test.py
"""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGRESSION_PARENT = ROOT / "RegressionTest"
VALIDATION_PARENT = ROOT / "Validation"


def resolve_results_dir():
    """Where per-wheel results go.

    Normally cibw-test-results/ in the project directory.  The
    exception is the cibuildwheel Linux build: the project at
    /project inside the container is a *copy*, so anything written
    there is discarded with the container.  cibuildwheel mounts the
    host's root filesystem at /host, though, so when COSMOSIM_TEST_HOST_PROJECT
    names the project's path on the host, results are written
    straight to the host instead.  (pyproject.toml passes that
    variable into the container via environment-pass; the workflow
    sets it to the GitHub workspace.)
    """
    host_project = os.environ.get("COSMOSIM_TEST_HOST_PROJECT", "").strip()
    if host_project and Path("/host").is_dir():
        return Path("/host") / Path(host_project.strip("/")) / "cibw-test-results"
    return ROOT / "cibw-test-results"


RESULTS = resolve_results_dir()


# ----------------------------------------------------------------------
#  Helpers
# ----------------------------------------------------------------------
def find_bash():
    """Locate a POSIX shell for the test scripts."""
    if os.name != "nt":
        return shutil.which("bash") or shutil.which("sh")
    # Windows: prefer Git Bash from the runner image.  Do not just
    # take the first "bash" on PATH - that may be WSL, which cannot
    # run scripts from the Windows filesystem the same way.
    candidates = [
        r"C:\Program Files\Git\bin\bash.exe",
        r"C:\Program Files\Git\usr\bin\bash.exe",
        r"C:\Program Files (x86)\Git\bin\bash.exe",
    ]
    for c in candidates:
        if Path(c).is_file():
            return c
    return shutil.which("bash.exe")


def child_env():
    """Environment for the test scripts: wheel-testing mode."""
    env = os.environ.copy()
    env["COSMOSIM_TEST_INSTALLED"] = "1"
    # Forward slashes also on Windows: the test scripts pass $rootdir
    # through shell (and eval) expansions, which would eat the
    # backslashes of a Windows-style path - e.g. Git Bash + the eval
    # in bin/validation.sh turned D:\a\CosmoSim\CosmoSim into
    # .../aCosmoSimCosmoSim/... (issue #185).  Windows itself accepts
    # forward-slash paths.
    env["rootdir"] = str(ROOT).replace(os.sep, "/")
    env.pop("COSMOSIM_DEVELOPING", None)
    return env


def run_logged(cmd, cwd, logfile, env):
    """Run cmd, streaming output to stdout and logfile.  Return the
    exit status."""
    logfile.parent.mkdir(parents=True, exist_ok=True)
    with open(logfile, "w") as log:
        log.write(f"$ {' '.join(str(c) for c in cmd)}\n")
        log.flush()
        proc = subprocess.Popen(
            cmd, cwd=str(cwd), env=env, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True,
        )
        for line in proc.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            log.write(line)
        return proc.wait()


def copytree_if_exists(src, dest):
    if Path(src).is_dir():
        if Path(dest).exists():
            shutil.rmtree(dest)
        shutil.copytree(src, dest)


# ----------------------------------------------------------------------
#  Test discovery
# ----------------------------------------------------------------------
# COSMOSIM_TEST_EXCLUDE names test directories to skip (default:
# none).  The mechanism is kept for expected-to-fail probes:
# roulettes-5 was excluded until its dataset was pruned (December
# 2026) to the systems where the coarse nterms=5 series stays within
# the masked bound.
DEFAULT_EXCLUDE = ""


def excluded():
    """Test directories to skip, from COSMOSIM_TEST_EXCLUDE."""
    return set((os.environ.get("COSMOSIM_TEST_EXCLUDE",
                               DEFAULT_EXCLUDE) or "").split())


def selected(names):
    """The test directories to run, honouring COSMOSIM_TEST_DIRS."""
    pick = os.environ.get("COSMOSIM_TEST_DIRS", "").split()
    skip = excluded()
    return [n for n in names
            if n not in skip and (not pick or n in pick)]


def regression_candidates():
    """RegressionTest subdirectories with a committed test: a
    runtest.sh (self-contained tests with their own driver, like
    amplitudes/ and rouletteoutput/) or a baseline.config (image
    tests, driven by makeimages.sh and comparetest.sh).  This is
    exactly the set run by regressiontest.yml.  The unfiltered
    set; regression_dirs() applies the selection."""
    if not REGRESSION_PARENT.is_dir():
        return []
    return [d.name for d in sorted(REGRESSION_PARENT.iterdir())
            if d.is_dir()
            and ((d / "baseline.config").is_file()
                 or (d / "runtest.sh").is_file())]


def regression_dirs():
    """The regression tests to run: the candidates that survive the
    COSMOSIM_TEST_DIRS / COSMOSIM_TEST_EXCLUDE selection."""
    return selected(regression_candidates())


def validation_candidates():
    """Validation subdirectories with a test.sh.  The unfiltered
    set; validation_dirs() applies the selection."""
    if not VALIDATION_PARENT.is_dir():
        return []
    return [d.name for d in sorted(VALIDATION_PARENT.iterdir())
            if d.is_dir() and (d / "test.sh").is_file()]


def validation_dirs():
    """The validation tests to run: the candidates that survive the
    selection."""
    return selected(validation_candidates())


def check_selection():
    """Verify the COSMOSIM_TEST_DIRS selection (issue #268).

    A filter that (partially) matches nothing is a typo, and a
    driver that then runs fewer tests - or none - while still
    reporting OVERALL: PASS would silently defeat the hard
    regression gate.  So: every entry must name a test directory
    the driver could run, and filter plus exclusion must leave at
    least one test.  Returns True when the selection is sound;
    prints a FATAL line and returns False otherwise."""
    pick = os.environ.get("COSMOSIM_TEST_DIRS", "").split()
    if not pick:
        return True
    known = set(regression_candidates()) | set(validation_candidates())
    unknown = [p for p in pick if p not in known]
    if unknown:
        print("FATAL: COSMOSIM_TEST_DIRS names no test directory: "
              + " ".join(unknown))
        return False
    if not (regression_dirs() or validation_dirs()):
        print("FATAL: COSMOSIM_TEST_DIRS and COSMOSIM_TEST_EXCLUDE "
              "select no test to run")
        return False
    return True


# ----------------------------------------------------------------------
#  Test steps
# ----------------------------------------------------------------------
def smoke_check(build_dir, env):
    """Import the installed package and render one tiny image.

    Returns True on success.  This is the first time the wheel is
    actually exercised, so packaging problems (missing data files,
    modules, or the compiled extension) surface here.
    """
    print("== Smoke check: import installed CosmoSim ==")
    try:
        import CosmoSim  # noqa: F401  (imports the CosmoSimPy module)
    except Exception as e:
        print(f"SMOKE FAIL: cannot import CosmoSim: {e}")
        return False
    location = Path(CosmoSim.__file__).resolve()
    print(f"CosmoSim imported from: {location}")
    if ROOT / "src" in location.parents:
        print("SMOKE FAIL: CosmoSim resolved from the source tree (src/),"
              " not from the installed wheel - PYTHONPATH leakage?")
        return False

    scratch = build_dir / "smoke"
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)
    print("== Smoke check: tiny render (-x 10 -y 5) ==")
    status = run_logged(
        [sys.executable, "-m", "CosmoSim", "-x", "10", "-y", "5"],
        scratch, scratch / "smoke.log", env)
    if status != 0:
        print(f"SMOKE FAIL: python -m CosmoSim -x 10 -y 5 exited {status}")
        return False
    print("SMOKE PASS")
    return True


def run_regression(name, build_dir, bash, env):
    """One regression test.  Returns True on success.

    A directory with a runtest.sh (amplitudes, rouletteoutput)
    provides its own driver: one invocation whose exit status is
    the verdict, with the *.status files as the evidence.

    The amplitudes test is skipped on Windows: its generators pin
    the fork start method, which Windows does not provide (spawn
    only), so they cannot run there at all - the pin raises
    ValueError immediately rather than deadlocking the pool (see
    the generators' __main__ guards and
    RegressionTest/amplitudes/runtest.sh).

    The others (baseline.config; image tests) are dispatched
    through bin/makeimages.sh and bin/comparetest.sh - the image
    comparison goes through bin/compareimages.sh against the
    baseline directory named in baseline.config - so every
    consumer compares identically.
    """
    tdir = REGRESSION_PARENT / name
    rdir = build_dir / "regression" / name
    rdir.mkdir(parents=True, exist_ok=True)

    if name == "amplitudes" and os.name == "nt":
        print("[regression amplitudes] SKIP on Windows: the "
              "generators require the fork start method, which "
              "Windows does not provide")
        return True

    if (tdir / "runtest.sh").is_file():
        status = run_logged([bash, "runtest.sh"], tdir,
                           rdir / "runtest.log", env)
        verdict = "PASS" if status == 0 else f"FAIL (exit {status})"
        print(f"[regression {name}] runtest: {verdict}")
        for p in sorted(tdir.glob("*.status")):
            shutil.copy2(p, rdir / p.name)
        return status == 0

    ok = True
    for cmd, label in [([bash, "../../bin/makeimages.sh"], "makeimages"),
                       ([bash, "../../bin/comparetest.sh"], "compare")]:
        status = run_logged(cmd, tdir, rdir / f"{label}.log", env)
        verdict = "PASS" if status == 0 else f"FAIL (exit {status})"
        print(f"[regression {name}] {label}: {verdict}")
        if status != 0:
            ok = False
            break  # comparison without output is pointless
    # difference images are the interesting evidence
    copytree_if_exists(tdir / "diff", rdir / "diff")
    return ok


def run_validation(name, build_dir, bash, env):
    """One validation test.  Returns True on success."""
    tdir = VALIDATION_PARENT / name
    rdir = build_dir / "validation" / name
    rdir.mkdir(parents=True, exist_ok=True)
    # output.log: the driver's capture of the whole run.  The script
    # may also write its own test.log, which is copied in below - the
    # two names must not collide.
    status = run_logged([bash, "test.sh"], tdir, rdir / "output.log", env)
    verdict = "PASS" if status == 0 else f"FAIL (exit {status})"
    print(f"[validation {name}]: {verdict}")
    for pattern in ["diff*", "stats*", "montage*", "test.log"]:
        for p in sorted(tdir.glob(pattern)):
            if p.is_dir():
                copytree_if_exists(p, rdir / p.name)
            elif p.is_file():
                shutil.copy2(p, rdir / p.name)
    return status == 0


# ----------------------------------------------------------------------
#  Main
# ----------------------------------------------------------------------
def main():
    build_id = os.environ.get("CIBUILDWHEEL_BUILD_IDENTIFIER",
                              f"local-{sys.implementation.name}"
                              f"{sys.version_info.major}{sys.version_info.minor}")
    build_dir = RESULTS / build_id
    if build_dir.exists():
        shutil.rmtree(build_dir)
    build_dir.mkdir(parents=True)

    regression_policy = os.environ.get("COSMOSIM_TEST_REGRESSION",
                                       "hard").lower()
    if regression_policy not in ("soft", "hard", "off"):
        print(f"Invalid COSMOSIM_TEST_REGRESSION={regression_policy},"
              " using soft")
        regression_policy = "soft"

    if not check_selection():
        return 2

    bash = find_bash()
    if not bash:
        print("FATAL: no POSIX shell (bash) found for the test scripts")
        return 2
    print(f"cibuildwheel test driver - build {build_id}")
    print(f"Regression policy: {regression_policy}")
    print(f"Excluded tests: {' '.join(sorted(excluded())) or 'none'}")
    print(f"Shell: {bash}")

    summary = [f"cibuildwheel test report - {build_id}",
               f"Python: {sys.version}",
               f"Regression policy: {regression_policy}",
               ""]
    failures = []
    regression_failures = []
    start = time.time()

    if not smoke_check(build_dir, child_env()):
        failures.append("smoke")
        summary.append("SMOKE: FAIL (fatal)")
    else:
        summary.append("SMOKE: PASS")

    env = child_env()

    regs = regression_dirs()
    vals = validation_dirs()

    if regression_policy != "off":
        for name in regs:
            if run_regression(name, build_dir, bash, env):
                summary.append(f"REGRESSION {name}: PASS")
            else:
                regression_failures.append(name)
                summary.append(f"REGRESSION {name}: FAIL")
    else:
        summary.append("REGRESSION: skipped (policy off)")

    for name in vals:
        if run_validation(name, build_dir, bash, env):
            summary.append(f"VALIDATION {name}: PASS")
        else:
            failures.append(f"validation/{name}")
            summary.append(f"VALIDATION {name}: FAIL")

    summary.append(f"Tests run: "
                   f"{len(regs) if regression_policy != 'off' else 0}"
                   f" regression, {len(vals)} validation")

    elapsed = int(time.time() - start)
    summary.append("")
    if failures:
        summary.append(f"OVERALL: FAIL - {', '.join(failures)}")
    elif regression_failures and regression_policy == "hard":
        summary.append("OVERALL: FAIL - regression failures: "
                       + ", ".join(regression_failures))
    elif regression_failures:
        summary.append(f"OVERALL: PASS with regression failures "
                       f"(policy {regression_policy}): "
                       + ", ".join(regression_failures))
    else:
        summary.append("OVERALL: PASS")
    summary.append(f"Total time: {elapsed}s")

    report = "\n".join(summary)
    print("\n" + report)
    (build_dir / "summary.txt").write_text(report + "\n")

    return 1 if failures or (regression_failures
                             and regression_policy == "hard") else 0


if __name__ == "__main__":
    sys.exit(main())
