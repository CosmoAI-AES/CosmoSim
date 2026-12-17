---
jupyter:
  jupytext:
    formats: ipynb,md
    text_representation:
      extension: .md
      format_name: myst
      format_version: 0.13
  kernelspec:
    display_name: Python 3
    language: python
    name: python3
---

# Tweak: what do the roulette amplitudes encode?

The Roulette model represents the lens deflection locally by a series
around a reference point, with coefficients — the **roulette
amplitudes** $\alpha_m^{(s)}$ and $\beta_m^{(s)}$ — indexed by the
order $m$ of the term and the angular harmonic $s$.  This notebook
visualises what the individual amplitudes encode in terms of **image
morphology**: individual $m=5$ amplitudes (the highest-order terms of
the `nterms 5` series) are scaled up, scaled down, or zeroed in the
exported amplitude table, and the systems are resimulated from the
tweaked tables.  The $m=5$ terms are the finest structural detail the
series can represent; perturbing them perturbs exactly that detail.

This is **exploratory**, not a validation: there is no pass/fail
criterion, the aim is human inspection of the panels.  The workflow is
the one validated by `Validation/resim/` — amplitudes exported by a
one-step roulette simulation, resimulated with the
`RouletteRegenerator` (`--roulette`) — applied to deliberately
perturbed tables.

Revamped (December 2026) from the v3.0-era `LegacyTest/tweak2`
(`tweak.sh`, `tweak.py`, and the `tweak.tex` report), whose shell
pipeline this notebook replaces; the LaTeX montage becomes inline
figures.

## The paired notebook

`tweak2.md` (this file) is the source kept in git; the executed
`tweak2.ipynb` is its pair, regenerated with jupytext:

```
jupytext --to ipynb --execute tweak2.md
```

Editing the markdown (or the notebook in Jupyter, which updates the
pair on save) and re-running the command above refreshes the notebook
with outputs.  The scratch files (`Raytrace/`, `Original/`,
`roulette*.csv`, `roulette-*/`) are regenerated on execution and are
not committed.

## Setup

The notebook must be run from its own directory, with the testing
environment interpreter (`Setup/testvenv.sh`; the one that has the
local `CosmoSim` build on its path).  The repository root is two
levels up.

```{code-cell} python
import os, sys, subprocess

rootdir = os.path.abspath(os.path.join(os.getcwd(), os.pardir, os.pardir))
srcdir = os.path.join(rootdir, "src")
sys.path.insert(0, srcdir)
os.environ["PYTHONPATH"] = srcdir
print("repository root:", rootdir)

import cv2 as cv
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams["figure.dpi"] = 80

NT = 5      # nterms; the tweaked amplitudes are the m=5 (highest-order) terms
Z = 600     # image size

def run(*args):
    """Run the CosmoSim CLI in the repository environment."""
    cmd = [sys.executable, "-m", "CosmoSim"] + [str(a) for a in args]
    print("$", " ".join(cmd), flush=True)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr)
        raise RuntimeError(f"simulation failed: {args}")
```

## The dataset

Eight SIS-lensed systems with elliptical Gaussian sources at arbitrary
positions — carried over from the legacy tweak test (the obsolete
`chi`/`R`/`phi` polar columns reduced to the Cartesian `x`/`y`).

```{code-cell} python
data = pd.read_csv("dataset.csv")
data
```

## Baseline simulation

Each system is simulated twice:

+ **`Raytrace/`** — exact raytracing, the physical reference;
+ **`Original/`** — one-step roulette simulation (`nterms 5`,
  `xireference` mode, the default), exporting the amplitudes to
  `roulette.csv`.

```{code-cell} python
run("--model", "Raytrace", "-Z", Z, "--csvfile", "dataset.csv", "-D", "Raytrace")
run("--model", "Roulette", "-n", NT, "-Z", Z, "--csvfile", "dataset.csv",
    "--outfile", "roulette.csv", "-D", "Original")
```

## The tweaked amplitude sets

Eight amplitude tables are derived from `roulette.csv`, mirroring the
legacy tweak sets.  The single-coefficient tweaks target
$\alpha_5^{(2)}$ and $\beta_5^{(2)}$; the multi-coefficient tweaks
scale the six $m=5$ harmonics $s = 2, 4, 6$ of $\alpha$ and $\beta$
(the $s = 0$ axisymmetric term is left alone, as in the legacy test).

