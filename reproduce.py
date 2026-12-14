"""Regenerate every number and table of the paper (and the three result figures) from the
result files in out/cellvision/, and check them against the committed copies byte for byte.
Needs numpy and matplotlib; no frames, GPU or model weights.

    python reproduce.py
"""
from __future__ import annotations

import filecmp
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHECK = [ROOT / "paper/generated/numbers.tex", ROOT / "paper/generated/tables.tex",
         ROOT / "out/cellvision/car/observability.json"]
FIGS = ["fig_detect", "fig_measure", "fig_bridge"]


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        ref = Path(tmp)
        for f in CHECK + [ROOT / "paper/figs" / f"{g}.png" for g in FIGS]:
            shutil.copy(f, ref / f.name)
        for cmd in (["cellvision.observability", "out/cellvision/car"], ["cellvision.p2_tex"],
                    ["cellvision.plots", "out/cellvision/car"]):
            print("python -m", " ".join(cmd))
            subprocess.run([sys.executable, "-m", *cmd], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        bad = [f.name for f in CHECK if not filecmp.cmp(f, ref / f.name, shallow=False)]
        bad += [f"{g}.png" for g in FIGS
                if not filecmp.cmp(ROOT / "out/cellvision/car" / f"{g}.png", ref / f"{g}.png", shallow=False)]
    if bad:
        print("DIFFERS from the committed copy:", ", ".join(bad))
        return 1
    print("OK: numbers.tex, tables.tex, observability.json and the detection, measurement and decision"
          " figures reproduce exactly")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
