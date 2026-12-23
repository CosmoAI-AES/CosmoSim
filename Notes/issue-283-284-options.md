# SIE Amplitude Tables: Load Time (#283) and Number Semantics (#284)

**Options report — for review, not checked in**

Hans Georg Schaathun / assistant analysis, 22 December 2026
Branch context: `bug/248/sie15` · Related: #248, #255, #283, #284, #133

---

## 1. Background

The SIE Roulette amplitude chain is:

```
sie2026.find_exp_cof()        coefficient/exponent term tables (numpy float64!)
        │
fastsie.symdiff()             tables → sympy expressions (Float coefficients)
        │
libamplitudes (str())         printed as m:s:alpha:beta text (~15–16 sig digits)
        │
sie15.txt                     121.6 MB original / 48.1 MB factor_terms version
        │
C++ Amplitudes (Amplitudes.cpp)
   SymEngine::parse  →  LambdaRealDoubleVisitor::init (LLVM JIT)  →  double eval
```

Three problems motivate this report:

* **#283** — the C++ load of `sie15.txt` takes ~46 min (rational file) vs ~15 min (original).
* **#284** — the tables carry different numeric semantics depending on literal syntax; the SIE data is float64 from birth.
* **#248/#255** — the original file (121.6 MB) exceeds GitHub's 100 MB limit, and the m=15 comparison against the fastsie reference fails the validation gate.

All findings below are measured on this repository (venv 3.13, current conan SymEngine build), December 2026.

---

## 2. Evidence base

### 2.1 The m=15 test failure is generated at the ASCII boundary, not in any calculation

Key (15,0)-α, evaluated with ampcompare's own machinery (lambdify→mpmath, DPS=60, tolerance 1e-40 relative):

| Comparison | Gap | Verdict |
|---|---|---|
| `Float`-parse(original) vs rational file — *the test's comparison* | **1.08e-11** | FAIL |
| `Float`-parse vs `Rational`-parse of the **same** original strings | **1.08e-11** | FAIL — identical to the test gap |
| `Rational`-parse(original) vs rational file — pure `factor_terms` effect | 2.8e-55 | pass (DPS-60 noise) |

Control key (12,1): all pairwise gaps ~1e-56.

Interpretation: ampcompare re-parses the reference's decimal strings as 53-bit binary floats, recovering the generator's float64 values, which sit ~1e-16 away from the exact decimals that the rational file preserved. Catastrophic cancellation in the m=15 sums amplifies that ~1e-16 coefficient slack to ~1e-11 in the evaluated amplitude — 29 orders above the 1e-40 tolerance. `factor_terms` is provably innocent; the generator's float64 intermediates are common to both sides and invisible to this test (they matter only for exact regeneration).

### 2.2 Literal-level parse slack

Of 5,378,933 decimal literals in the original file, **90,814 (1.7%) are lossy** on binary re-parse (max relative slack 1.1e-16) — and they occur **exclusively at m=14 (9,304) and m=15 (81,510)**. These are coefficients whose values cross float64's exact-representation ceiling (~2^52–2^53): integers of the wrong parity / magnitude that a 53-bit binary cannot hold, so the printed decimal and the binary re-parse differ in the last bits.

Per-table inventory:

| Table | Literals | Lossy | Semantics |
|---|---|---|---|
| `pm50.txt`, `sis50.txt` | none (exact integers/rationals) | — | exact |
| `sie05-v3.3.0.txt`, `sie07sie.txt` | none | — | exact |
| `sie07fastsie.txt` | 48,930 decimals (≤7 digits) | 0 | float64-born but round-trips exactly |
| `sie10-v3.4.0.txt` | 227,909 decimals (≤11 digits) | 0 | float64-born but round-trips exactly |
| `sie15fastsie.txt.gz` | 5.38M decimals (≤16 digits) | 90,814 | float64-born, lossy at m≥14 |
| rational `sie15.txt` | none (integers and halves; sole denominator 2) | — | exact |

