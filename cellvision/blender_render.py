"""Render a manifest of station snapshots. Runs INSIDE Blender (4.2 LTS):

    blender -b -P cellvision/blender_render.py -- <scene.json> <manifest.json> <out_dir> [--start N] [--end M]
            [--samples 48] [--cpu]

Every job is the same station seen by one fixed camera, with
  * a deviation (the ground truth): a monitored group translated by t_mm and/or
    turned yaw_deg about its frame, parts hidden (a missing hinge), or a foreign
    object added;
  * nuisance (normal operation): light level and colour, camera vibration, and
    the render's own sampling noise (seeded per job).

Writes <out_dir>/<job id>.png and appends one JSON line per job to
<out_dir>/labels.jsonl with the job and each group's projected 2D box.
Texture coordinates are per object, so a displaced part carries its texture
with it, as a real one would.
"""

import json
import math
import sys
from pathlib import Path

import bpy
import mathutils
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:]
scene_path, manifest_path, out_dir = (Path(a).resolve() for a in argv[:3])


def opt(name, default, cast=int):
    return cast(argv[argv.index(name) + 1]) if name in argv else default


START, END = opt("--start", 0), opt("--end", 10 ** 9)
SAMPLES = opt("--samples", 16)
CPU = "--cpu" in argv

S = json.loads(scene_path.read_text(encoding="utf-8"))
JOBS = json.loads(manifest_path.read_text(encoding="utf-8"))["jobs"][START:END]
out_dir.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------- scene

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = "--no-denoise" not in argv
scene.cycles.denoising_use_gpu = True
scene.cycles.use_adaptive_sampling = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
if not CPU:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "CUDA"
    scene.cycles.device = "GPU" if any(d.use for d in prefs.devices) else "CPU"
    print("cycles device:", scene.cycles.device, [d.name for d in prefs.devices if d.use])


