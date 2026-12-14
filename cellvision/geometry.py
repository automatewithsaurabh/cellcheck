"""Camera geometry from the scene file: projection, part masks, and the image
Jacobian that turns a millimetre move of a monitored group into a pixel shift.

The cameras follow Blender's convention (looks down -Z, up from world Z,
horizontal sensor fit, 36 mm sensor), so `project` reproduces what the render
did; `check` compares it with the boxes Blender wrote into labels.jsonl.
Numpy only.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np


class Camera:
    def __init__(self, spec: dict):
        self.loc = np.array(spec["loc"], float)
        f = np.array(spec["look_at"], float) - self.loc
        self.fwd = f / np.linalg.norm(f)
        right = np.cross(self.fwd, [0.0, 0.0, 1.0])
        self.right = right / np.linalg.norm(right)
        self.up = np.cross(self.right, self.fwd)
        self.w, self.h = spec["res"]
        self.fpx = spec["focal_mm"] / 36.0 * self.w

    def project(self, p: np.ndarray) -> np.ndarray:
        """World points [..., 3] -> pixels [..., 2] (x right, y down)."""
        d = np.asarray(p, float) - self.loc
        z = d @ self.fwd
        return np.stack([self.w / 2 + self.fpx * (d @ self.right) / z,
                         self.h / 2 - self.fpx * (d @ self.up) / z], -1)

    def jacobian(self, p: np.ndarray, eps: float = 1e-4) -> np.ndarray:
        """d(pixel)/d(world metre) at p: 2 x 3."""
        p = np.asarray(p, float)
        return np.stack([(self.project(p + e) - self.project(p - e)) / (2 * eps)
                         for e in np.eye(3) * eps], 1)

    def jacobians(self, pts: np.ndarray, eps: float = 1e-4) -> np.ndarray:
        """`jacobian` for many points at once: [n, 3] -> [n, 2, 3]."""
        pts = np.asarray(pts, float)
        return np.stack([(self.project(pts + e) - self.project(pts - e)) / (2 * eps)
                         for e in np.eye(3) * eps], -1)


def load_scene(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cameras(scene: dict) -> dict[str, Camera]:
    return {k: Camera(v) for k, v in scene["cameras"].items()}


def _corners(b) -> np.ndarray:
    x0, y0, z0, x1, y1, z1 = b
    return np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)


def _cross(o, a, b) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _fill_hull(mask: np.ndarray, pts: np.ndarray) -> None:
    """Fill the convex hull of 2D points into a boolean mask (in place)."""
    hull = []
    for p in sorted(map(tuple, pts)):                       # monotone chain
        while len(hull) >= 2 and _cross(hull[-2], hull[-1], p) <= 0:
            hull.pop()
        hull.append(p)
    lower = hull
    hull = []
    for p in sorted(map(tuple, pts), reverse=True):
        while len(hull) >= 2 and _cross(hull[-2], hull[-1], p) <= 0:
            hull.pop()
        hull.append(p)
    poly = np.array(lower[:-1] + hull[:-1])
    h, w = mask.shape
    x0, x1 = int(max(0, np.floor(poly[:, 0].min()))), int(min(w - 1, np.ceil(poly[:, 0].max())))
    y0, y1 = int(max(0, np.floor(poly[:, 1].min()))), int(min(h - 1, np.ceil(poly[:, 1].max())))
    if x1 < x0 or y1 < y0:
        return
    yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    pos = np.ones(xx.shape, bool)
    neg = np.ones(xx.shape, bool)
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        c = (b[0] - a[0]) * (yy - a[1]) - (b[1] - a[1]) * (xx - a[0])
        pos &= c >= 0
        neg &= c <= 0
    mask[y0:y1 + 1, x0:x1 + 1] |= pos | neg


def group_mask(scene: dict, group: str, cam: Camera, dilate_px: int = 0) -> np.ndarray:
    """Pixels covered by a monitored group's boxes (occlusion by other parts ignored)."""
    mask = np.zeros((cam.h, cam.w), bool)
    for part in scene["groups"][group]["parts"]:
        for b in scene["parts"][part]:
            c = _corners(b)
            if np.all((c - cam.loc) @ cam.fwd > 0):
                _fill_hull(mask, cam.project(c))
    if dilate_px:
        from numpy.lib.stride_tricks import sliding_window_view
        k = 2 * dilate_px + 1
        pad = np.pad(mask, dilate_px)
        mask = sliding_window_view(pad, (k, k)).any(axis=(-1, -2))
    return mask


def surface_points(scene: dict, group: str, cam: Camera, mask: np.ndarray) -> np.ndarray:
    """World point seen at every masked pixel: the nearest hit of the pixel's ray
    on the group's boxes (slab test); NaN where the ray misses them.
    Returns [n_masked, 3] in the order of np.nonzero(mask)."""
    ys, xs = np.nonzero(mask)
    dirs = (cam.fwd[None] * cam.fpx + cam.right[None] * (xs[:, None] - cam.w / 2)
            - cam.up[None] * (ys[:, None] - cam.h / 2))
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    best = np.full(len(xs), np.inf)
    inv = 1.0 / np.where(np.abs(dirs) < 1e-12, 1e-12, dirs)
    for part in scene["groups"][group]["parts"]:
        for b in scene["parts"][part]:
            lo, hi = np.array(b[:3]), np.array(b[3:])
            t1, t2 = (lo - cam.loc) * inv, (hi - cam.loc) * inv
            tn, tf = np.minimum(t1, t2).max(1), np.maximum(t1, t2).min(1)
            hit = (tf >= tn) & (tf > 0)
            best = np.where(hit & (tn > 0) & (tn < best), tn, best)
    pts = cam.loc[None] + dirs * best[:, None]
    pts[~np.isfinite(best)] = np.nan
    return pts


def check(scene_path: Path, labels: Path) -> None:
    """Max |projected box - Blender's box| in pixels over the normal frames."""
    scene = load_scene(scene_path)
    cams = cameras(scene)
    worst = 0.0
    for ln in Path(labels).read_text(encoding="utf-8").splitlines():
        j = json.loads(ln)
        if j["kind"] != "normal":
            continue
        cam = cams[j["camera"]]
        for g, box in j["boxes"].items():
            pts = np.concatenate([cam.project(_corners(b)) for p in scene["groups"][g]["parts"]
                                  for b in scene["parts"][p]])
            ours = [max(0, pts[:, 0].min()), max(0, pts[:, 1].min()), min(cam.w, pts[:, 0].max()),
                    min(cam.h, pts[:, 1].max())]
            worst = max(worst, max(abs(a - b) for a, b in zip(ours, box)))
    print(f"projection vs Blender: worst box-edge difference {worst:.1f} px (includes camera vibration)")


if __name__ == "__main__":
    import sys
    check(Path(sys.argv[1]), Path(sys.argv[2]))
