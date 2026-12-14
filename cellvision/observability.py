"""Paper 2, deterministic evidence: what the cameras can resolve, from geometry alone.

For a monitored group seen by a camera pair, stack the two image Jacobians at the
group's frame (pixels per millimetre of 3D translation, geometry.Camera.jacobian).
Its singular values are the image motion, in pixels, that a 1 mm move produces
along the best and worst observed directions, and the right singular vectors are
those directions. No image, encoder or calibration data is involved, so this
predicts before any measurement which axes a group can be certified on.

The prediction is then set beside the measured interval half-widths
(measure_direct.json): a direction the pair barely sees should be the one whose
conformal half-width is widest.

    python -m cellvision.observability out/cellvision/car     # -> observability.{json,md}
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .geometry import cameras, load_scene
from .measure import PAIRS

AXES = "xyz"


def analyse(scene_path: Path) -> dict:
    scene = load_scene(scene_path)
    cams = cameras(scene)
    out = {}
    for group, pair in PAIRS.items():
        p = np.asarray(scene["groups"][group]["frame_xyz"], float)
        per_cam = {c: cams[c].jacobian(p) / 1000.0 for c in pair}            # px per mm, 2 x 3
        J = np.vstack([per_cam[c] for c in pair])                              # 4 x 3
        _, s, vt = np.linalg.svd(J)
        # px per mm along each world axis, per camera and for the pair
        axis_px = {c: np.linalg.norm(per_cam[c], axis=0).round(3).tolist() for c in pair}
        # error amplification per axis: sqrt(diag((J^T J)^-1)) in mm per px of image noise
        amp = np.sqrt(np.diag(np.linalg.inv(J.T @ J))).round(3).tolist()
        weakest = vt[-1]
        out[group] = {"cameras": pair, "tolerance_mm": scene["groups"][group]["tolerance_mm"],
                      "singular_px_per_mm": s.round(3).tolist(), "condition": float(round(s[0] / s[-1], 2)),
                      "axis_px_per_mm": axis_px, "mm_per_px": dict(zip(AXES, amp)),
                      "weakest_direction": weakest.round(3).tolist(),
                      "weakest_axis": AXES[int(np.argmax(np.abs(weakest)))]}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("frames", type=Path)
    ap.add_argument("--scene", type=Path, default=Path("out/cellvision/scene_car.json"))
    args = ap.parse_args()
    res = analyse(args.scene)
    meas = args.frames / "measure_direct.json"
    m = json.loads(meas.read_text(encoding="utf-8"))["groups"] if meas.exists() else {}
    md = ["# Observability of each monitored group from its camera pair (geometry only)", "",
          "| group | cameras | px per mm, best / worst direction | condition | weakest axis | "
          "mm per px of image error (x, y, z) | measured mean half width (x, y, z), mm |", "|---|---|---|---|---|---|---|"]
    for g, r in res.items():
        hw = m.get(g, {}).get("halfwidth_mean_mm")
        r["measured_halfwidth_mm"] = hw
        if hw:
            r["widest_measured_axis"] = AXES[int(np.argmax(hw))]
        md.append(f"| {g} | {' + '.join(r['cameras'])} | {r['singular_px_per_mm'][0]:.2f} / {r['singular_px_per_mm'][-1]:.2f} | "
                  f"{r['condition']:.1f} | {r['weakest_axis']} | {', '.join(f'{v:.2f}' for v in r['mm_per_px'].values())} | "
                  f"{', '.join(f'{v:.2f}' for v in hw) if hw else '-'} |")
    (args.frames / "observability.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (args.frames / "observability.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
