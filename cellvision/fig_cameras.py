"""Paper 2, Fig. 1: what each camera sees, with every monitored group's mask projected
from the cell model (geometry.group_mask) drawn over one normal reference render.

    python -m cellvision.fig_cameras out/cellvision/car
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42})   # TrueType, not Type 3 (IEEE PDF checks)
import matplotlib.pyplot as plt                       # noqa: E402
import numpy as np                                    # noqa: E402
from PIL import Image                                 # noqa: E402

from .geometry import cameras, group_mask, load_scene  # noqa: E402
from .measure import PAIRS                             # noqa: E402

NAME = {"feeder": "hinge feeder", "reject_rack": "reject rack", "body": "car body"}
COLOR = {"feeder": "#e8a33d", "reject_rack": "#2f6db5", "body": "#c0392b"}
TITLE = {"overview": "overview camera", "feeder": "feeder close up camera", "pillar": "pillar camera"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("frames", type=Path)
    ap.add_argument("--scene", type=Path, default=Path("out/cellvision/scene_car.json"))
    args = ap.parse_args()
    scene = load_scene(args.scene)
    cams = cameras(scene)
    jobs = [json.loads(ln) for ln in (args.frames / "labels.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    order = ["overview", "feeder", "pillar"]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 1.95))
    for ax, cam in zip(axes, order):
        ref = next(j for j in jobs if j["camera"] == cam and j["split"] == "ref" and j["kind"] == "normal")
        ax.imshow(Image.open(args.frames / f"{ref['id']}.png").convert("RGB"))
        for g, pair in PAIRS.items():
            if cam not in pair:
                continue
            m = group_mask(scene, g, cams[cam]).astype(float)
            ax.contour(m, levels=[0.5], colors=[COLOR[g]], linewidths=1.1)
            ys, xs = np.nonzero(m)
            if len(xs):
                h, w = m.shape
                # above the mask when there is room, else just inside the top edge of the frame
                y = ys.min() - 12 if ys.min() > 40 else ys.min() + 40
                x = min(max(xs.mean(), 70), w - 70)
                ax.text(x, y, NAME[g], color=COLOR[g], fontsize=6, ha="center", va="bottom",
                        bbox=dict(facecolor="white", alpha=0.75, lw=0, pad=1))
        ax.set_title(TITLE[cam], fontsize=7, pad=2)
        ax.axis("off")
    fig.tight_layout(w_pad=0.4)
    for ext in ("pdf", "png"):
        fig.savefig(args.frames / f"fig_cameras.{ext}", dpi=220)
    print("wrote fig_cameras to", args.frames)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
