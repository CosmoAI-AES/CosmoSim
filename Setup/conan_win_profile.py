#!/usr/bin/env python3
"""Patch the skbuild-conan conan profile for the wheel builds.

CosmoSim's C++ only uses ``cv::imread`` (OpenCV imgcodecs, i.e. PNG/JPEG), so
OpenCV's video I/O and GUI backends are dead weight.  OpenCV's conan recipe
defaults ``with_ffmpeg=True``, which compiles ffmpeg + libaom-av1 from source
on MSVC -- the slow, intermittently failing step behind the historically
"erratic" Windows wheel builds.  It also defaults ``with_wayland=True``, which
drags in the wayland/xkbcommon/xorg tree (built with meson) on Linux --
meson requires python 3.10+ while the manylinux container only provides
python 3.9, so those builds fail outright.  Disabling both options removes
those whole subtrees; ``cv::imread`` keeps working via the default
``with_png``/``with_jpeg`` backends.

skbuild-conan (v1.5.0) exposes no way to pass conan *options* through
``setup()`` (only requirements/settings), so we inject an ``[options]`` section
into the profile it uses.  skbuild-conan resolves the wheel build with the
``skbuild_conan_py`` profile and, if that profile already exists, reuses it
verbatim -- so the options we append here apply to the real dependency
resolution.  This script is invoked from the ``[tool.cibuildwheel.windows]``
and ``[tool.cibuildwheel.linux]`` ``before-all`` in ``pyproject.toml`` after
``conan profile detect``.

Using ``conan profile path`` (rather than a hard-coded ``~/.conan2`` path) keeps
this correct even if ``CONAN_HOME`` is overridden on the runner.
"""

import subprocess
import sys

PROFILE = "skbuild_conan_py"

# The load-bearing options: drop the ffmpeg/libaom-av1 source build and the
# wayland/xkbcommon (meson-built) tree.  cv::imread only needs the default
# with_png/with_jpeg backends.
OPTIONS = [
    "opencv/*:with_ffmpeg=False",
    "opencv/*:with_wayland=False",
]


def main() -> int:
    path = subprocess.run(
        ["conan", "profile", "path", PROFILE],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()

    block = "\n[options]\n" + "\n".join(OPTIONS) + "\n"
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(block)

    print(f"Patched conan profile '{PROFILE}' at {path} with:{block}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
