"""The render manifest: what each camera sees in normal operation, and every
ground-truth deviation the detector is scored on.

Splits (fixed here, before any detector runs):
    ref     normal frames the detector keeps as its reference bank
    cal     normal frames that set the alarm threshold (conformal), and deviations
            at known magnitudes that calibrate the displacement interval
    test    held-out normal frames (false-alarm rate) and deviations (detection
            and interval coverage), each with fresh nuisance

Nuisance in normal operation: light level 0.8-1.2x, colour 4,000-6,000 K,
camera vibration 0.02 deg / 0.2 mm (1 sigma), and per-job sampling noise.

    python -m cellvision.plan [--small]       # writes out/cellvision/manifest_car.json
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out" / "cellvision"

# which monitored groups each camera can see well enough to be scored on
VIEWS = {"overview": ["feeder", "reject_rack", "body"], "feeder": ["feeder", "reject_rack"], "pillar": ["body"]}
MAGS_MM = [0.5, 1, 2, 3, 5, 8, 12, 20]
YAWS_DEG = [0.25, 0.5, 1, 2]
N_NORMAL = {"ref": 40, "cal": 100, "test": 100}

# foreign objects: on the feeder table, in the body envelope, on the floor in the arm's path
FOREIGN = {"feeder": [0.50, -0.52, 0.25], "envelope": [0.80, 0.10, 0.62], "floor": [0.30, -0.35, 0.0]}


def nuisance(rng: random.Random, seed: int) -> dict:
    return {"light": round(rng.uniform(0.8, 1.2), 3), "light2": round(rng.uniform(0.9, 1.1), 3),
            "temp_k": round(rng.uniform(4000, 6000)),
            "cam_rot_deg": [round(rng.gauss(0, 0.02), 4) for _ in range(3)],
            "cam_t_mm": [round(rng.gauss(0, 0.2), 3) for _ in range(3)], "seed": seed}


def build(small: bool = False) -> dict:
    rng = random.Random(20261017)
    jobs = []
    seed = 0

    def add(cam, split, kind, deviation=None):
        nonlocal seed
        seed += 1
        jobs.append({"id": f"{cam}_{split}_{kind}_{seed:05d}", "camera": cam, "split": split, "kind": kind,
                     "deviation": deviation or {}, "nuisance": nuisance(rng, seed)})

    mags = [2, 8] if small else MAGS_MM
    for cam, groups in VIEWS.items():
        for split, n in N_NORMAL.items():
            for _ in range(4 if small else n):
                add(cam, split, "normal")
        for split in ("cal", "test"):
            for g in groups:
                for axis in range(3):
                    for sign in (1, -1):
                        for m in mags:
                            t = [0.0, 0.0, 0.0]
                            t[axis] = sign * m
                            add(cam, split, "shift", {"group": g, "t_mm": t, "mag_mm": m, "axis": "xyz"[axis]})
                if g in ("feeder", "reject_rack") and not small:
                    for sign in (1, -1):
                        for y in YAWS_DEG:
                            add(cam, split, "yaw", {"group": g, "yaw_deg": sign * y, "mag_deg": y})
            if small:
                continue
            if "feeder" in groups:
                for h in range(3):
                    add(cam, split, "missing", {"hide": [f"hinges_{h}"]})
            for where, xyz in FOREIGN.items():
                if cam == "pillar" and where != "envelope":
                    continue
                for yaw in (0, 35):
                    add(cam, split, "foreign", {"foreign": {"xyz": xyz, "yaw_deg": yaw}, "where": where})
    return {"jobs": jobs, "mags_mm": mags, "views": VIEWS}


def photoreal() -> dict:
    """The second rendering domain: CC0 scanned materials and a factory HDRI, chosen
    and rotated per frame (blender_render.py --photoreal). Same splits and deviations
    as `build` for the overview and feeder cameras, ids prefixed P_. Used two ways:
    calibrated and tested within the domain, and calibrated on the procedural domain
    but tested here (does the false-alarm bound survive a change of appearance?)."""
    base = build(False)
    rng = random.Random(20261021)
    jobs = []
    for j in base["jobs"]:
        if j["camera"] == "pillar" or j["kind"] == "yaw":
            continue
        nz = dict(j["nuisance"])
        nz["hdri"] = rng.randrange(4)
        nz["hdri_rot_deg"] = round(rng.uniform(0, 360), 1)
        nz["seed"] = nz["seed"] + 50000
        jobs.append({**j, "id": "P_" + j["id"], "domain": "photoreal", "nuisance": nz})
    return {"jobs": jobs, "mags_mm": base["mags_mm"], "views": {k: v for k, v in VIEWS.items() if k != "pillar"}}


def extra_test(repeats: int) -> dict:
    """More test-split shifts with fresh nuisance, so each magnitude has 6 x (1 + repeats)
    test frames per group and camera. Seeds start at 10,000: no overlap with `build`."""
    rng = random.Random(20261018)
    jobs = []
    seed = 10000
    for r in range(repeats):
        for cam, groups in VIEWS.items():
            for g in groups:
                for axis in range(3):
                    for sign in (1, -1):
                        for m in MAGS_MM:
                            seed += 1
                            t = [0.0, 0.0, 0.0]
                            t[axis] = sign * m
                            jobs.append({"id": f"{cam}_test_shift_{seed:05d}", "camera": cam, "split": "test",
                                         "kind": "shift", "deviation": {"group": g, "t_mm": t, "mag_mm": m,
                                                                        "axis": "xyz"[axis], "repeat": r + 1},
                                         "nuisance": nuisance(rng, seed)})
    return {"jobs": jobs, "mags_mm": MAGS_MM, "views": VIEWS}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--small", action="store_true", help="a few jobs per kind, to check the pipeline")
    ap.add_argument("--extra-test", type=int, default=0, metavar="R",
                    help="write manifest_car_test2.json: R more repeats of every test shift")
    ap.add_argument("--photoreal", action="store_true", help="write manifest_car_photo.json (second domain)")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.photoreal:
        m = photoreal()
        path = OUT / "manifest_car_photo.json"
        path.write_text(json.dumps(m, indent=0), encoding="utf-8")
        print(f"wrote {path}: {len(m['jobs'])} jobs")
        return 0
    if args.extra_test:
        m = extra_test(args.extra_test)
        path = OUT / "manifest_car_test2.json"
        path.write_text(json.dumps(m, indent=0), encoding="utf-8")
        print(f"wrote {path}: {len(m['jobs'])} jobs")
        return 0
    m = build(args.small)
    path = OUT / ("manifest_car_small.json" if args.small else "manifest_car.json")
    path.write_text(json.dumps(m, indent=0), encoding="utf-8")
    from collections import Counter
    print(f"wrote {path}: {len(m['jobs'])} jobs", dict(Counter((j['camera'], j['kind']) for j in m["jobs"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
