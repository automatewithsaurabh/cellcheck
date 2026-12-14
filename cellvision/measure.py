"""How far has a monitored part moved, in millimetres, with a stated error bound?

Per camera, the part's 2D image shift d is estimated by Lucas-Kanade on the
part's own pixels (its projected mask from the cell model): find d, gain a and
bias b minimising

    sum over x in mask  ( I(x + d) - (a * R(x) + b) )^2

where R is the mean of the reference frames. The gain and bias absorb the
light level; the mask keeps the static background out. The same estimator runs
on a frozen encoder's feature map instead of pixels (`--source`), to compare
what each representation can *measure*, not just detect.

Across cameras, the part's 3D translation t solves  min sum_c |J_c t - d_c|^2,
with J_c the image Jacobian at the part's frame (geometry.Camera.jacobian):
two views make all three axes observable.

Error bound: split-conformal on the `cal` split's known displacements. The
nonconformity is the per-axis absolute error; its ceil((n+1)(1-alpha))-th
smallest value q_k gives the interval t_k +- q_k, which covers the true value
with probability >= 1-alpha on exchangeable frames. The `test` split reports
the coverage actually achieved, overall and by magnitude.

    python -m cellvision.measure out/cellvision/car --alpha 0.1
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

from .geometry import cameras, group_mask, load_scene

ROOT = Path(__file__).resolve().parents[1]
FEAT_PCA = 32      # feature maps are projected to this many principal components (fit on the camera's
                   # reference frames only) before 2D LK: with all 384 channels one run took hours (PAPERS.md, 2026-11-06)
PAIRS = {"feeder": ["overview", "feeder"], "reject_rack": ["overview", "feeder"], "body": ["overview", "pillar"]}


def _gray(path: Path) -> np.ndarray:
    g = np.asarray(Image.open(path).convert("L"), dtype=np.float32) / 255.0
    k = np.array([1, 4, 6, 4, 1], np.float32) / 16                       # light smoothing, sigma ~1
    p = np.pad(g, 2)                                                      # separable, zero-padded ('same')
    g = sum(k[i] * p[2:-2, i:i + g.shape[1]] for i in range(5))
    p = np.pad(g, ((2, 2), (0, 0)))
    return sum(k[i] * p[i:i + g.shape[0], :] for i in range(5))


def _bilinear(img: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    x = np.clip(x, 0, w - 1.001)
    y = np.clip(y, 0, h - 1.001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    if img.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    return ((1 - fx) * (1 - fy) * img[y0, x0] + fx * (1 - fy) * img[y0, x0 + 1] +
            (1 - fx) * fy * img[y0 + 1, x0] + fx * fy * img[y0 + 1, x0 + 1])


def lk_shift(img: np.ndarray, ref: np.ndarray, mask: np.ndarray, iters: int = 30) -> tuple[np.ndarray, float]:
    """Translation (dx, dy) of the masked content of `ref` in `img`, with a gain/bias
    per channel. Returns the shift and the final RMS residual."""
    ys, xs = np.nonzero(mask)
    xs, ys = xs.astype(np.float32), ys.astype(np.float32)
    r = ref[ys.astype(int), xs.astype(int)]
    if r.ndim == 1:
        r = r[:, None]
    d = np.zeros(2, np.float32)
    rms = float("nan")
    for _ in range(iters):
        s = _bilinear(img, xs + d[0], ys + d[1])
        gx = (_bilinear(img, xs + d[0] + 0.5, ys + d[1]) - _bilinear(img, xs + d[0] - 0.5, ys + d[1]))
        gy = (_bilinear(img, xs + d[0], ys + d[1] + 0.5) - _bilinear(img, xs + d[0], ys + d[1] - 0.5))
        if s.ndim == 1:
            s, gx, gy = s[:, None], gx[:, None], gy[:, None]
        c = s.shape[1]
        # unknowns: dx, dy, then gain and bias per channel
        n = len(xs)
        A = np.zeros((n * c, 2 + 2 * c), np.float32)
        A[:, 0], A[:, 1] = gx.T.ravel(), gy.T.ravel()
        for k in range(c):
            A[k * n:(k + 1) * n, 2 + 2 * k] = -r[:, k]
            A[k * n:(k + 1) * n, 3 + 2 * k] = -1.0
        b = -s.T.ravel()
        sol, *_ = np.linalg.lstsq(A, b, rcond=None)
        # the linear solve gives the update for d and the current photometric fit
        step = sol[:2]
        d += step
        res = s - (sol[2::2][None, :] * r + sol[3::2][None, :])
        rms = float(np.sqrt((res ** 2).mean()))
        if np.abs(step).max() < 1e-3:
            break
    return d, rms


def _down(img: np.ndarray, f: int) -> np.ndarray:
    h, w = img.shape[0] // f, img.shape[1] // f
    return img[: h * f, : w * f].reshape(h, f, w, f).mean(axis=(1, 3))


def direct_3d(views: list[tuple], iters: int = 30, levels: tuple[int, ...] = (4, 2, 1)) -> tuple[np.ndarray, list[float]]:
    """Model-guided direct alignment across cameras. Each view is
    (img, ref_img, xs, ys, J, _) with J [n, 2, 3] the per-pixel image Jacobian
    (px per metre) of the cell-model surface point seen at that pixel. Solves one
    3D translation t (metres) plus a gain and bias per view, minimising
    sum_views sum_x ( I(x + J(x) t) - (a R(x) + b) )^2,
    coarse to fine (block-averaged by 4, 2, 1) so a move of tens of pixels is
    still inside the basin the Gauss-Newton steps converge from."""
    t = np.zeros(3)
    rms: list[float] = []
    for f in levels:
        lv = []
        for img, ref, xs, ys, J, _ in views:
            if f == 1:
                lv.append((img, xs, ys, J, ref[ys.astype(int), xs.astype(int)]))
                continue
            step = max(1, f * f // 2)                      # fewer points at coarse levels
            cx, cy = (xs[::step] + 0.5) / f - 0.5, (ys[::step] + 0.5) / f - 0.5
            rd = _down(ref, f)
            lv.append((_down(img, f), cx, cy, J[::step] / f, _bilinear(rd, cx, cy)))
        t, rms = _solve_direct(lv, t, iters)
    return t, rms


def _solve_direct(views: list[tuple], t: np.ndarray, iters: int) -> tuple[np.ndarray, list[float]]:
    rms: list[float] = []
    for _ in range(iters):
        rows, rhs = [], []
        nv = len(views)
        rms = []
        for v, (img, xs, ys, J, r) in enumerate(views):
            d = J @ t                                                   # [n, 2] pixel shift per point
            sx, sy = xs + d[:, 0], ys + d[:, 1]
            s = _bilinear(img, sx, sy)
            gx = _bilinear(img, sx + 0.5, sy) - _bilinear(img, sx - 0.5, sy)
            gy = _bilinear(img, sx, sy + 0.5) - _bilinear(img, sx, sy - 0.5)
            g3 = gx[:, None] * J[:, 0, :] + gy[:, None] * J[:, 1, :]       # d I / d t  [n, 3]
            A = np.zeros((len(xs), 3 + 2 * nv))
            A[:, :3] = g3
            A[:, 3 + 2 * v] = -r
            A[:, 4 + 2 * v] = -1.0
            rows.append(A)
            rhs.append(-s)
        A, b = np.vstack(rows), np.concatenate(rhs)
        sol, *_ = np.linalg.lstsq(A, b, rcond=None)
        t = t + sol[:3]
        ss, n = 0.0, 0
        for v, (img, xs, ys, J, r) in enumerate(views):
            d = J @ t
            res = _bilinear(img, xs + d[:, 0], ys + d[:, 1]) - (sol[3 + 2 * v] * r + sol[4 + 2 * v])
            rms.append(float(np.sqrt((res ** 2).mean())))
            ss, n = ss + float((res ** 2).sum()), n + len(res)
        if np.abs(sol[:3]).max() < 1e-7:
            break
    # Gauss-Newton covariance of t: sigma^2 (A^T A)^-1, translation block. Its shape -
    # which directions the views constrain and which they barely see - is what the
    # normalized conformal score uses; its absolute level (smoothed, correlated
    # pixels) is calibrated away by the conformal quantile.
    sigma2 = ss / max(1, n - A.shape[1])
    cov = sigma2 * np.linalg.pinv(A.T @ A)[:3, :3]
    _solve_direct.last_cov = cov
    return t, rms


def estimate_direct(frames: Path, scene_path: Path) -> list[dict]:
    """Every (group, deviation) seen by both cameras of the group's pair, solved
    jointly by `direct_3d` on pixels."""
    from .geometry import surface_points

    jobs = [json.loads(ln) for ln in (frames / "labels.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    scene = load_scene(scene_path)
    cams = cameras(scene)
    out = []
    for group, pair in PAIRS.items():
        setup = {}
        for cam in pair:
            cj = [j for j in jobs if j["camera"] == cam and (frames / f"{j['id']}.png").exists()]
            ref_ids = [j["id"] for j in cj if j["kind"] == "normal" and j["split"] == "ref"]
            if not ref_ids:
                break
            mask = group_mask(scene, group, cams[cam])
            pts = surface_points(scene, group, cams[cam], mask)
            ok = np.isfinite(pts).all(1)
            ys, xs = np.nonzero(mask)
            xs, ys, pts = xs[ok].astype(np.float64), ys[ok].astype(np.float64), pts[ok]
            J = cams[cam].jacobians(pts)                                  # [n, 2, 3]
            ref = np.mean([_gray(frames / f"{i}.png") for i in ref_ids], axis=0)
            r = ref[ys.astype(int), xs.astype(int)]
            seen: dict[str, int] = defaultdict(int)
            keyed = {}
            for j in cj:
                if j["split"] == "ref" or j["kind"] not in ("normal", "shift"):
                    continue
                if j["kind"] == "shift" and j["deviation"].get("group") != group:
                    continue
                if j["kind"] == "shift":
                    key = ("shift", j["split"], tuple(map(float, j["deviation"]["t_mm"])), j["deviation"].get("repeat", 0))
                else:
                    key = ("normal", j["split"], seen[j["split"]])
                    seen[j["split"]] += 1
                keyed[key] = j
            setup[cam] = (xs, ys, J, ref, keyed)
        if len(setup) < 2:
            continue
        a, b = pair
        for key in sorted(set(setup[a][4]) & set(setup[b][4]), key=str):
            views = []
            for cam in pair:
                xs, ys, J, ref, keyed = setup[cam]
                views.append((_gray(frames / f"{keyed[key]['id']}.png"), ref, xs, ys, J, None))
            t, rms = direct_3d(views)
            cov = _solve_direct.last_cov * 1e6                                  # m^2 -> mm^2
            t_true = list(key[2]) if key[0] == "shift" else [0.0, 0.0, 0.0]
            out.append({"group": group, "split": key[1], "kind": key[0], "t_true_mm": t_true,
                        "t_hat_mm": [float(v * 1000) for v in t], "rms": rms, "cov_mm2": cov.round(6).tolist(),
                        "ids": [setup[c][4][key]["id"] for c in pair]})
    return out


def estimate(frames: Path, scene_path: Path, source: str = "pixel") -> list[dict]:
    jobs = [json.loads(ln) for ln in (frames / "labels.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    scene = load_scene(scene_path)
    cams = cameras(scene)
    out = []
    feats = {}
    for group, views in PAIRS.items():
        per_cam: dict[str, dict[str, tuple]] = {}
        for cam in views:
            cj = [j for j in jobs if j["camera"] == cam and (frames / f"{j['id']}.png").exists()]
            ref_ids = [j["id"] for j in cj if j["kind"] == "normal" and j["split"] == "ref"]
            if not ref_ids:
                continue
            if source == "pixel":
                load = lambda i: _gray(frames / f"{i}.png")                       # noqa: E731
                mask = group_mask(scene, group, cams[cam])
                scale = 1.0
            else:
                if (source, cam) not in feats:
                    z = np.load(frames / f"feat_{source}_{cam}.npz")
                    # kept float16 and cast one frame at a time: a float32 copy of two cameras is ~4 GB
                    feats[(source, cam)] = (dict(zip(z["ids"], range(len(z["ids"])))), z["feat"])
                idx, F = feats[(source, cam)]
                if (source, cam, "pca") not in feats:
                    X = np.concatenate([F[idx[i]].astype(np.float32).reshape(-1, F.shape[-1]) for i in ref_ids])
                    mu = X.mean(0)
                    _, _, vt = np.linalg.svd(X - mu, full_matrices=False)
                    feats[(source, cam, "pca")] = (mu, vt[:FEAT_PCA].T.copy())
                mu, W = feats[(source, cam, "pca")]
                load = lambda i: (F[idx[i]].astype(np.float32) - mu) @ W          # noqa: E731
                gh, gw = F.shape[1:3]
                pm = group_mask(scene, group, cams[cam])
                h, w = pm.shape
                mask = pm[: h - h % gh, : w - w % gw].reshape(gh, h // gh, gw, w // gw).mean(axis=(1, 3)) > 0.5
                scale = cams[cam].w / gw
            ref = np.mean([load(i) for i in ref_ids], axis=0)
            seen: dict[str, int] = defaultdict(int)
            for j in cj:
                if j["split"] == "ref" or j["kind"] not in ("normal", "shift"):
                    continue
                if j["kind"] == "shift" and j["deviation"].get("group") != group:
                    continue
                d, rms = lk_shift(load(j["id"]), ref, mask)
                if j["kind"] == "shift":
                    t = list(map(float, j["deviation"]["t_mm"]))
                    key = ("shift", j["split"], tuple(t), j["deviation"].get("repeat", 0))
                else:
                    t = [0.0, 0.0, 0.0]
                    key = ("normal", j["split"], seen[j["split"]])
                    seen[j["split"]] += 1
                per_cam.setdefault(cam, {})[key] = (d * scale, rms, t, j["id"])
        # pair the cameras: shifts by (split, t); normal frames by order within the split
        if len(per_cam) < 2:
            continue
        a, b = views
        for key in sorted(set(per_cam[a]) & set(per_cam[b]), key=str):
            (da, ra, t, ia), (db, rb, _, ib) = per_cam[a][key], per_cam[b][key]
            pivot = scene["groups"][group]["frame_xyz"]
            J = np.vstack([cams[a].jacobian(pivot), cams[b].jacobian(pivot)])          # px per metre
            that, *_ = np.linalg.lstsq(J, np.concatenate([da, db]), rcond=None)
            out.append({"group": group, "split": key[1], "kind": key[0],
                        "t_true_mm": list(map(float, t)), "t_hat_mm": [float(v * 1000) for v in that],
                        "d_px": {a: da.tolist(), b: db.tolist()}, "rms": {a: ra, b: rb}, "ids": [ia, ib]})
    return out


BIN_EDGES_MM = [1.5]          # bins on the *estimated* move |t_hat|_inf: "near zero" and "moved"


def _bin(t_hat: np.ndarray) -> int:
    return int(np.searchsorted(BIN_EDGES_MM, np.abs(t_hat).max()))


def _scale(gres: dict, cov) -> np.ndarray:
    """Per-axis scale of one estimate: its own Gauss-Newton standard deviations when
    the group is calibrated that way (normalized conformal), else the group's sigma."""
    if gres.get("normalized") and cov is not None:
        return np.sqrt(np.maximum(np.diag(np.asarray(cov, float)), 1e-8))
    return np.asarray(gres["sigma_mm"], float)