```{code-cell} python
alab = [f"alpha[5][{s}]" for s in (2, 4, 6)]
blab = [f"beta[5][{s}]" for s in (2, 4, 6)]
src = pd.read_csv("roulette.csv")

frames = {"roulette-base": src.copy()}
df = src.copy(); df["beta[5][2]"] *= 10;   frames["roulette-beta"] = df
df = src.copy(); df["beta[5][2]"] = 0;    frames["roulette-beta0"] = df
df = src.copy(); df["alpha[5][2]"] *= 10; frames["roulette-alpha"] = df
df = src.copy(); df["alpha[5][2]"] = 0;   frames["roulette-alpha0"] = df
df = src.copy(); df[alab] *= 10;          frames["roulette-alphas"] = df
df = src.copy(); df[alab + blab] *= 10;   frames["roulette-ab"] = df
df = src.copy(); df[alab + blab] *= 0.1;  frames["roulette-min"] = df

descriptions = {
    "roulette-base":    "as exported (control)",
    "roulette-beta":    "beta[5][2] increased by a factor 10",
    "roulette-beta0":   "beta[5][2] set to zero",
    "roulette-alpha":   "alpha[5][2] increased by a factor 10",
    "roulette-alpha0":  "alpha[5][2] set to zero",
    "roulette-alphas":  "alpha[5][s], s=2,4,6, increased by a factor 10",
    "roulette-ab":      "alpha[5][s] and beta[5][s] increased by a factor 10",
    "roulette-min":     "alpha[5][s] and beta[5][s] decreased by a factor 10",
}
for name, frame in frames.items():
    frame.to_csv(f"{name}.csv", index=False)
pd.Series(descriptions).to_frame("tweak")
```

## Resimulation

Each table is resimulated with the `RouletteRegenerator`; the image
`image-XXXX.png` of each set is drawn from exactly the amplitudes in
the table.

```{code-cell} python
for name in frames:
    run("--roulette", f"{name}.csv", "-n", NT, "-Z", Z, "-D", name)
```

As a sanity check, the untweaked round trip must reproduce the one-step
image pixel for pixel (the property validated by `Validation/resim/`):

```{code-cell} python
for fn in data["filename"]:
    a = cv.imread(f"Original/{fn}", cv.IMREAD_GRAYSCALE)
    b = cv.imread(f"roulette-base/{fn}", cv.IMREAD_GRAYSCALE)
    print(f"{fn}: max |roulette-base - Original| = {np.abs(a - b).max()}")
```

## How much do the tweaks matter?

The relative norm (Euclidean distance per pixel) of each tweaked image
against the untweaked resimulation, over the whole raster:

```{code-cell} python
rows = []
for name in frames:
    if name == "roulette-base":
        continue
    vals = []
    for fn in data["filename"]:
        a = cv.imread(f"roulette-base/{fn}", cv.IMREAD_GRAYSCALE).astype(float)
        b = cv.imread(f"{name}/{fn}", cv.IMREAD_GRAYSCALE).astype(float)
        vals.append(np.linalg.norm(a - b) / a.size)
    rows.append({"tweak": descriptions[name], "mean relnorm": np.mean(vals),
                 "max relnorm": np.max(vals)})
pd.DataFrame(rows)
```

## The report

One 3×3 panel per system, in the order of the legacy LaTeX report:
exact reference and correct resimulation in the first row, the
perturbations below.

```{code-cell} python
:tags: [hide-input]

panels = [
    ("Raytrace",        "Raytrace (exact)"),
    ("roulette-base",   "Roulette m=5 (correct)"),
    ("roulette-alphas", "alpha[5][s] x 10 (s=2,4,6)"),
    ("roulette-alpha",  "alpha[5][2] x 10"),
    ("roulette-ab",     "alpha[5][s], beta[5][s] x 10"),
    ("roulette-beta",   "beta[5][2] x 10"),
    ("roulette-min",    "alpha[5][s], beta[5][s] x 0.1"),
    ("roulette-alpha0", "alpha[5][2] = 0"),
    ("roulette-beta0",  "beta[5][2] = 0"),
]
for fn in data["filename"]:
    fig, axes = plt.subplots(3, 3, figsize=(10.5, 10.5))
    for ax, (dirname, title) in zip(axes.flat, panels):
        im = cv.imread(f"{dirname}/{fn}", cv.IMREAD_GRAYSCALE)
        ax.imshow(im, cmap="gray", vmin=0, vmax=255)
        ax.set_title(title, fontsize=9)
        ax.axis("off")
    fig.suptitle(fn)
    fig.tight_layout()
    plt.show()
```

## Observations

+ The untweaked round trip is pixel-perfect — the exported amplitudes
  suffice to reproduce the image exactly.
+ All the $m=5$ perturbations change the images by relative norms of
  order 1e-2 to 5e-2: clearly visible restructuring of the arcs, but
  no gross displacement.  The lower-order terms dominate the image
  positions and overall shape; the $m=5$ terms carry the finest
  structural detail the `nterms 5` series can represent.
+ A single coefficient ($\alpha_5^{(2)}$ or $\beta_5^{(2)}$) zeroed or
  inflated has the weakest effect; scaling the six $m=5$ harmonics
  together (either up or down) has the strongest — the harmonics
  contribute jointly to the same structural features.
+ Decreasing the $m=5$ terms by a factor ten distorts the image by
  about as much as increasing them: the terms carry a proportionate
  share of the image, not a negligible correction.
