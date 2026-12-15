# cellcheck

Code and data for the paper

> **From Detection to Measurement: Checking Robot Cell Geometry from Fixed Cameras with Calibrated Error Bounds**
> Saurabh Ahire, 2026. Preprint, Zenodo, [doi:10.5281/zenodo.25220996](https://doi.org/10.5281/zenodo.25220996). [PDF](paper/Ahire2026_FromDetectionToMeasurement.pdf)

A robot program edit can be checked against a model of the cell before it runs, but the check is
only as true as the model. This paper asks whether fixed cameras can confirm, and only when it is
true, that a cell still matches its model to the tolerance a taught point can absorb.

* **Detection does not certify.** On 1,976 rendered frames of an automotive hinge station from 3
  cameras with millimetre ground truth, raw pixels and six frozen encoders (DINOv2, DINOv3, SigLIP 2,
  CLIP) detect moves from 5 mm, but none detects a 3 mm move in more than 83 % of frames at a false
  alarm rate fixed in advance. A 120B vision language model reports no move up to 20 mm.
* **Measurement with a decision that fails safe.** A direct 3D alignment guided by the cell model,
  with a normalised split conformal interval and a three way rule (confirmed / moved / abstain),
  confirmed 0 of the 180 test parts truly outside tolerance.
* **Geometry predicts abstention.** The stacked camera Jacobians alone predict which axis is poorly
  observed, and that is where the rule abstains.
* **A second, photoreal domain** (CC0 scanned materials and factory HDR light, 996 frames) keeps the
  measurement's accuracy; detector thresholds carried across domains alarm on most normal frames.

## Reproduce the paper's numbers (no GPU, no frames)

```
pip install numpy matplotlib pillow
python reproduce.py
```

This recomputes the observability analysis from the camera models, every macro and table of the
paper from the detection, measurement, VLM and cross domain result files, and the detection,
measurement and decision figures, and checks them against the committed copies byte for byte.
Every number in the paper comes from `paper/generated/numbers.tex` and `tables.tex`; none is typed by
hand. Build the PDF with `pdflatex main && bibtex main && pdflatex main && pdflatex main` in `paper/`.

## Full pipeline from scratch

The frames (about 29 GB) and encoder features are not in the repository; they regenerate exactly
from the seeded manifests.

```
# 1. render (Blender 4.2 LTS; nuisance and sampling are seeded per frame)
blender -b -P cellvision/blender_render.py -- out/cellvision/scene_car.json out/cellvision/manifest_car.json out/cellvision/car
blender -b -P cellvision/blender_render.py -- out/cellvision/scene_car.json out/cellvision/manifest_car_photo.json out/cellvision/car_photo --photoreal <cc0 dir>

# 2. features (torch + timm; weights download from the timm hub)
python -m cellvision.encoders out/cellvision/car --enc pixel dinov2_s dinov2_b dinov3_s dinov3_b siglip2_b clip_b

# 3. detection, measurement, observability
python -m cellvision.detect  out/cellvision/car --enc pixel dinov2_s dinov2_b dinov3_s dinov3_b siglip2_b clip_b
python -m cellvision.measure out/cellvision/car --source direct          # also: pixel, dinov2_s, dinov3_s
python -m cellvision.observability out/cellvision/car

# 4. photoreal domain, within and across domains
python -m cellvision.encoders out/cellvision/car_photo --enc pixel dinov2_s dinov3_s siglip2_b
python -m cellvision.detect  out/cellvision/car_photo --enc pixel dinov2_s dinov3_s siglip2_b
python -m cellvision.detect  out/cellvision/car_photo --enc pixel dinov2_s dinov3_s siglip2_b --taus-from out/cellvision/car/detect.json
python -m cellvision.measure out/cellvision/car_photo --source direct

# 5. vision language model baseline (replies cached in benchmark/cache/vlm/)
python -m cellvision.vlm out/cellvision/car --cams feeder overview

# 6. paper numbers, tables and figures
python -m cellvision.p2_tex
python -m cellvision.plots out/cellvision/car
python -m cellvision.fig_cameras out/cellvision/car
```

`<cc0 dir>` holds the six Poly Haven materials (`<name>_diff.jpg`, `_nor.jpg`, `_rough.jpg`) and four
HDR panoramas (`hdri_<name>.hdr`) listed in `out/cellvision/cc0_assets.json`, all CC0 from
polyhaven.com. To query a vision language model for replies that are not cached, set
`CELLCHECK_VLM_URL` (any OpenAI compatible chat completions endpoint) and `CELLCHECK_VLM_API_KEY`.

## Layout

| Path | Contents |
| --- | --- |
| `cellvision/` | Rendering (`blender_render.py`, `plan.py`), camera geometry, encoders, detection, measurement, conformal intervals, the three way rule (`bridge.py`), observability, VLM baseline, LaTeX and figure generation |
| `out/cellvision/scene_car.json` | The station geometry, cameras, monitored groups and tolerances |
| `out/cellvision/manifest_*.json` | Seeded render manifests: every frame's split, camera, deviation and nuisance |
| `out/cellvision/car/`, `car_photo/` | Results: frame labels, detection, per estimate measurements (`measure_*.jsonl`, including the ablation variants), observability, VLM replies scored, reteach cases |
| `benchmark/cache/vlm/` | Every raw VLM reply |
| `paper/` | LaTeX source, bibliography, generated numbers and tables, figures, compiled PDF |

## What is not included

`scene.py`, which wrote `scene_car.json` from the cell model, and the lifter and certificate used for
the two reteach cases in Section VIII are components of a commercial system (SHODH Robotics) and are
not released as source. The scene file they produced and their outputs for both cases
(`out/cellvision/car/case_*.md`) are included. `bridge.py` imports them only for `--case`; the
decision rule itself (`decide`, `truth`) is plain Python.

## Companion paper

*Correct on the First Part, Unsafe on the Second: Safety Gated Natural Language Reprogramming of
Industrial Robot Cells* checks program edits against the cell model this paper verifies.
Code: [robochange](https://github.com/automatewithsaurabh/robochange).

## Citation

```bibtex
@misc{ahire2026detection,
  author = {Ahire, Saurabh},
  title  = {From Detection to Measurement: Checking Robot Cell Geometry from Fixed Cameras with Calibrated Error Bounds},
  year   = {2026},
  note   = {Preprint, Zenodo},
  doi    = {10.5281/zenodo.25220996}
}
```

## License

Code: MIT (see `LICENSE`). Scene, manifests, results and cached replies: CC BY 4.0.
The station is synthetic and rendered; no images of a real plant are included.

The author is the founder of SHODH Robotics, which develops the system evaluated here.
Contact: saurabhahire11@gmail.com