def halfwidth(gres: dict, t_hat, cov=None) -> list[float]:
    """Per-axis half-width of the joint interval for one estimate (mm)."""
    q = gres["q_bin"][_bin(np.asarray(t_hat))]
    return (q * _scale(gres, cov)).tolist()


def conformal(rows: list[dict], alpha: float) -> dict:
    """Joint (all three axes at once) split-conformal intervals.

    Score: s = max_k |t_hat_k - t_k| / sigma_k, so one number bounds every axis and
    SHODH's all-axes decision inherits the 1 - alpha guarantee. sigma_k (per-axis
    scale) comes from one half of the `cal` rows, the quantile from the other half,
    so the quantile is computed on scores the scale never saw.

    Mondrian bins on the estimated move (BIN_EDGES_MM): errors grow with the size
    of the move, and a deployment sees mostly unmoved frames while this test split
    is mostly moved ones. Conditioning on an observable bin keeps coverage per bin
    whatever the mix."""
    res: dict = {"alpha": alpha, "bin_edges_mm": BIN_EDGES_MM, "groups": {}}
    for group in sorted({r["group"] for r in rows}):
        cal = [r for r in rows if r["group"] == group and r["split"] == "cal"]
        test = [r for r in rows if r["group"] == group and r["split"] == "test"]
        if len(cal) < 20 or not test:
            continue
        ch = np.array([r["t_hat_mm"] for r in cal])
        ct = np.array([r["t_true_mm"] for r in cal])
        normalized = all("cov_mm2" in r for r in cal + test)
        if normalized:
            # per-estimate scale from its own covariance: every cal row can go to the quantile
            sel = np.ones(len(cal), bool)
            gres = {"normalized": True, "sigma_mm": [1.0, 1.0, 1.0]}
            scales = np.array([_scale(gres, r["cov_mm2"]) for r in cal])
        else:
            half_a = np.arange(len(cal)) % 2 == 0
            sel = ~half_a
            gres = {"normalized": False, "sigma_mm": np.maximum(np.abs(ch - ct)[half_a].mean(0), 0.05).round(4).tolist()}
            scales = np.tile(gres["sigma_mm"], (len(cal), 1))
        s_b = (np.abs(ch - ct)[sel] / scales[sel]).max(1)
        bins_b = np.array([_bin(t) for t in ch[sel]])
        q_bin = []
        for b in range(len(BIN_EDGES_MM) + 1):
            sb = np.sort(s_b[bins_b == b]) if (bins_b == b).sum() >= 10 else np.sort(s_b)
            k = math.ceil((len(sb) + 1) * (1 - alpha))
            q_bin.append(float(sb[k - 1]) if k <= len(sb) else float("inf"))
        gres["q_bin"] = q_bin
        th = np.array([r["t_hat_mm"] for r in test])
        tt = np.array([r["t_true_mm"] for r in test])
        hw = np.array([halfwidth(gres, r["t_hat_mm"], r.get("cov_mm2")) for r in test])
        err = np.abs(th - tt)
        cover = (err <= hw).all(1)
        mags = np.abs(tt).max(1)
        by_mag = {f"{m:g}": {"coverage": float(cover[mags.round(3) == m].mean()), "n": int((mags.round(3) == m).sum()),
                             "mae_mm": err[mags.round(3) == m].mean(0).round(3).tolist(),
                             "halfwidth_mm": hw[mags.round(3) == m].mean(0).round(3).tolist()}
                  for m in sorted(set(mags.round(3)))}
        tb = np.array([_bin(t) for t in th])
        by_bin = {str(b): {"coverage": float(cover[tb == b].mean()) if (tb == b).any() else None,
                           "n": int((tb == b).sum())} for b in range(len(BIN_EDGES_MM) + 1)}
        res["groups"][group] = {**gres, "n_cal": len(cal), "n_test": len(test),
                                "coverage": float(cover.mean()), "by_bin": by_bin,
                                "mae_mm": err.mean(0).round(3).tolist(),
                                "halfwidth_mean_mm": hw.mean(0).round(3).tolist(), "by_mag": by_mag}
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("frames", type=Path)
    ap.add_argument("--scene", type=Path, default=ROOT / "out" / "cellvision" / "scene_car.json")
    ap.add_argument("--source", default="pixel", help="direct (model-guided 3D alignment on pixels), pixel (2D LK per view, then triangulate), "
                    "or an encoder name whose features exist")
    ap.add_argument("--alpha", type=float, default=0.1)
    args = ap.parse_args()
    rows = estimate_direct(args.frames, args.scene) if args.source == "direct" else         estimate(args.frames, args.scene, args.source)
    (args.frames / f"measure_{args.source}.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    res = conformal(rows, args.alpha)
    res["source"] = args.source
    (args.frames / f"measure_{args.source}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
