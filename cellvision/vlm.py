"""The obvious baseline: ask a vision-language model whether the part has moved.

Each query shows the model one image: the station as taught (a reference
frame, left, "A") beside the frame under test (right, "B"), and asks about one
monitored group. The model answers JSON:

    {"moved": "yes"|"no", "displacement_mm": number, "confidence": 0-100}

Scored two ways, so the VLM gets the same treatment as the encoders:
  * raw      its own yes/no, false-alarm and detection rates as answered;
  * conformal  a score (confidence if "yes", 100 - confidence if "no") with the
             split-conformal threshold set on normal `cal` frames at alpha.

Replies are cached in benchmark/cache/vlm/ (model + frame ids + prompt), so a
table regenerates without new calls.

    python -m cellvision.vlm out/cellvision/car --model nvidia/nemotron-3.5-super-vl-120b-a12b --cams feeder overview
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import httpx
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import os                                              # noqa: E402


def _load_key(env: str) -> str:
    key = os.environ.get(env)
    if not key:
        raise SystemExit(f"set {env} (and CELLCHECK_VLM_URL) to query a model; cached replies need neither")
    return key

CACHE = ROOT / "benchmark" / "cache" / "vlm"
URL = os.environ.get("CELLCHECK_VLM_URL", "")   # any OpenAI compatible chat completions endpoint
MAX_TOKENS = 8192      # 2048 left 106 of the first 512 replies empty (reasoning ran out of budget)
WHAT = {"feeder": "the small metal hinge feeder table (with the hinge parts on it)",
        "reject_rack": "the reject rack (the small stand with an orange or blue top)",
        "body": "the car body (the large body-in-white on the conveyor)"}
GROUPS = {"overview": ["feeder", "reject_rack", "body"], "feeder": ["feeder", "reject_rack"], "pillar": ["body"]}
PROMPT = """You inspect a robot work cell before a program change is approved.
Left (A) is the cell exactly as it was taught. Right (B) is the cell now, from the same fixed camera.
Lighting may differ slightly and the camera may vibrate a little; ignore that.

Question: compared with A, has {what} moved in B? Even a few millimetres matters.
Reply with JSON only: {{"moved": "yes" or "no", "displacement_mm": your estimate of how far it moved (0 if not), "confidence": 0-100}}"""
# Positive control (added 2026-11-06): does the model see a change at all? Asked on the missing hinge
# frames and the normal test frames, so an all "no" result above cannot be a blind model or a broken image.
CONTROL = """You inspect a robot work cell before a program change is approved.
Left (A) is the cell exactly as it was taught. Right (B) is the cell now, from the same fixed camera.
Lighting may differ slightly and the camera may vibrate a little; ignore that.

