"""Paper 2 figures from the analysis outputs in a frames directory.

    python -m cellvision.plots out/cellvision/car

fig_detect.{pdf,png}   detection rate vs displacement for --detect-enc (default: the paper's raw pixels and
                       two small DINO encoders), one panel per camera
                       (feeder group; the 3 mm tolerance marked)
fig_measure.{pdf,png}  measurement error and interval half-width vs displacement, per group
fig_bridge.{pdf,png}   bound / gap / moved decisions against the truth, per group
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42})   # TrueType, not Type 3 (IEEE PDF checks)
import matplotlib.pyplot as plt                         # noqa: E402

LABEL = {"pixel": "raw pixels", "dinov2_s": "DINOv2 S", "dinov2_b": "DINOv2 B", "dinov3_s": "DINOv3 S",
         "dinov3_b": "DINOv3 B", "siglip2_b": "SigLIP 2 B", "clip_b": "CLIP B"}
NAME = {"feeder": "hinge feeder", "reject_rack": "reject rack", "body": "car body"}
CAM = {"overview": "overview camera (0.2 px/mm)", "feeder": "feeder close up camera (0.6 px/mm)", "pillar": "pillar camera (0.55 px/mm)"}


def fig_detect(frames: Path, encs: list[str]) -> None:
    res = json.loads((frames / "detect.json").read_text(encoding="utf-8"))
    cams = [c for c in ("overview", "feeder", "pillar") if any(r["camera"] == c for r in res)]
    fig, axes = plt.subplots(1, len(cams), figsize=(3.3 * len(cams), 2.8), sharey=True)
    axes = [axes] if len(cams) == 1 else axes
    for ax, cam in zip(axes, cams):
        group = "body" if cam == "pillar" else "feeder"
        for r in res:
            if r["camera"] != cam or group not in r["regions"] or r["encoder"] not in encs:
                continue
            bm = r["regions"][group]["by_mag"]
            pts = sorted((float(k.split(":")[1]), v["tpr"]) for k, v in bm.items() if k.startswith("shift:"))
            ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", ms=3, lw=1.2,
                    label=LABEL.get(r["encoder"], r["encoder"]), ls="--" if r["encoder"] == "pixel" else "-")
        ax.axvline(3, color="0.5", lw=0.8, ls=":")
        ax.text(3.1, 0.03, "3 mm tolerance", fontsize=6, color="0.4")
        ax.set_xscale("log")
        ax.set_xticks([0.5, 1, 2, 3, 5, 8, 12, 20])
        ax.set_xticklabels(["0.5", "1", "2", "3", "5", "8", "12", "20"], fontsize=7)
        ax.set_title(f"{NAME.get(group, group)}, {CAM[cam]}", fontsize=8)
        ax.set_xlabel("displacement (mm)", fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("detection rate at α = 0.05", fontsize=8)
    axes[-1].legend(fontsize=6, frameon=False, loc="lower right")
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(frames / f"fig_detect.{ext}", dpi=200)


def fig_measure(frames: Path, source: str) -> None:
    res = json.loads((frames / f"measure_{source}.json").read_text(encoding="utf-8"))["groups"]
    fig, axes = plt.subplots(1, len(res), figsize=(3.3 * len(res), 2.8))
    for ax, (g, v) in zip(axes, res.items()):
        mags = sorted(v["by_mag"], key=float)
        x = [float(m) for m in mags]
        for k, axis in enumerate("xyz"):
            ax.plot(x, [v["by_mag"][m]["mae_mm"][k] for m in mags], marker="o", ms=3, lw=1.2, label=f"error {axis}")
            ax.plot(x, [v["by_mag"][m]["halfwidth_mm"][k] for m in mags], lw=0.8, ls=":", color=ax.lines[-1].get_color(),
                    label=f"interval ± {axis}")
        ax.set_title(f"{NAME.get(g, g)}: coverage {v['coverage']:.2f} (target {1 - json.loads((frames / f'measure_{source}.json').read_text())['alpha']:.2f})",
                     fontsize=8)
        ax.set_xlabel("true displacement (mm)", fontsize=8)
        ax.set_ylabel("mm", fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    h, lab = axes[0].get_legend_handles_labels()        # one legend above the panels, clear of the data
    fig.legend(h, lab, fontsize=6.5, frameon=False, ncol=6, loc="upper center", bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    for ext in ("pdf", "png"):
        fig.savefig(frames / f"fig_measure.{ext}", dpi=200)


def fig_bridge(frames: Path, source: str) -> None:
    p = frames / f"bridge_{source}.json"
    if not p.exists():
        return
    res = json.loads(p.read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(5.2, 2.6))
    colors = {"bound": "#2f6db5", "gap": "#bbbbbb", "moved": "#e8a33d"}
    labels = []
    y = 0
    for g, v in res.items():
        for truth in ("inside", "outside"):
            left = 0
            n = sum(c for k, c in v["confusion"].items() if k.startswith(truth))
            for d in ("bound", "gap", "moved"):
                c = v["confusion"].get(f"{truth}->{d}", 0)
                if c:
                    ax.barh(y, c / n, left=left, color=colors[d], edgecolor="white",
                            label={"bound": "confirmed", "gap": "abstain", "moved": "moved"}[d] if not labels.count(d) else None)
                    labels.append(d)
                    if c / n > 0.08:
                        ax.text(left + c / n / 2, y, str(c), ha="center", va="center", fontsize=6,
                                color="white" if d != "gap" else "black")
                    left += c / n
            ax.text(-0.01, y, f"{NAME.get(g, g)}, truly {truth} {v['tolerance_mm']:g} mm", ha="right", va="center", fontsize=7)
            y += 1
    ax.set_xlim(0, 1)
    ax.set_yticks([])
    ax.set_xlabel("share of test frames", fontsize=8)
    ax.legend(fontsize=7, frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.18))
    ax.spines[["top", "right", "left"]].set_visible(False)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(frames / f"fig_bridge.{ext}", dpi=200, bbox_inches="tight")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("frames", type=Path)
    ap.add_argument("--source", default="direct")
    ap.add_argument("--detect-enc", nargs="+", default=["pixel", "dinov2_s", "dinov3_s"])
    args = ap.parse_args()
    for f in (lambda: fig_detect(args.frames, args.detect_enc), lambda: fig_measure(args.frames, args.source),
              lambda: fig_bridge(args.frames, args.source)):
        try:
            f()
        except FileNotFoundError as exc:
            print(f"skipped: {exc}")
    print("figures written to", args.frames)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
