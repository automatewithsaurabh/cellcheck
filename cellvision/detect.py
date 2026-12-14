"""Has a monitored part moved? Detection with a false-alarm rate fixed in advance.

For one encoder and one camera:

  score(frame, region) = max over the region's cells of
                         min over reference frames of (1 - cos) at the same cell

The reference bank is the `ref` split's normal frames. The alarm threshold for
a region is set on the `cal` split's normal frames by split-conformal
calibration: with n calibration scores, the ceil((n+1)(1-alpha))-th smallest is
the threshold, which bounds the false-alarm rate on a new normal frame by
alpha (frames exchangeable with the calibration set). The `test` split then
reports the measured false-alarm rate, detection rate per deviation magnitude,
AUROC, and the minimum detectable displacement (MDD): the smallest magnitude
from which every larger one is detected at least 90 % of the time.

Regions: each monitored group's projected mask (from the cell model, dilated by
one cell) and `all` (the whole frame - foreign objects, missing parts).

    python -m cellvision.detect out/cellvision/car --enc pixel dinov2_s --alpha 0.05
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from .geometry import cameras, group_mask, load_scene

ROOT = Path(__file__).resolve().parents[1]
VIEWS = {"overview": ["feeder", "reject_rack", "body"], "feeder": ["feeder", "reject_rack"], "pillar": ["body"]}


def load(frames: Path, enc: str, cam: str):
    """(ids, features). Large encoders are a float16 .npy read memory-mapped; their
    rows are already L2-normalised, and distance_maps converts one chunk at a time."""
    npy = frames / f"feat_{enc}_{cam}.npy"
    if npy.exists():
        ids = json.loads((frames / f"feat_{enc}_{cam}.ids.json").read_text(encoding="utf-8"))
        return ids, np.load(npy, mmap_mode="r")
    z = np.load(frames / f"feat_{enc}_{cam}.npz")
    return list(z["ids"]), z["feat"]          # float16, normalised at extraction; converted per chunk


def has_features(frames: Path, enc: str, cam: str) -> bool:
    return (frames / f"feat_{enc}_{cam}.npz").exists() or (frames / f"feat_{enc}_{cam}.ids.json").exists()


def cell_mask(pix_mask: np.ndarray, grid: tuple[int, int], frac: float = 0.25) -> np.ndarray:
    gh, gw = grid
    h, w = pix_mask.shape
    m = pix_mask[: h - h % gh, : w - w % gw].reshape(gh, h // gh, gw, w // gw).mean(axis=(1, 3)) > frac
    pad = np.pad(m, 1)
    return np.max([pad[1 + di: 1 + di + gh, 1 + dj: 1 + dj + gw] for di in (-1, 0, 1) for dj in (-1, 0, 1)], axis=0)


def distance_maps(feat: np.ndarray, ref: np.ndarray, chunk: int = 8) -> np.ndarray:
    """[N, h, w]: per cell, 1 - max cosine to any reference frame at that cell."""
    out = []
    for i in range(0, len(feat), chunk):
        sims = np.einsum("nhwc,mhwc->nmhw", np.asarray(feat[i:i + chunk], np.float32), ref, optimize=True)
        out.append(1 - sims.max(1))
    return np.concatenate(out)


def conformal_threshold(cal: np.ndarray, alpha: float) -> float:
    n = len(cal)
    k = math.ceil((n + 1) * (1 - alpha))
    return float(np.sort(cal)[k - 1]) if k <= n else float("inf")


def auroc(neg: np.ndarray, pos: np.ndarray) -> float:
    if not len(neg) or not len(pos):
        return float("nan")
    allv = np.concatenate([neg, pos])
    ranks = allv.argsort().argsort() + 1
    return float((ranks[len(neg):].sum() - len(pos) * (len(pos) + 1) / 2) / (len(neg) * len(pos)))


def evaluate(frames: Path, scene_path: Path, enc: str, cam: str, alpha: float, taus: dict | None = None) -> dict:
    """`taus`, if given, are thresholds per region set on another domain's calibration frames."""
    jobs = {j["id"]: j for j in (json.loads(ln) for ln in (frames / "labels.jsonl").read_text(encoding="utf-8").splitlines()
                                 if ln.strip())}
    ids, feat = load(frames, enc, cam)
    js = [jobs[i] for i in ids]
    grid = feat.shape[1:3]
    ref_idx = [k for k, j in enumerate(js) if j["kind"] == "normal" and j["split"] == "ref"]
    dmap = distance_maps(feat, np.asarray(feat[ref_idx], np.float32))
    scene = load_scene(scene_path)
    cam_model = cameras(scene)[cam]
    regions = {g: cell_mask(group_mask(scene, g, cam_model), grid) for g in VIEWS[cam]}
    regions["all"] = np.ones(grid, bool)

    res: dict = {"encoder": enc, "camera": cam, "alpha": alpha, "grid": list(grid), "regions": {}}
    for reg, m in regions.items():
        score = np.where(m[None], dmap, -np.inf).max(axis=(1, 2))
        cal = score[[k for k, j in enumerate(js) if j["kind"] == "normal" and j["split"] == "cal"]]
        tau = taus[reg] if taus else conformal_threshold(cal, alpha)
        tneg = score[[k for k, j in enumerate(js) if j["kind"] == "normal" and j["split"] == "test"]]
        r = {"tau": tau, "far": float((tneg > tau).mean()), "n_cal": len(cal), "n_test_normal": len(tneg),
             "cells": int(m.sum()), "by_mag": {}, "by_kind": {}}
        if reg != "all":
            groups = defaultdict(list)
            for k, j in enumerate(js):
                d = j["deviation"]
                if j["split"] == "test" and j["kind"] == "shift" and d.get("group") == reg:
                    groups[("shift", d["mag_mm"])].append(score[k])
                if j["split"] == "test" and j["kind"] == "yaw" and d.get("group") == reg:
                    groups[("yaw", d["mag_deg"])].append(score[k])
            for (kind, mag), s in sorted(groups.items()):
                s = np.array(s)
                r["by_mag"][f"{kind}:{mag:g}"] = {"tpr": float((s > tau).mean()), "n": len(s), "auroc": auroc(tneg, s)}
            mags = sorted(m_ for (k_, m_) in groups if k_ == "shift")
            mdd = None
            for i, mg in enumerate(mags):
                if all(r["by_mag"][f"shift:{x:g}"]["tpr"] >= 0.9 for x in mags[i:]):
                    mdd = mg
                    break
            r["mdd_mm"] = mdd
        else:
            for kind in ("missing", "foreign"):
                s = np.array([score[k] for k, j in enumerate(js) if j["split"] == "test" and j["kind"] == kind])
                if len(s):
                    r["by_kind"][kind] = {"tpr": float((s > tau).mean()), "n": len(s), "auroc": auroc(tneg, s)}
        res["regions"][reg] = r
    return res