### 2.3 C++ load-time benchmark

Single-key files through `Amplitudes(fn)` (wall seconds / peak RSS GB), four variants per key:

* **A** — original decimal literals, original structure
* **B** — `p/q` literals, `factor_terms` structure (the shipped rational file's form)
* **C** — `p/q` literals, original structure (syntax isolated)
* **D** — decimals zero-padded to 25 significant digits, original structure

| Key | A | B | C | D |
|---|---|---|---|---|
| (5,2) | 0.02 / 0.04 | 0.03 / 0.04 | 0.02 / 0.04 | 0.02 / 0.04 |
| (10,5) | 1.93 / 0.11 | 2.21 / 0.08 | 1.62 / 0.11 | 1.64 / 0.11 |
| (15,8) | 62.6 / 0.55 | **176.2** / 0.25 | 61.7 / 0.56 | 61.0 / 0.56 |

Conclusions:

1. **Number-literal syntax has no measurable load-time effect** (A ≈ C ≈ D at every order). Exact-rational `p/q` storage is free.
2. **The `factor_terms` restructuring is the entire 46-vs-15-minute difference** (~2.8× at m=15). The cost sits in LLVM lambda compilation over the restructured tree, not in parsing.
3. A file with exact literals and the **original** structure (variant C) loads exactly as fast as the original — exactness can ship without load-time penalty.
4. (Side finding: sympy reacts oppositely — the rational file parses ~2× and evaluates ~3× *faster* than the original line, 58 s+8.6 s vs 117 s+25 s for (15,0)-α.)

### 2.4 Build configuration facts

* `HAVE_SYMENGINE_MPFR` is `#undef` in this build → **every decimal literal parses as `real_double` (float64) regardless of digit count**. The ">15 significant digits → MPFR" parser rule does not exist here.
* SymEngine ships cereal-based **portable binary serialization** of expression trees (DAG-deduplicating), but it is **disabled** in this build (no cereal define).
* There is **no serialization for compiled LLVM lambda visitors** — a compiled-lambda cache is impossible with current SymEngine.
* The SymEngine header itself recommends reusing one `Parser` instance instead of per-call `SymEngine::parse()` (Amplitudes.cpp calls it ~160×).

### 2.5 Corrected semantics chart

| Component | Semantics |
|---|---|
| `sie2026.find_exp_cof()` | **float64** (numpy coefficient arrays) |
| `fastsie.symdiff()` → `libamplitudes` | float64 in sympy `Float`s (~15.95 dps), printed ≈15–16 sig digits |
| Original/reference tables | **float64 semantics in decimal form** (lossy at m≥14) |
| `bin/simplify_amp.py` (`rational=True`) | exact `Rational`, exact rearrangement |
| Rational `sie15.txt` | **exact** (integers and halves) |
| C++ `Amplitudes` load | `p/q`/integers → exact; **all decimals → `real_double`** (this build has no MPFR) |
| C++ evaluation | float64 by design, regardless of load semantics |
| `ampcompare` | decimal strings → sympy `Float`; mpmath DPS=60; 1e-40 relative; compares *as-written string semantics* |

---

## 3. Options for #283 (load time)

### O1. Status quo
Ship the original file (15 min load). Baseline; leaves the semantics problem and the file-size problem untouched.

### O2. Reuse a single `SymEngine::Parser` instance
One-line-ish change in `Amplitudes.cpp`. **Negligible gain**: the benchmark shows parse-path costs are not the bottleneck (syntax variants A/C/D indistinguishable).

### O3. Parallelise parse+init across threads
The 160 parse+compile pairs are independent. Gains bounded by the 9 heavy keys; risks: LLVM compile thread-safety unverified, ~0.5 GB peak per m=15 key (OOM context, cf. #133), added concurrency complexity. **Not recommended** — unnecessary once the structural cause is addressed.

### O4. Cache compiled lambdas
**Impossible**: SymEngine cannot serialize `LambdaRealDoubleVisitor`.

### O5. Cereal binary serialization of expression trees (`.bin` sidecar)
Exists in the SymEngine source, disabled in this build. Would eliminate ASCII parsing and all number-dispatch semantics at load; DAG dedup would shrink files. But the benchmark shows parsing is a minor cost — **the JIT compile remains**, so the 46/15-min problem is not solved. Worth considering only as a semantics measure; largely superseded by exact `p/q` ASCII (which is free, §2.3) and by term-tables.

### O6. Structure control for shipped `.txt`
Do not apply `factor_terms` to the shipped file: exact literals (`p/q`) with the original structure (variant C) loads as fast as the original (62 s vs 176 s for (15,8)). Alternatively the m=15 splice (option (b) of #248) restores the 15-min status quo. **Cheap and effective for load time; does not reduce minutes to seconds, and the file remains >100 MB uncompressed.**

### O7. Sampled/numeric tables
The `SampledLens` path already exists for numeric consumers. Loses symbolic evaluation generality; a partial answer.

### O8. Term-table representation (recommended — §5)
Load becomes reading a few MB of small integer/rational tuples: **milliseconds**. Dissolves #283 rather than mitigating it.

| Option | Load-time gain | Effort | Risk | Notes |
|---|---|---|---|---|
| O1 status quo | — | — | — | leaves #284/#248 open |
| O2 parser reuse | ~0 | trivial | none | do it as hygiene anyway |
| O3 parallel load | ≤~3× | moderate | OOM/threads | not worth it |
| O4 lambda cache | impossible | — | — | SymEngine limitation |
| O5 binary trees | minor | moderate | build change | JIT still dominates |
| O6 structure control | ~3× | small | low | still minutes, still >100 MB |
| O7 sampled tables | large | moderate | medium | loses symbolic use |
| O8 term-tables | **total** | moderate | medium (new C++ logic) | solves #284/#248 too |

---

## 4. Options for #284 (semantics)

### P1. Document as-is
Write down the dispatch rules (decimal→float64, `p/q`→exact, the build's lack of MPFR) and declare the float64-born data canonical. Cheapest; leaves the root cause (float64 generator) and the lossy-literal cliff in place. **Insufficient alone**, but the documentation half of every other option.

### P2. Canonical exact-rational ASCII + exact generator
Make `find_exp_cof()` exact (`fractions.Fraction`), emit `p/q`/integer literals end-to-end. Fixes the semantics at birth; the benchmark proves it is **free at load time** (syntax irrelevant). Still ships a >100 MB file and minutes-scale loads; and the reference-table policy question remains (exact data vs float64-born references differ ~1e-16 *by design*, and the m=15 cross-validation tolerance question reappears at the new boundary).

### P3. Semantics-aware comparison tolerance
Teach ampcompare that comparing exact vs float64-born data carries a representation-noise floor (order-dependent, e.g. tolerance scaled by amplification). **Risky**: a per-order tolerance model can mask real errors; only needed if we keep float64-born references as anchors.

### P4. Reference-table policy (sub-decision of P2/P3)
(a) Regenerate references exactly too — clean, but the `Test/amplitudes` tables stop being independent as-born anchors (v3.3.0/v3.4.0 provenance is lost); (b) freeze references, compare with a documented, derived tolerance (needs P3-style machinery); (c) keep float64-born data as the shipped canonical (contradicts standardisation).

### P5. Binary exact-rational storage (cereal)
Exactness with no ASCII number dispatch at all; requires enabling cereal in the conan recipe. Superseded: exact `p/q` ASCII achieves the same semantics with zero new machinery and no build changes (P2).

### P6. Term-table representation (recommended — §5)
The tables *are* the exact rationals; no ASCII numbers exist in the load path at all. The `.txt` form becomes a derived artifact for sympy consumers. The reference policy (P4) is still required for cross-validation.

---

## 5. Recommended architecture: the term-table representation

The `sie-calculations` draft (Martin) stores each SIE potential derivative as a term list — rows of `[coefficient, exponents over the 8 base quantities (x, y, x′, y′, f, f′, R, R′)]` — and assembles α/β(m,s) from derivatives via the Γ-rule, with the first-order asin/asinh case handled specially. **This is exactly `sie2026.find_exp_cof()`'s representation**: the Python generator already computes these tables and then *expands* them into 121 MB of generic algebra. The draft proves the C++ evaluation side works (~140 lines, no SymEngine, no parsing). Its defects are precisely the hand-coding we must remove: hand-copied `constexpr` arrays, `int`-only coefficients, fixed caps (320 terms/derivative, 66 derivative entries, m≤9).

Proposed pipeline — *automated filters with a transparent audit trail, nothing hand-coded*:

1. **Exact generator**: `find_exp_cof(order=17)` in `fractions.Fraction` (this is P2's standardisation, independently valuable).
2. **Emitter**: compact table file (few MB; the information content of 121 MB of algebra) with a provenance header — generator commit, options, content hash.
3. **`TableAmplitudes` (C++)**: implements the existing `Amplitudes` interface (`alpha`/`beta`/`isDefined`/`getMaxOrder`); evaluator logic from the draft, productionised (rational coefficients, no fixed caps, hot loops clean). `AmplitudeManager` routes SIE to it; pm/sis stay on the symbolic path.
4. **Filter A (mathematical equivalence)**: tables → sympy assembly (`symdiff()` already implements this direction) → ampcompare against the existing pipeline output. Proves tables ≡ formulas, exactly.
5. **Filter B (C++ correctness)**: `TableAmplitudes` vs the SymEngine-loaded `Amplitudes` at ampcompare's sample points — a new `Test/amplitudes` target.
6. **Provenance**: hash-pinned tables, regenerated and checked by CI; every artifact traceable to the generator commit.
7. **`.txt` demoted** to a derived artifact (sympy consumers, symbolic tests), no longer the shipped load path.

**Risks**: new C++ assembly logic (Γ factors, Dl powers, derivative indexing) — mitigated by Filter B; the reference policy (P4) is still an open decision; format choice for the table file (JSON vs binary vs generated code) to be settled in design.

**Phasing**:
* Phase 1 — exact generator + emitter + Filter A. (Validates the standardisation *independently* of any C++ work; immediately unblocks the #284 semantics decision.)
* Phase 2 — `TableAmplitudes` + Filter B.
* Phase 3 — switch `AmplitudeManager` default; update tests/docs.
* Phase 4 — documentation in the Roulettes module (file format, semantics, audit trail).

---

## 6. Interplay with the shipping decision (#248/#255)

* Term-tables dissolve the file-size problem (few MB) and the load time, but are Phase-2-dependent.
* Interim measures that can ship sooner: the **variant-C file** (exact literals, original structure) — loads at original speed and is exact — but is still ~110+ MB uncompressed, so it still needs the gzip mechanism or Git LFS; the **m=15 splice** (option (b)) remains the minimal green-gate path for the current branch.
* Holding the `bug/248/sie15` PR until term-tables is the cleaner sequencing if the timeline allows.

---

## 7. Open decisions

- [ ] Adopt term-tables as the target architecture (§5)?
- [ ] Reference-table policy: regenerate exactly / freeze with derived tolerance / other (§4 P4)?
- [ ] Interim ship for #248: hold, splice, or variant-C+gzip (§6)?
- [ ] Table file format: JSON / binary / generated C++ (§5.2)?
- [ ] Apply O2 (parser reuse) as hygiene in `Amplitudes.cpp` regardless?
- [ ] Documentation placement and scope in the Roulettes module (§5 Phase 4)?
