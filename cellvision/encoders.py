"""Frozen encoders -> per-patch features for every rendered (or captured) frame.

Runs in an environment with torch and timm (see requirements.txt):

    python -m cellvision.encoders out/cellvision/car --enc dinov2_s dinov3_s pixel

For each encoder and camera writes <frames>/feat_<encoder>_<camera>.npz:
    ids    the job ids, in order
    feat   float16 [N, h, w, C], L2-normalised per patch

Every encoder sees the frame at the same scale: about one token per 20 source
pixels (672x504 for patch-14 models, 640x480 for patch-16), so differences
between encoders are differences in what they encode, not in resolution.
`pixel` is the no-learning baseline: the raw 20x20 grey patch, brightness-
normalised per image.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

ENCODERS = {
    "dinov2_s": ("vit_small_patch14_dinov2.lvd142m", 14),
    "dinov2_b": ("vit_base_patch14_dinov2.lvd142m", 14),
    "dinov3_s": ("vit_small_patch16_dinov3.lvd1689m", 16),
    "dinov3_b": ("vit_base_patch16_dinov3.lvd1689m", 16),
    "siglip2_b": ("vit_base_patch16_siglip_224.v2_webli", 16),
    "clip_b": ("vit_base_patch16_clip_224.openai", 16),
    "pixel": (None, 20),
}
GRID = (48, 36)            # tokens across, down (patch-14) ; patch-16 models get 40 x 30


def load_jobs(frames: Path) -> list[dict]:
    return [json.loads(ln) for ln in (frames / "labels.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]


def pixel_features(paths: list[Path]) -> np.ndarray:
    out = []
    for p in paths:
        g = np.asarray(Image.open(p).convert("L"), dtype=np.float32)
        g = g / (g.mean() + 1e-6)
        h, w = g.shape[0] // 20, g.shape[1] // 20
        t = g[: h * 20, : w * 20].reshape(h, 20, w, 20).transpose(0, 2, 1, 3).reshape(h, w, 400)
        t = t - t.mean(-1, keepdims=True)
        t /= np.linalg.norm(t, axis=-1, keepdims=True) + 1e-6
        out.append(t.astype(np.float16))
    return np.stack(out)


def vit_features_to_disk(name: str, patch: int, paths: list[Path], out: Path, batch: int = 4) -> tuple:
    """Like `vit_features`, but each batch goes straight into a float16 .npy memmap,
    so RAM stays flat however big the encoder's output is (a base model on one
    camera is ~2 GB; holding it, then concatenating, ran this laptop out of memory)."""
    import timm
    import torch

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = timm.create_model(name, pretrained=True, num_classes=0, dynamic_img_size=True).to(dev).eval()
    if dev == "cuda":
        model = model.half()
    cfg = timm.data.resolve_data_config({}, model=model)
    mean = torch.tensor(cfg["mean"], device=dev).view(1, 3, 1, 1)
    std = torch.tensor(cfg["std"], device=dev).view(1, 3, 1, 1)
    w, h = (GRID[0] * patch, GRID[1] * patch) if patch == 14 else (640, 480)
    npref = getattr(model, "num_prefix_tokens", 1)
    # Plain sequential writes, not a writable memmap: on Windows a memmap's dirty pages
    # count as committed memory until flushed, and a 2 GB one tripped the OS memory guard.
    fh = None
    shape = None
    with torch.no_grad():
        for i in range(0, len(paths), batch):
            ims = [np.asarray(Image.open(p).convert("RGB").resize((w, h), Image.BICUBIC), dtype=np.float32) / 255
                   for p in paths[i:i + batch]]
            x = torch.from_numpy(np.stack(ims)).permute(0, 3, 1, 2).to(dev)
            x = ((x - mean) / std)
            x = x.half() if dev == "cuda" else x
            tok = torch.nn.functional.normalize(model.forward_features(x)[:, npref:, :].float(), dim=-1)
            tok = tok.reshape(len(ims), h // patch, w // patch, -1).cpu().numpy().astype(np.float16)
            if fh is None:
                shape = (len(paths), *tok.shape[1:])
                fh = open(out, "wb")
                np.lib.format.write_array_header_2_0(fh, {"descr": np.lib.format.dtype_to_descr(np.dtype(np.float16)),
                                                          "fortran_order": False, "shape": shape})
            fh.write(np.ascontiguousarray(tok).tobytes())
            fh.flush()
    fh.close()
    del model
    if dev == "cuda":
        torch.cuda.empty_cache()
    return shape


def vit_features(name: str, patch: int, paths: list[Path], batch: int = 4) -> np.ndarray:
    import timm
    import torch

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = timm.create_model(name, pretrained=True, num_classes=0, dynamic_img_size=True).to(dev).eval()
    if dev == "cuda":
        model = model.half()
    cfg = timm.data.resolve_data_config({}, model=model)
    mean = torch.tensor(cfg["mean"], device=dev).view(1, 3, 1, 1)
    std = torch.tensor(cfg["std"], device=dev).view(1, 3, 1, 1)
    w, h = (GRID[0] * patch, GRID[1] * patch) if patch == 14 else (640, 480)
    npref = getattr(model, "num_prefix_tokens", 1)
    out = []
    with torch.no_grad():
        for i in range(0, len(paths), batch):
            ims = [np.asarray(Image.open(p).convert("RGB").resize((w, h), Image.BICUBIC), dtype=np.float32) / 255
                   for p in paths[i:i + batch]]
            x = torch.from_numpy(np.stack(ims)).permute(0, 3, 1, 2).to(dev)
            x = ((x - mean) / std)
            x = x.half() if dev == "cuda" else x
            tok = model.forward_features(x)[:, npref:, :].float()
            tok = torch.nn.functional.normalize(tok, dim=-1)
            out.append(tok.reshape(len(ims), h // patch, w // patch, -1).cpu().numpy().astype(np.float16))
    return np.concatenate(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("frames", type=Path)
    ap.add_argument("--enc", nargs="+", default=["pixel", "dinov2_s"], choices=sorted(ENCODERS))
    ap.add_argument("--cams", nargs="+", help="only these cameras (default: every camera in labels.jsonl)")
    args = ap.parse_args()
    jobs = load_jobs(args.frames)
    cams = args.cams or sorted({j["camera"] for j in jobs})
    for enc in args.enc:
        name, patch = ENCODERS[enc]
        for cam in cams:
            out = args.frames / f"feat_{enc}_{cam}.npz"
            npy = args.frames / f"feat_{enc}_{cam}.npy"
            ids_json = args.frames / f"feat_{enc}_{cam}.ids.json"
            if out.exists() or (npy.exists() and ids_json.exists()):
                print(f"feat_{enc}_{cam} exists")
                continue
            js = [j for j in jobs if j["camera"] == cam and (args.frames / f"{j['id']}.png").exists()]
            paths = [args.frames / f"{j['id']}.png" for j in js]
            if name is None:
                feat = pixel_features(paths)
                np.savez(out, ids=np.array([j["id"] for j in js]), feat=feat)
                print(f"{out.name}: {feat.shape}", flush=True)
            else:
                shape = vit_features_to_disk(name, patch, paths, npy)
                ids_json.write_text(json.dumps([j["id"] for j in js]), encoding="utf-8")   # written last: marks done
                print(f"{npy.name}: {shape}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