def render_md(results: list[dict]) -> str:
    out = ["# Detection: does the station still match the cell model?", "",
           "Split-conformal threshold per region on 100 normal calibration frames; false-alarm rate (FAR) and "
           "detection rate (TPR) on held-out test frames. MDD = minimum detectable displacement (smallest magnitude "
           "from which every larger one is detected in >= 90 % of test frames).", ""]
    for r in results:
        out += [f"## {r['encoder']} · camera `{r['camera']}` · alpha {r['alpha']} · grid {r['grid'][1]}x{r['grid'][0]}", ""]
        mags = sorted({k for reg in r["regions"].values() for k in reg["by_mag"]},
                      key=lambda s: (s.split(":")[0], float(s.split(":")[1])))
        out += ["| region | FAR | MDD (mm) | " + " | ".join(mags) + " |", "|---" * (3 + len(mags)) + "|"]
        for reg, v in r["regions"].items():
            if reg == "all":
                continue
            cells = [f"{v['by_mag'][m]['tpr']:.2f}" if m in v["by_mag"] else "" for m in mags]
            out.append(f"| {reg} | {v['far']:.2f} | {v.get('mdd_mm')} | " + " | ".join(cells) + " |")
        a = r["regions"]["all"]
        kinds = ", ".join(f"{k} TPR {v['tpr']:.2f} (AUROC {v['auroc']:.2f})" for k, v in a["by_kind"].items())
        out += ["", f"Whole frame: FAR {a['far']:.2f}; {kinds or 'no missing/foreign frames'}", ""]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("frames", type=Path)
    ap.add_argument("--scene", type=Path, default=ROOT / "out" / "cellvision" / "scene_car.json")
    ap.add_argument("--enc", nargs="+", default=["pixel", "dinov2_s"])
    ap.add_argument("--cams", nargs="+", default=list(VIEWS))
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--taus-from", type=Path, help="another domain's detect.json: use its thresholds (calibration "
                    "across domains) and write detect_cross.json")
    args = ap.parse_args()
    other = {}
    if args.taus_from:
        other = {(r["encoder"], r["camera"]): {g: v["tau"] for g, v in r["regions"].items()}
                 for r in json.loads(args.taus_from.read_text(encoding="utf-8"))}
    results = []
    for enc in args.enc:
        for cam in args.cams:
            if has_features(args.frames, enc, cam) and (not other or (enc, cam) in other):
                results.append(evaluate(args.frames, args.scene, enc, cam, args.alpha, other.get((enc, cam))))
    name = "detect_cross" if other else "detect"
    (args.frames / f"{name}.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    md = render_md(results)
    (args.frames / f"{name}.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