Question: compared with A, is any part missing from {what} in B?
Reply with JSON only: {{"missing": "yes" or "no", "confidence": 0-100}}"""


def pair_image(ref: Path, test: Path, w: int = 640) -> str:
    a, b = (Image.open(p).convert("RGB") for p in (ref, test))
    h = int(a.height * w / a.width)
    a, b = a.resize((w, h), Image.BICUBIC), b.resize((w, h), Image.BICUBIC)
    out = Image.new("RGB", (2 * w + 8, h), "white")
    out.paste(a, (0, 0))
    out.paste(b, (w + 8, 0))
    d = ImageDraw.Draw(out)
    for x, s in ((8, "A  (taught)"), (w + 16, "B  (now)")):
        d.rectangle([x - 4, 4, x + 100, 24], fill="black")
        d.text((x, 8), s, fill="white")
    buf = io.BytesIO()
    out.save(buf, "JPEG", quality=92)
    return base64.b64encode(buf.getvalue()).decode()


def ask(client: httpx.Client, key: str, model: str, ref: Path, test: Path, group: str, template: str = PROMPT) -> str:
    prompt = template.format(what=WHAT[group])
    h = hashlib.sha256(f"{model}|{ref.name}|{test.name}|{prompt}".encode()).hexdigest()[:24]
    hit = CACHE / model.replace("/", "__") / f"{h}.json"
    if hit.exists():
        content = json.loads(hit.read_text(encoding="utf-8"))["content"]
        if content.strip():
            return content
        # an empty reply means the output budget ran out while the model was still reasoning:
        # ask again with a larger budget rather than score it as "not moved" (PAPERS.md, 2026-11-06)
    body = {"model": model, "max_tokens": MAX_TOKENS, "temperature": 0,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + pair_image(ref, test)}}]}]}
    for attempt in range(20):
        try:
            r = client.post(URL, json=body, headers={"Authorization": f"Bearer {key}"})
        except httpx.TransportError:
            time.sleep(min(60, 2 ** attempt))
            continue
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(min(60, 2 ** attempt))
            continue
        r.raise_for_status()
        content = r.json()["choices"][0]["message"].get("content") or ""
        hit.parent.mkdir(parents=True, exist_ok=True)
        hit.write_text(json.dumps({"model": model, "content": content, "max_tokens": MAX_TOKENS}), encoding="utf-8")
        return content
    raise RuntimeError(f"{model}: retries exhausted")


def parse(raw: str) -> dict:
    m = re.findall(r"\{[^{}]*\}", raw, re.S)
    for blob in reversed(m):
        try:
            d = json.loads(blob)
            moved = str(d.get("moved", d.get("missing", ""))).strip().lower().startswith("y")
            conf = float(d.get("confidence", 50))
            return {"moved": moved, "mm": float(d.get("displacement_mm", 0) or 0), "conf": conf,
                    "score": conf if moved else 100 - conf, "valid": True}
        except (ValueError, TypeError):
            continue
    return {"moved": False, "mm": 0.0, "conf": 0.0, "score": 0.0, "valid": False}


def run(frames: Path, model: str, cams: list[str], n_normal: int, key_env: str) -> list[dict]:
    jobs = [json.loads(ln) for ln in (frames / "labels.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    have = {p.stem for p in frames.glob("*.png")}
    jobs = [j for j in jobs if j["id"] in have]
    key = _load_key(key_env)
    client = httpx.Client(timeout=600)
    rows = []
    for cam in cams:
        ref = frames / f"{next(j['id'] for j in jobs if j['camera'] == cam and j['split'] == 'ref')}.png"
        normals = {s: [j for j in jobs if j["camera"] == cam and j["split"] == s and j["kind"] == "normal"][:n_normal]
                   for s in ("cal", "test")}
        for g in GROUPS[cam]:
            todo = [(j, "normal") for s in ("cal", "test") for j in normals[s]]
            todo += [(j, "shift") for j in jobs if j["camera"] == cam and j["split"] == "test" and j["kind"] == "shift"
                     and j["deviation"].get("group") == g and not j["deviation"].get("repeat")]
            if g == "feeder":
                todo += [(j, "missing") for j in jobs if j["camera"] == cam and j["split"] == "test" and j["kind"] == "missing"]
            for j, kind in todo:
                raw = ask(client, key, model, ref, frames / f"{j['id']}.png", g)
                p = parse(raw)
                rows.append({"camera": cam, "group": g, "id": j["id"], "split": j["split"], "kind": kind,
                             "mag_mm": j["deviation"].get("mag_mm"), **p})
            print(f"{cam}/{g}: {len([r for r in rows if r['camera'] == cam and r['group'] == g])} queries", flush=True)
        if "feeder" in GROUPS[cam]:
            ctl = [(j, "normal") for j in normals["test"]]
            ctl += [(j, "missing") for j in jobs if j["camera"] == cam and j["split"] == "test" and j["kind"] == "missing"]
            for j, kind in ctl:
                p = parse(ask(client, key, model, ref, frames / f"{j['id']}.png", "feeder", CONTROL))
                rows.append({"camera": cam, "group": "feeder", "id": j["id"], "split": j["split"], "kind": kind,
                             "question": "control_missing", "mag_mm": None, **p})
            print(f"{cam}/control: {len(ctl)} queries", flush=True)
    return rows


def summarise(rows: list[dict], alpha: float) -> dict:
    out = {}
    main = [r for r in rows if "question" not in r]
    for (cam, g) in sorted({(r["camera"], r["group"]) for r in main}):
        rs = [r for r in main if r["camera"] == cam and r["group"] == g and r["valid"]]
        cal = sorted(r["score"] for r in rs if r["kind"] == "normal" and r["split"] == "cal")
        k = math.ceil((len(cal) + 1) * (1 - alpha))
        tau = cal[k - 1] if k <= len(cal) else float("inf")
        tn = [r for r in rs if r["kind"] == "normal" and r["split"] == "test"]
        by = defaultdict(list)
        for r in rs:
            if r["kind"] == "shift":
                by[r["mag_mm"]].append(r)
        out[f"{cam}/{g}"] = {
            "raw_far": sum(r["moved"] for r in tn) / max(1, len(tn)),
            "conformal_tau": tau, "conformal_far": sum(r["score"] > tau for r in tn) / max(1, len(tn)),
            "raw_tpr": {f"{m:g}": sum(r["moved"] for r in v) / len(v) for m, v in sorted(by.items())},
            "conformal_tpr": {f"{m:g}": sum(r["score"] > tau for r in v) / len(v) for m, v in sorted(by.items())},
            "mm_estimate_mae": {f"{m:g}": sum(abs(r["mm"] - m) for r in v) / len(v) for m, v in sorted(by.items())},
            "missing_tpr": (sum(r["moved"] for r in rs if r["kind"] == "missing") / max(1, sum(r["kind"] == "missing" for r in rs))
                            if g == "feeder" else None),
            "invalid": sum(not r["valid"] for r in main if r["camera"] == cam and r["group"] == g),
            "n": sum(r["camera"] == cam and r["group"] == g for r in main),
        }
    for cam in sorted({r["camera"] for r in rows if r.get("question") == "control_missing"}):
        rs = [r for r in rows if r.get("question") == "control_missing" and r["camera"] == cam and r["valid"]]
        out[f"{cam}/control_missing"] = {
            "yes_on_normal": sum(r["moved"] for r in rs if r["kind"] == "normal") / max(1, sum(r["kind"] == "normal" for r in rs)),
            "yes_on_missing": sum(r["moved"] for r in rs if r["kind"] == "missing") / max(1, sum(r["kind"] == "missing" for r in rs)),
            "n_normal": sum(r["kind"] == "normal" for r in rs), "n_missing": sum(r["kind"] == "missing" for r in rs),
            "invalid": sum(not r["valid"] for r in rows if r.get("question") == "control_missing" and r["camera"] == cam),
        }
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("frames", type=Path)
    ap.add_argument("--model", default="nvidia/nemotron-3.5-super-vl-120b-a12b")
    ap.add_argument("--key", default="CELLCHECK_VLM_API_KEY")
    ap.add_argument("--cams", nargs="+", default=["feeder", "overview"])
    ap.add_argument("--n-normal", type=int, default=40, help="normal frames per split per camera")
    ap.add_argument("--alpha", type=float, default=0.05)
    args = ap.parse_args()
    rows = run(args.frames, args.model, args.cams, args.n_normal, args.key)
    tag = args.model.replace("/", "__")
    (args.frames / f"vlm_{tag}.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    s = summarise(rows, args.alpha)
    (args.frames / f"vlm_{tag}.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    print(json.dumps(s, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
