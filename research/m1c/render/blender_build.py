"""Blender scene builder and renderer for M1c.1 rendered clips (D-71.1). Runs inside Blender 4.5 LTS:

  Blender -b --factory-startup --python-exit-code 1 -P research/m1c/render/blender_build.py -- \
      --spec out/m1c/render/E1_1004/sim/scene_spec.json --out out/m1c/render/E1_1004 \
      --engine EEVEE --samples 16 --frames 0,25,50,75 --views ceiling,eye [--masks] [--reference]

All geometry is procedural and authored in this file (no external assets). Output layout, by consumer:
  <out>/inference/<view>/frame_0000.png and <out>/inference/calibration.json   ordinary inference inputs: pixels,
                                                                            timestamps and camera calibration only
  <out>/reference/landmarks.json, <out>/reference/masks/<view>/frame_0000.png simulator-derived reference, never
                                                                            read by inference
  <out>/provenance/render_<engine>.json                                     versions, settings, digests, timings
Exploratory engineering code. Nothing here defines a measurand or criterion.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

ENGINES = {"EEVEE": "BLENDER_EEVEE_NEXT", "CYCLES": "CYCLES", "WORKBENCH": "BLENDER_WORKBENCH"}
MASK_IDS = {"person": (1.0, 0.0, 0.0), "forklift": (0.0, 1.0, 0.0), "load": (0.0, 0.0, 1.0), "rack": (1.0, 1.0, 0.0)}
LEG_LEN, HIP_Z, STRIDE_M, SWING_DEG = 0.88, 0.90, 1.4, 20.0


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--spec", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--engine", default="CYCLES", choices=sorted(ENGINES))
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="all")
    p.add_argument("--views", default="ceiling,eye")
    p.add_argument("--scale", type=int, default=100, help="resolution percentage")
    p.add_argument("--masks", action="store_true")
    p.add_argument("--reference", action="store_true")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


# ------------------------------------------------------------------------------------------------ materials and parts

def material(name, rgb, rough=0.6, metal=0.0, noise=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1.0)
    if noise:
        nt = m.node_tree
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 3.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*(c * (1 - noise) for c in rgb), 1.0)
        ramp.color_ramp.elements[1].color = (*(min(1.0, c * (1 + noise)) for c in rgb), 1.0)
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def tag(obj, cls):
    obj["rq1_class"] = cls
    return obj


def box(name, lo, hi, mat, parent=None, cls=None):
    lo, hi = Vector(lo), Vector(hi)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lo + hi) / 2)
    o = bpy.context.active_object
    o.name = name
    o.scale = hi - lo
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return tag(o, cls) if cls else o


def cylinder(name, r, depth, loc, rot, mat, parent=None, cls=None, verts=24):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return tag(o, cls) if cls else o


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o


# ------------------------------------------------------------------------------------------------ assets

def build_forklift(spec):
    d = spec["declared"]
    hl, hw = d["fork_length_m"] / 2, d["fork_width_m"] / 2
    yellow, dark = material("fork_body", (0.85, 0.62, 0.05), 0.45), material("fork_dark", (0.05, 0.05, 0.05), 0.8)
    steel = material("fork_steel", (0.35, 0.36, 0.38), 0.35, 0.8)
    root = empty("forklift")
    box("fork_chassis", (-hl, -hw + 0.06, 0.30), (hl - 0.30, hw - 0.06, 1.10), yellow, root, "forklift")
    box("fork_counterweight", (-hl, -hw + 0.04, 0.30), (-hl + 0.55, hw - 0.04, 1.35), yellow, root, "forklift")
    box("fork_seat", (-0.55, -0.25, 1.10), (-0.10, 0.25, 1.45), dark, root, "forklift")
    for sx in (-0.95, 0.75):
        for sy in (-hw + 0.10, hw - 0.10):
            box(f"fork_post_{sx}_{sy}", (sx - 0.04, sy - 0.04, 1.10), (sx + 0.04, sy + 0.04, 2.10), dark, root, "forklift")
    box("fork_guard", (-0.99, -hw + 0.06, 2.05), (0.79, hw - 0.06, 2.10), dark, root, "forklift")
    mast_h = 2.3 if spec["load_underside_m"] is None else 3.4
    for sy in (-0.40, 0.40):
        box(f"fork_mast_{sy}", (hl - 0.22, sy - 0.05, 0.10), (hl - 0.08, sy + 0.05, mast_h), steel, root, "forklift")
    for name, x, y in d["wheels"]:
        cylinder(f"fork_{name}", 0.30, 0.24, (x, y, 0.30), (math.pi / 2, 0, 0), dark, root, "forklift")
        empty(name, (x, y, 0.0), root)  # wheel-floor contact landmark
    carriage = empty("fork_carriage", (0, 0, 0.10), root)
    box("fork_backrest", (hl - 0.08, -0.55, 0.0), (hl - 0.02, 0.55, 1.10), steel, carriage, "forklift")
    for sy in (-0.30, 0.30):
        box(f"fork_tine_{sy}", (hl - 0.02, sy - 0.06, 0.03), (hl + 1.20, sy + 0.06, 0.08), steel, carriage, "forklift")
    if spec["load_underside_m"] is not None:
        lx, ll, lw = d["load_offset_m"], d["load_length_m"] / 2, d["load_width_m"] / 2
        wood, card = material("pallet", (0.45, 0.30, 0.15), 0.9, noise=0.2), material("goods", (0.62, 0.48, 0.30), 0.85)
        box("load_pallet", (lx - ll, -lw, 0.0), (lx + ll, lw, 0.15), wood, carriage, "load")
        box("load_goods", (lx - ll + 0.03, -lw + 0.03, 0.15), (lx + ll - 0.03, lw - 0.03, 1.0), card, carriage, "load")
        for name, sx, sy in (("load_fl", 1, 1), ("load_fr", 1, -1), ("load_rl", -1, 1), ("load_rr", -1, -1)):
            empty(name, (lx + sx * ll, sy * lw, 0.0), carriage)  # underside corner landmark
    return root, carriage


def build_person():
    vest, trousers = material("vest", (0.75, 0.95, 0.05), 0.7), material("trousers", (0.08, 0.10, 0.18), 0.8)
    skin, helmet = material("skin", (0.62, 0.45, 0.35), 0.6), material("helmet", (0.95, 0.95, 0.95), 0.4)
    root = empty("person")
    box("person_torso", (-0.13, -0.21, 0.90), (0.13, 0.21, 1.50), vest, root, "person")
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(0, 0, 1.62), segments=16, ring_count=8)
    head = bpy.context.active_object
    head.name, head.parent = "person_head", root
    head.data.materials.append(skin)
    tag(head, "person")
    cylinder("person_helmet", 0.12, 0.06, (0, 0, 1.72), (0, 0, 0), helmet, root, "person", 16)
    legs = {}
    for side, y in (("l", 0.10), ("r", -0.10)):
        hip = empty(f"hip_{side}", (0, y, HIP_Z), root)
        cylinder(f"person_leg_{side}", 0.07, LEG_LEN, (0, 0, -LEG_LEN / 2), (0, 0, 0), trousers, hip, "person", 12)
        box(f"person_boot_{side}", (-0.05, -0.05, -HIP_Z), (0.20, 0.05, -HIP_Z + 0.08), trousers, hip, "person")
        empty(f"foot_{side}", (0, 0, -HIP_Z), hip)  # foot-floor contact landmark (under the ankle)
        legs[side] = hip
        cylinder(f"person_arm_{side}", 0.05, 0.60, (0, y * 2.4, 1.18), (0, 0, 0), vest, root, "person", 12)
    return root, legs


def build_racks(spec):
    blue, orange = material("rack_upright", (0.10, 0.25, 0.65), 0.5, 0.3), material("rack_beam", (0.90, 0.40, 0.05), 0.5, 0.3)
    card = material("rack_goods", (0.55, 0.42, 0.28), 0.85, noise=0.15)
    for i, (lo, hi) in enumerate(spec["solids"]):
        n = max(2, int(round((hi[0] - lo[0]) / 2.0)) + 1)
        for j in range(n):
            x = lo[0] + j * (hi[0] - lo[0]) / (n - 1)
            for y in (lo[1], hi[1]):
                box(f"rack{i}_up{j}_{y}", (x - 0.05, y - 0.05, 0), (x + 0.05, y + 0.05, hi[2]), blue, None, "rack")
        for z in (0.05, 1.0, 2.0, hi[2] - 0.05):
            for y in (lo[1], hi[1]):
                box(f"rack{i}_beam{z}_{y}", (lo[0], y - 0.05, z - 0.05), (hi[0], y + 0.05, z + 0.05), orange, None, "rack")
            box(f"rack{i}_deck{z}", (lo[0], lo[1], z + 0.05), (hi[0], hi[1], z + 0.07), orange, None, "rack")
        for z0 in (0.12, 1.07, 2.07):
            for j in range(n - 1):
                x0 = lo[0] + j * (hi[0] - lo[0]) / (n - 1) + 0.12
                x1 = x0 + (hi[0] - lo[0]) / (n - 1) - 0.24
                box(f"rack{i}_goods{z0}_{j}", (x0, lo[1] + 0.08, z0), (x1, hi[1] - 0.08, z0 + 0.80), card, None, "rack")


def build_floor_and_lights():
    concrete = material("concrete", (0.42, 0.42, 0.40), 0.85, noise=0.25)
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "floor"
    floor.data.materials.append(concrete)
    paint = material("floor_paint", (0.90, 0.75, 0.05), 0.6)
    for y in (-2.6, 1.8):
        box(f"floor_line_{y}", (-30, y - 0.05, 0.0), (30, y + 0.05, 0.003), paint)
    world = bpy.data.worlds.new("rq1_world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.25, 0.26, 0.28, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    bpy.context.scene.world = world
    for i, (x, y) in enumerate(((-8, -6), (-8, 6), (8, -6), (8, 6), (0, 0))):
        data = bpy.data.lights.new(f"area{i}", "AREA")
        data.energy, data.size = 1200.0, 3.0
        o = bpy.data.objects.new(f"area{i}", data)
        o.location = (x, y, 9.0)
        bpy.context.scene.collection.objects.link(o)


def build_camera(name, cal, scale):
    k = cal["intrinsics_K"]
    r = Matrix([cal["R_cam_from_world"][0:3], cal["R_cam_from_world"][3:6], cal["R_cam_from_world"][6:9]])
    t = Vector(cal["t_cam_from_world_m"])
    centre = -(r.transposed() @ t)
    # OpenCV camera axes (x right, y down, z forward) to Blender camera axes (x right, y up, looking along -z)
    world_from_blcam = r.transposed() @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))
    data = bpy.data.cameras.new(name)
    data.sensor_fit, data.sensor_width = "HORIZONTAL", 36.0
    data.lens = k[0] * 36.0 / cal["width"]
    data.shift_x = -(k[2] - cal["width"] / 2) / cal["width"]
    data.shift_y = (k[5] - cal["height"] / 2) / cal["width"]
    data.clip_start, data.clip_end = 0.05, 200.0
    o = bpy.data.objects.new(name, data)
    o.matrix_world = Matrix.Translation(centre) @ world_from_blcam.to_4x4()
    bpy.context.scene.collection.objects.link(o)
    return o


# ------------------------------------------------------------------------------------------------ animation

def animate(spec, fork, carriage, person, legs):
    for k in range(spec["n_frames"]):
        f = k + 1
        x, y, yaw = spec["forklift"][k]
        fork.location, fork.rotation_euler = (x, y, 0.0), (0, 0, yaw)
        fork.keyframe_insert("location", frame=f)
        fork.keyframe_insert("rotation_euler", frame=f)
        h = 0.10 if spec["load_underside_m"] is None else spec["load_underside_m"][k]
        carriage.location = (0, 0, h)
        carriage.keyframe_insert("location", frame=f)
        px, py = spec["person"][k]
        person.location, person.rotation_euler = (px, py, 0.0), (0, 0, spec["person_yaw"])
        person.keyframe_insert("location", frame=f)
        person.keyframe_insert("rotation_euler", frame=f)
        walked = math.hypot(px - spec["person"][0][0], py - spec["person"][0][1])
        swing = math.radians(SWING_DEG) * math.sin(2 * math.pi * walked / STRIDE_M)
        for side, sign in (("l", 1), ("r", -1)):
            legs[side].rotation_euler = (0, sign * swing, 0)
            legs[side].keyframe_insert("rotation_euler", frame=f)
    for o in bpy.data.objects:
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


# ------------------------------------------------------------------------------------------------ render settings

def configure(engine, samples, spec, scale):
    sc = bpy.context.scene
    sc.render.engine = ENGINES[engine]
    sc.render.resolution_x, sc.render.resolution_y = spec["width"], spec["height"]
    sc.render.resolution_percentage = scale
    sc.render.fps = spec["fps"]
    sc.frame_start, sc.frame_end = 1, spec["n_frames"]
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.compression = 15
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.film_transparent = False
    sc.render.dither_intensity = 0.0
    sc.cycles.seed = 0  # fixed sampling pattern: identical inputs give identical pixels
    if engine == "CYCLES":
        sc.cycles.device = "CPU"
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 4
        sc.render.use_persistent_data = True
    elif engine == "EEVEE":
        sc.eevee.taa_render_samples = samples
    else:
        sc.display.shading.light = "STUDIO"
        sc.display.shading.color_type = "MATERIAL"
        sc.display.render_aa = "8"


def configure_masks():
    """Instance masks with Cycles (the GPU engines crash on this Mac's Intel HD 6000 with Blender 4.5): every mesh gets
    a flat emission colour per class, one sample, a near-zero pixel filter and the Standard transform, so each pixel
    takes one of the MASK_IDS colours (0 or 1 per channel) or black."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 1
    sc.cycles.use_denoising = False
    sc.cycles.filter_width = 0.01
    sc.cycles.max_bounces = 0
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
    mats = {}
    for cls, rgb in list(MASK_IDS.items()) + [(None, (0.0, 0.0, 0.0))]:
        m = bpy.data.materials.new(f"mask_{cls}")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        em, outp = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
        em.inputs["Color"].default_value = (*rgb, 1.0)
        em.inputs["Strength"].default_value = 1.0
        nt.links.new(em.outputs["Emission"], outp.inputs["Surface"])
        mats[cls] = m
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(mats.get(o.get("rq1_class"), mats[None]))
        elif o.type == "LIGHT":
            o.hide_render = True


# ------------------------------------------------------------------------------------------------ reference export

LANDMARKS = ("foot_l", "foot_r", "wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr", "load_fl", "load_fr", "load_rl", "load_rr")
OWNER = {"foot": "person", "whee": "forklift", "load": "load"}


def line_of_sight(scene, depsgraph, cam_pos, point, owner_cls, tol=0.08):
    """(clear, self_occluded) for the segment camera -> landmark. `clear`: no other asset is hit before the landmark
    (hits on the landmark's own asset are skipped). `self_occluded`: the landmark's own asset hides the exact point
    (e.g. the tyre over its floor contact, the boot over the foot contact)."""
    d = point - cam_pos
    dist, u = d.length, d.normalized()
    origin, travelled, self_occ = cam_pos.copy(), 0.0, False
    for _ in range(32):
        hit, loc, _, _, obj, _ = scene.ray_cast(depsgraph, origin, u, distance=dist - travelled + 0.5)
        if not hit:
            return True, self_occ
        s = (loc - cam_pos).length
        if s >= dist - tol:
            return True, self_occ
        if obj.get("rq1_class") != owner_cls:
            return False, self_occ
        self_occ = True
        travelled, origin = s + 1e-3, loc + u * 1e-3
    return False, self_occ


def export_reference(spec, cams, frames, out):
    sc = bpy.context.scene
    rows = []
    for k in frames:
        sc.frame_set(k + 1)
        dg = bpy.context.evaluated_depsgraph_get()
        for view, cam in cams.items():
            cpos = cam.matrix_world.translation.copy()
            for n in LANDMARKS:
                o = bpy.data.objects.get(n)
                if o is None:
                    continue
                w = o.matrix_world.translation.copy()
                ndc = world_to_camera_view(sc, cam, w)
                u, v = ndc.x * spec["width"], (1.0 - ndc.y) * spec["height"]
                inside = ndc.z > 0 and 0 <= u < spec["width"] and 0 <= v < spec["height"]
                clear, self_occ = line_of_sight(sc, dg, cpos, w, OWNER[n[:4]]) if inside else (False, False)
                rows.append({"frame": k, "view": view, "landmark": n, "world": [round(a, 6) for a in w],
                             "pixel_blender": [round(u, 4), round(v, 4)], "in_image": bool(inside),
                             "clear_of_other_assets": bool(clear), "self_occluded": bool(self_occ)})
    (out / "reference").mkdir(parents=True, exist_ok=True)
    (out / "reference/landmarks.json").write_text(json.dumps({"frames": list(frames), "rows": rows}, indent=0))
    return len(rows)


# ------------------------------------------------------------------------------------------------ main

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    a = args()
    spec = json.loads(Path(a.spec).read_text())
    out = Path(a.out)
    frames = list(range(spec["n_frames"])) if a.frames == "all" else [int(v) for v in a.frames.split(",")]
    views = a.views.split(",")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t0 = time.perf_counter()
    build_floor_and_lights()
    build_racks(spec)
    fork, carriage = build_forklift(spec)
    person, legs = build_person()
    cams = {v: build_camera(f"cam_{v}", spec["cameras"][v], a.scale) for v in views}
    animate(spec, fork, carriage, person, legs)
    configure(a.engine, a.samples, spec, a.scale)
    build_s = time.perf_counter() - t0
    sc = bpy.context.scene
    times = {}
    for v in views:
        sc.camera = cams[v]
        d = out / "inference" / v
        d.mkdir(parents=True, exist_ok=True)
        for k in frames:
            sc.frame_set(k + 1)
            sc.render.filepath = str(d / f"frame_{k:04d}.png")
            t1 = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            times[f"{v}/{k}"] = round(time.perf_counter() - t1, 3)
    calib = {"fps": spec["fps"], "t_s": {str(k): spec["t_s"][k] for k in frames}, "cameras": {v: spec["cameras"][v] for v in views},
             "resolution_percentage": a.scale}
    (out / "inference/calibration.json").write_text(json.dumps(calib, sort_keys=True, indent=1))
    n_ref = export_reference(spec, cams, frames, out) if a.reference else 0
    mask_times = {}
    if a.masks:
        configure_masks()
        for v in views:
            sc.camera = cams[v]
            d = out / "reference/masks" / v
            d.mkdir(parents=True, exist_ok=True)
            for k in frames:
                sc.frame_set(k + 1)
                sc.render.filepath = str(d / f"frame_{k:04d}.png")
                t1 = time.perf_counter()
                bpy.ops.render.render(write_still=True)
                mask_times[f"{v}/{k}"] = round(time.perf_counter() - t1, 3)
    prov = {"blender_version": bpy.app.version_string, "build_hash": bpy.app.build_hash.decode() if isinstance(bpy.app.build_hash, bytes) else bpy.app.build_hash,
            "engine": a.engine, "samples": a.samples, "resolution_percentage": a.scale, "frames": frames, "views": views,
            "spec_sha256": digest(a.spec), "script_sha256": digest(__file__), "build_s": round(build_s, 3),
            "render_s": times, "mask_render_s": mask_times, "reference_rows": n_ref,
            "assets": "procedural geometry and materials authored in blender_build.py; no external assets",
            "mask_ids": MASK_IDS}
    (out / "provenance").mkdir(parents=True, exist_ok=True)
    (out / f"provenance/render_{a.engine.lower()}.json").write_text(json.dumps(prov, sort_keys=True, indent=1))
    print("RQ1_RENDER_DONE", json.dumps({"engine": a.engine, "mean_s": round(sum(times.values()) / max(1, len(times)), 3)}))


main()
if not bpy.app.background:  # windowed run (GPU engines on this Mac): close when done
    bpy.ops.wm.quit_blender()
