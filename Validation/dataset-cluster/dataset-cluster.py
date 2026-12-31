"""Validation of the cluster dataset generation (the draw side of
src/CosmoSim/dataset.py).

Three properties are pinned:

1.  lensSpec() honours the `[cluster] maxrelativelocation` knob:
    every constituent is drawn within that factor of its own
    Einstein radius of the cluster origin, for explicit factors
    0.5 and 3.0 and for the default (absent key, 1.2).  Before the
    fix the knob was dead - a tuple-key lookup always returned the
    default - so the explicit factors distinguish the fixed read
    from the old behaviour.

2.  The constituent mode is drawn from the `lens` section's
    `mode`/`modes` key - a single string or a list, as for
    singletons - so members of one cluster may be mixed-mode.  The
    specification strings are well-formed per mode, and the cluster
    lens builds from a drawn cluster row.

3.  rndsource() reads the source-position factor `r-relativemax`
    from the `[position]` section (with `r-min` and `phi-min`) in
    both the `relative` and the `critical` position systems, and
    no longer from the top level of the TOML file.

Run through the validation driver, which sets up the Python
environment (repository root, PYTHONPATH, interpreter) via
bin/env.sh:

    sh test.sh
"""
import sys
import random

import numpy as np

from CosmoSim import CosmoSimPy as cs
from CosmoSim.dataset import ( lensSpec, lensSpec2String,
        rndsource, tomldefaults )
from CosmoSim.CLI.Generators import ClusterLens

fails = []


def check(name, ok, detail=""):
    print(f"[{'OK ' if ok else 'FAIL'}] {name}"
          f"{(': ' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


def mktoml(**sections):
    """A TOML structure with the standard sections, updated with
    the caller's overrides."""
    toml = {}
    tomldefaults(toml)
    toml.update(sections)
    return toml


CLUSTER = { "count": 4 }
LENS = { "mode": "SIE",
         "einstein-min": 5.0, "einstein-max": 20.0,
         "orientation-min": 0.0, "orientation-max": 180.0,
         "ellipseratio-min": 0.3, "ellipseratio-max": 0.9 }


# ------------------------------------------------- placement bound --
def worst_excess(factor, key=None):
    """The worst violation of the placement bound over N draws:
    max |r| / (factor * eR), which must stay <= 1."""
    cluster = dict(CLUSTER)
    if key is not None:
        cluster["maxrelativelocation"] = key
    toml = mktoml(lens=dict(LENS), cluster=cluster)
    worst = 0.0
    for _ in range(200):
        ls = lensSpec(toml)
        r = np.hypot(ls[1], ls[2])
        worst = max(worst, r / (factor * ls[3]))
    return worst


random.seed(312)
w05 = worst_excess(0.5, 0.5)
w30 = worst_excess(3.0, 3.0)
wd = worst_excess(1.2)          # key absent: the default bound
check("maxrelativelocation 0.5 bounds the member position",
      w05 <= 1.0 + 1e-9, f"worst ratio {w05:.3f}")
check("maxrelativelocation 3.0 bounds the member position",
      w30 <= 1.0 + 1e-9, f"worst ratio {w30:.3f}")
check("default (absent key) bounds at 1.2",
      wd <= 1.0 + 1e-9, f"worst ratio {wd:.3f}")

# ------------------------------------------------------ mode lists --
toml = mktoml(lens={ **LENS, "mode": ["SIS", "SIE"] }, cluster=dict(CLUSTER))
random.seed(313)
modes = set()
fields_ok = True
for _ in range(200):
    ls = lensSpec(toml)
    modes.add(ls[0])
    spec = lensSpec2String(ls).split("/")
    expect = 6 if ls[0] == "SIE" else 4
    if len(spec) != expect:
        fields_ok = False
check("mode list draws both SIS and SIE members",
      modes == {"SIS", "SIE"}, f"drawn: {sorted(modes)}")
check("spec strings have the mode-specific field count", fields_ok)

toml = mktoml(lens={ **LENS, "mode": ["SIS", "SIE"] }, cluster=dict(CLUSTER))
random.seed(314)
specs = [ lensSpec2String(lensSpec(toml), verbose=0) for _ in range(4) ]
cluster_string = ";".join(specs)
ncomp = cluster_string.count(";") + 1
try:
    cl = ClusterLens(cluster_string, verbose=0)
    built = True
except Exception as e:
    built = False
    print(f"[info] ClusterLens build failed: {e}")
check("a drawn mixed-mode cluster builds as a ClusterLens",
      ncomp == 4 and built, f"{ncomp} components")

# --------------------------------------------------- r-relativemax --
def source_radii(toml, einstein, n=200, lens=None):
    random.seed(315)
    radii = []
    for _ in range(n):
        s = rndsource(toml, einstein=einstein, lens=lens, verbose=0)
        radii.append(float(s["R"]))
    return np.array(radii)


pos = { "r-min": 1.0, "r-relativemax": 1.2, "phi-min": 0, "phi-max": 360 }
toml = mktoml(source={"position": "relative"}, position=dict(pos))
R = source_radii(toml, 10.0)
check("relative positioning: R <= r-relativemax * eR ([position])",
      R.max() <= 1.2 * 10.0 + 1e-9 and R.min() >= 1.0,
      f"R in [{R.min():.2f}, {R.max():.2f}]")

# The top level is no longer read: a large top-level factor must not
# widen the draw beyond the [position] default.
toml_top = mktoml(source={"position": "relative"},
                  position={ "r-min": 1.0, "phi-min": 0, "phi-max": 360 },
                  **{"r-relativemax": 5.0})
R = source_radii(toml_top, 10.0)
check("top-level r-relativemax is ignored",
      R.max() <= 1.2 * 10.0 + 1e-9, f"max R {R.max():.2f}")

# The critical position system honours the same [position] factor,
# relative to the critical radius.
sis = cs.SIS()
sis.setEinsteinR(10.0)
toml = mktoml(source={"position": "critical"}, position=dict(pos))
R = source_radii(toml, None, lens=sis)
check("critical positioning: R <= r-relativemax * critical radius",
      R.max() <= 1.2 * 10.0 + 1e-9 and R.min() >= 1.0,
      f"R in [{R.min():.2f}, {R.max():.2f}]")

# --------------------------------------------- end-to-end dataset --
from CosmoSim.dataset import datasetgen
df = datasetgen("../../Datasets/cluster.toml", verbose=0)
comps = [str(row["cluster"]).count(";") + 1 for _, row in df.iterrows()]
ok = len(df) == 10 and all(c == 4 for c in comps)
check("datasetgen on the demonstration cluster.toml",
      ok, f"{len(df)} rows, components {sorted(set(comps))}")

print("\n" + ("ALL CHECKS PASSED" if not fails
      else f"{len(fails)} CHECK(S) FAILED: " + ", ".join(fails)))
sys.exit(1 if fails else 0)
