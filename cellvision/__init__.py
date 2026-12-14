"""Camera-verified cell models: does the station still match its cell pack?

Every change-impact certificate SHODH issues assumes the cell is where
`cell.yaml` says it is. This package checks that assumption with a fixed camera
and frozen vision encoders, and turns the answer into the engine's terms:
a frame confirmed within tolerance is evidence; one that cannot be confirmed is
a gap (the engine abstains); one measurably moved becomes a candidate
frame-offset change the engine can certify.

    scene.py           station geometry from the cell pack (tools/make_station_geometry)
                       + cameras, materials, and the monitored groups
    plan.py            the render manifest: normal frames and ground-truth deviations
    blender_render.py  runs inside Blender: renders every job in a manifest
    encoders.py        frozen encoders -> patch features (DINOv2, SigLIP, CLIP) + pixel baseline
    detect.py          per-location reference bank, conformal threshold, detection curves
"""