def material(name, spec):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = spec["rough"]
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 18.0
    tex.inputs["Detail"].default_value = 8.0
    coord = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(coord.outputs["Object"], tex.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    c = spec["color"]
    k = spec["noise"]
    ramp.color_ramp.elements[0].color = (c[0] * (1 - k), c[1] * (1 - k), c[2] * (1 - k), 1)
    ramp.color_ramp.elements[1].color = (min(1, c[0] * (1 + k)), min(1, c[1] * (1 + k)), min(1, c[2] * (1 + k)), 1)
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return m


MATS = {k: material(k, v) for k, v in S["materials"].items()}

# --photoreal <dir>: CC0 scanned materials (Poly Haven) box-projected in object
# space, and a factory HDRI as the world light, chosen and rotated per job.
PHOTO = Path(argv[argv.index("--photoreal") + 1]).resolve() if "--photoreal" in argv else None
PHOTO_MATS = {"floor": ("concrete_floor_worn_001", None, 1.5), "feeder": ("metal_plate", None, 2.0),
              "hinges": ("rusty_metal_02", None, 6.0), "body_in_white": ("metal_plate_02", (1.5, 1.55, 1.65), 1.0),
              "reject_rack": ("blue_metal_plate", (1.0, 0.45, 0.2), 2.0),
              "fence": ("painted_metal_shutter", (1.0, 0.85, 0.2), 2.0)}


def photo_material(name, tex, tint, scale):
    m = bpy.data.materials.new(f"{name}_photo")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])

    def image(kind, colour):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(PHOTO / f"{tex}_{kind}.jpg"))
        node.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        node.projection = "BOX"
        node.projection_blend = 0.2
        nt.links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        return node

    diff = image("diff", True)
    if tint:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        nt.links.new(diff.outputs["Color"], mix.inputs[6])
        mix.inputs[7].default_value = (*tint, 1.0)
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(diff.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(image("rough", False).outputs["Color"], bsdf.inputs["Roughness"])
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(image("nor", False).outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if name in ("feeder", "body_in_white", "reject_rack", "hinges"):
        bsdf.inputs["Metallic"].default_value = 0.6
    return m


if PHOTO:
    for k, (tex, tint, scale) in PHOTO_MATS.items():
        MATS[k] = photo_material(k, tex, tint, scale)
    HDRIS = [bpy.data.images.load(str(p)) for p in sorted(PHOTO.glob("hdri_*.hdr"))]


def box_mesh(name, boxes, mat):
    verts, faces = [], []
    for (x0, y0, z0, x1, y1, z1) in boxes:
        b = len(verts)
        verts += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                  (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        faces += [(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7), (b, b + 1, b + 5, b + 4),
                  (b + 1, b + 2, b + 6, b + 5), (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    scene.collection.objects.link(ob)
    return ob


OBJ = {}
for name, boxes in S["parts"].items():
    mat = MATS.get(name, MATS["feeder"])
    if name == "hinges":                       # one object per hinge, so one can go missing
        for i, b in enumerate(boxes):
            OBJ[f"hinges_{i}"] = box_mesh(f"hinges_{i}", [b], mat)
    else:
        OBJ[name] = box_mesh(name, boxes, mat)
fx0, fy0, fx1, fy1 = S["floor"]
OBJ["floor"] = box_mesh("floor", [(fx0, fy0, -0.02, fx1, fy1, 0.0)], MATS["floor"])
FOREIGN = box_mesh("foreign", [(-0.125, -0.075, 0.0, 0.125, 0.075, 0.10)], MATS["foreign"])
FOREIGN.hide_render = True

GROUP_OBJS = {}
for g, spec in S["groups"].items():
    names = []
    for p in spec["parts"]:
        names += [k for k in OBJ if k == p or k.startswith(p + "_")]
    GROUP_OBJS[g] = names

# lights: two high-bay area lights over the station, a dim world
world = bpy.data.worlds.new("world")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.36, 0.38, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
scene.world = world
ENV = ENV_MAP = None
if PHOTO:
    wnt = world.node_tree
    ENV = wnt.nodes.new("ShaderNodeTexEnvironment")
    ENV.image = HDRIS[0]
    ENV_MAP = wnt.nodes.new("ShaderNodeMapping")
    wnt.links.new(wnt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], ENV_MAP.inputs["Vector"])
    wnt.links.new(ENV_MAP.outputs["Vector"], ENV.inputs["Vector"])
    wnt.links.new(ENV.outputs["Color"], wnt.nodes["Background"].inputs["Color"])
    wnt.nodes["Background"].inputs["Strength"].default_value = 1.0
LIGHTS = []
for i, loc in enumerate([(0.2, -0.6, 4.0), (1.2, 0.6, 4.2)]):
    ld = bpy.data.lights.new(f"bay{i}", "AREA")
    ld.size = 2.5
    lo = bpy.data.objects.new(f"bay{i}", ld)
    lo.location = loc
    scene.collection.objects.link(lo)
    LIGHTS.append((lo, ld))
BASE_ENERGY = 180.0

CAMS = {}
for name, c in S["cameras"].items():
    cd = bpy.data.cameras.new(name)
    cd.lens = c["focal_mm"]
    cd.sensor_width = 36.0
    co = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(co)
    loc = mathutils.Vector(c["loc"])
    co.location = loc
    co.rotation_mode = "QUATERNION"
    co["base_q"] = list((mathutils.Vector(c["look_at"]) - loc).to_track_quat("-Z", "Y"))
    co["base_loc"] = list(loc)
    CAMS[name] = co


def kelvin_rgb(k):
    """Approximate black-body colour (Tanner Helland's fit), normalised."""
    t = k / 100.0
    r = 255 if t <= 66 else 329.698727446 * ((t - 60) ** -0.1332047592)
    g = 99.4708025861 * math.log(t) - 161.1195681661 if t <= 66 else 288.1221695283 * ((t - 60) ** -0.0755148492)
    b = 255 if t >= 66 else (0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307)
    rgb = [max(0, min(255, v)) / 255 for v in (r, g, b)]
    m = max(rgb)
    return [v / m for v in rgb]


# --------------------------------------------------------------------------- jobs

def reset():
    for ob in OBJ.values():
        ob.matrix_world = mathutils.Matrix.Identity(4)
        ob.hide_render = False
    FOREIGN.hide_render = True


def apply(job):
    dev = job.get("deviation") or {}
    g = dev.get("group")
    if g:
        pivot = mathutils.Vector(S["groups"][g]["frame_xyz"])
        t = mathutils.Vector([v / 1000.0 for v in dev.get("t_mm", [0, 0, 0])])
        rot = mathutils.Matrix.Rotation(math.radians(dev.get("yaw_deg", 0.0)), 4, "Z")
        m = mathutils.Matrix.Translation(pivot + t) @ rot @ mathutils.Matrix.Translation(-pivot)
        for name in GROUP_OBJS[g]:
            OBJ[name].matrix_world = m
    for name in dev.get("hide", []):
        OBJ[name].hide_render = True
    if dev.get("foreign"):
        FOREIGN.hide_render = False
        FOREIGN.location = dev["foreign"]["xyz"]
        FOREIGN.rotation_euler = (0, 0, math.radians(dev["foreign"].get("yaw_deg", 0)))
    nz = job.get("nuisance") or {}
    rgb = kelvin_rgb(nz.get("temp_k", 5000))
    for i, (lo, ld) in enumerate(LIGHTS):
        ld.energy = BASE_ENERGY * nz.get("light", 1.0) * (nz.get("light2", 1.0) if i else 1.0)
        ld.color = rgb
        if PHOTO:
            ld.energy *= 0.5                 # the HDRI carries part of the light
    if PHOTO:
        ENV.image = HDRIS[int(nz.get("hdri", 0)) % len(HDRIS)]
        ENV_MAP.inputs["Rotation"].default_value = (0, 0, math.radians(nz.get("hdri_rot_deg", 0.0)))
        world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8 * nz.get("light", 1.0)
    cam = CAMS[job["camera"]]
    q = mathutils.Quaternion(cam["base_q"])
    rx, ry, rz = [math.radians(v) for v in nz.get("cam_rot_deg", [0, 0, 0])]
    cam.rotation_quaternion = q @ mathutils.Euler((rx, ry, rz)).to_quaternion()
    cam.location = mathutils.Vector(cam["base_loc"]) + mathutils.Vector([v / 1000 for v in nz.get("cam_t_mm", [0, 0, 0])])
    scene.camera = cam
    res = S["cameras"][job["camera"]]["res"]
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.cycles.seed = int(nz.get("seed", 0))


def boxes2d(job):
    """Each monitored group's bounding box in pixels (x0, y0, x1, y1), after the job's transform."""
    bpy.context.view_layer.update()
    res = S["cameras"][job["camera"]]["res"]
    out = {}
    for g, names in GROUP_OBJS.items():
        xs, ys = [], []
        for name in names:
            ob = OBJ[name]
            if ob.hide_render:
                continue
            for v in ob.data.vertices:
                p = world_to_camera_view(scene, scene.camera, ob.matrix_world @ v.co)
                if p.z > 0:
                    xs.append(p.x * res[0])
                    ys.append((1 - p.y) * res[1])
        if xs:
            x0, x1 = max(0, min(xs)), min(res[0], max(xs))
            y0, y1 = max(0, min(ys)), min(res[1], max(ys))
            if x1 > x0 and y1 > y0:
                out[g] = [round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)]
    return out


labels = (out_dir / "labels.jsonl").open("a", encoding="utf-8")
for job in JOBS:
    path = out_dir / f"{job['id']}.png"
    if path.exists():
        continue
    reset()
    apply(job)
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    labels.write(json.dumps({**job, "boxes": boxes2d(job)}) + "\n")
    labels.flush()
labels.close()
