#!/usr/bin/env python3
# (C) 2026: Hans Georg Schaathun <georg+professor@schaathun.net>
"""
@brief Read a roulette amplitudes file, simplify every formula with
sympy, and write the file back in the same format.  See issue #248.

Each line of the input file has the format  m:s:alpha:beta  where
alpha and beta are sympy expressions in x, y, f, p, and g.  The
output file uses the same format and the same key order, with each
expression replaced by its simplified form.

Keys are simplified in parallel, one worker process per key at a
time; --nproc sets the number of workers (default: all CPUs).  The
start method is pinned to spawn explicitly: the worker is a top-level
function of a __main__-guarded script, which spawn handles correctly
on every Python version, avoiding the fork-vs-spawn start-method
change that hung the amplitudes generators (PR #277 / issue #257).

Each key's result is written to a .parts directory beside the output
as soon as it completes, and a rerun resumes from there - a killed
run (timeouts, OOM) costs at most the keys that were in flight, not
the whole file.  The directory is removed once the output is
complete.

The expressions are parsed with rational=True and rearranged in exact
rational arithmetic, so the transformation cannot round.  Parsing the
float coefficients as sympy Floats instead silently shifts the
high-order amplitudes by ~1e-10 relative: Float arithmetic rounds
differently when factor_terms reassociates the expression (found via
Test/amplitudes; see issue #248).  --method simplify runs sympy's
full simplify instead of factor_terms - exact in the same rational
arithmetic, but computationally infeasible above order 7.

Usage: python bin/simplify_amp.py [--method M] [--nproc N] INPUT OUTPUT
"""
import argparse
import multiprocessing
import os
import sys
import time

import sympy


def simplify_key(record):
    """Worker: simplify one (index, m, s, alpha, beta, method) record."""
    idx, m, s, alpha, beta, method = record
    a = sympy.sympify(alpha, rational=True)
    b = sympy.sympify(beta, rational=True)
    if method == "simplify":
        a = sympy.simplify(a)
        b = sympy.simplify(b)
    else:  # factor_terms: exact, and tractable at any order
        a = sympy.factor_terms(a)
        b = sympy.factor_terms(b)
    return idx, m, s, f"{a}", f"{b}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--nproc", type=int, default=None, metavar="N",
                    help="number of worker processes (default: all CPUs)")
    ap.add_argument("--method", choices=("factor_terms", "simplify"),
                    default="factor_terms",
                    help="simplification (default: factor_terms)")
    ap.add_argument("input", help="amplitudes file to read (m:s:alpha:beta lines)")
    ap.add_argument("output", help="simplified file to write (same key order)")
    opts = ap.parse_args()
    nproc = opts.nproc if opts.nproc and opts.nproc > 0 else (os.cpu_count() or 1)

    records = []
    with open(opts.input) as fi:
        for line in fi:
            line = line.rstrip("\n")
            if not line.strip():
                continue
            parts = line.split(":", 3)
            if len(parts) != 4:
                print(f"SKIP malformed line: {line[:60]!r}", file=sys.stderr, flush=True)
                continue
            m, s, alpha, beta = parts
            records.append((len(records), m, s, alpha, beta, opts.method))

    t0 = time.time()
    parts_dir = opts.output + ".parts"
    os.makedirs(parts_dir, exist_ok=True)
    out = [None] * len(records)
    for fn in os.listdir(parts_dir):
        if not fn.isdigit():
            continue
        idx = int(fn)
        if 0 <= idx < len(records):
            with open(os.path.join(parts_dir, fn)) as fh:
                out[idx] = fh.read().rstrip("\n")
    todo = [rec for rec in records if out[rec[0]] is None]
    print(f"{len(records) - len(todo)}/{len(records)} keys resumed; "
          f"{len(todo)} to go", flush=True)

    if todo:
        ctx = multiprocessing.get_context("spawn")
        with ctx.Pool(nproc) as pool:
            done = 0
            for idx, m, s, a, b in pool.imap_unordered(
                    simplify_key, todo, chunksize=1):
                line = f"{m}:{s}:{a}:{b}"
                out[idx] = line
                tmp = os.path.join(parts_dir, f"{idx}.tmp")
                with open(tmp, "w") as fh:
                    fh.write(line + "\n")
                os.replace(tmp, os.path.join(parts_dir, str(idx)))
                done += 1
                print(f"[{done}/{len(todo)}] {m}:{s} done "
                      f"({time.time()-t0:.0f}s elapsed)", flush=True)

    with open(opts.output, "w") as fo:
        for line in out:
            fo.write(line + "\n")
    for fn in os.listdir(parts_dir):
        os.unlink(os.path.join(parts_dir, fn))
    os.rmdir(parts_dir)
    print(f"wrote {len(records)} keys to {opts.output} in {time.time()-t0:.0f}s "
          f"using {nproc} workers")


if __name__ == "__main__":
    main()
