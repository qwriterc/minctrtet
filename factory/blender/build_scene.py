"""Build a Blender scene from project.json. Never renders: geometry and lights only.

Run:  blender -b --factory-startup --python factory/blender/build_scene.py -- \
        --project scripts/demo/project.json --out build/scenes
"""

import argparse
import json
import os
import sys

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from factory.voxel.spec import build_character as character_parts  # noqa: E402


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--project", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--device", choices=["gpu", "cpu"], default=os.environ.get("RENDER_DEVICE", "gpu"))
    p.add_argument("--mcprep", choices=["auto", "on", "off"], default="auto",
                   help="auto: enable MCprep only when it is installed under vendor/gpl-mcprep/src")
    return p.parse_args(argv)


def configure_gpu(scene, device):
    """Cycles on the GPU. Returns (backend, gpu_count)."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    backend, count = "CPU", 0
    for candidate in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = candidate
        except TypeError:
            continue
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type in {"CUDA", "OPTIX"}]
        if gpus:
            for dev in prefs.devices:
                dev.use = dev.type in {"CUDA", "OPTIX"}
            backend, count = candidate, len(gpus)
            break
    scene.cycles.device = "GPU" if count and device == "gpu" else "CPU"
    return backend, count


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, hex_color):
    colour = hex_color.lstrip("#")
    rgb = tuple(int(colour[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.8
    return mat


def to_blender(point):
    """Project coordinates are Y-up; Blender is Z-up. (x, up, depth) -> (x, -depth, up)."""
    return (point[0], -point[2], point[1])


def add_box(name, from_, to, mat):
    a, b = to_blender(from_), to_blender(to)
    from_, to = [min(a[i], b[i]) for i in range(3)], [max(a[i], b[i]) for i in range(3)]
    dx, dy, dz = (to[i] - from_[i] for i in range(3))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(
        from_[0] + dx / 2, from_[1] + dy / 2, from_[2] + dz / 2))
    ob = bpy.context.object
    ob.name = name
    ob.scale = (dx, dy, dz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    return ob


def build_sky(tokens):
    colour = tokens.get("lighting", {}).get("world_color", "#bfd9ff").lstrip("#")
    rgb = tuple(int(colour[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*rgb, 1.0)
    bg.inputs["Strength"].default_value = 0.6
    bpy.context.scene.world = world


def build_ground(world, tokens):
    size = world["size"]
    mat = material("ground", tokens.get("lighting", {}).get("world_color", "#9fbf6a"))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    plane = bpy.context.object
    plane.name = "ground"
    plane.scale = (size[0], size[2], 1)
    bpy.ops.object.transform_apply(scale=True)
    plane.data.materials.append(mat)
    return plane


def build_character(name, character, palette_mats):
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    objs = []
    for part in character_parts(character)[0]:
        ob = add_box(f"{name}_{part['name']}", part["from"], part["to"], palette_mats[part["color"]])
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        coll.objects.link(ob)
        objs.append(ob)
    root = bpy.data.objects.new(name, None)
    coll.objects.link(root)
    for ob in objs:
        ob.parent = root
    root.location = to_blender((character["position"][0], 0.0, character["position"][1]))
    return root


def build_lights(tokens):
    light = tokens.get("lighting", {})
    bpy.ops.object.light_add(type="SUN", location=(6, -4, 10))
    sun = bpy.context.object
    sun.data.energy = float(light.get("key_energy", 3.0))
    sun.rotation_euler = (0.9, 0.0, 0.6)

    bpy.ops.object.light_add(type="AREA", location=(-8, 6, 6))
    fill = bpy.context.object
    fill.data.energy = float(light.get("fill_energy", 0.8)) * 100
    fill.data.size = 8


def build_camera(shot):
    cam = shot["camera"]
    data = bpy.data.cameras.new(f"cam_{shot['id']}")
    data.lens_unit = "FOV"
    data.sensor_fit = "VERTICAL"
    data.angle = float(cam["fov"]) * 3.14159265 / 180.0
    ob = bpy.data.objects.new(f"cam_{shot['id']}", data)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = to_blender(cam["pos"])
    target = bpy.data.objects.new(f"target_{shot['id']}", None)
    bpy.context.scene.collection.objects.link(target)
    target.location = to_blender(cam["look_at"])
    con = ob.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    return ob


def run_mcprep(mode):
    """Use MCprep's material tooling when the addon is installed; never fatal.

    The addon is a separate GPL-3 program on sys.path, not part of our package.
    Without it (or with --mcprep off) the scene is left exactly as built.
    """
    addon_dir = os.path.join(ROOT, "vendor", "gpl-mcprep", "src")
    installed = os.path.isdir(os.path.join(addon_dir, "MCprep_addon"))
    if mode == "off":
        print("MCPREP skipped mode=off")
        return
    if not installed:
        print(f"MCPREP unavailable: {addon_dir} غير موجود؛ ابنِه بـvendor/gpl-mcprep/fetch.sh")
        if mode == "on":
            raise SystemExit("طلب --mcprep on بلا إضافة مثبتة")
        return
    if addon_dir not in sys.path:
        sys.path.insert(0, addon_dir)
    from factory.blender import mcprep_bridge as M

    try:
        if not M.enable():
            print("MCPREP enable failed: الإضافة لم تُسجّل")
            return
    except Exception as exc:  # registration errors must not lose the scene
        print(f"MCPREP enable failed: {type(exc).__name__}: {exc}")
        return
    state = M.report()
    print(f"MCPREP enabled operators={state['operators']} assets_present={state['assets_present']}")
    if state["assets_present"]:
        print("MCPREP تحذير: مجلد أصول اللعبة موجود؛ هذا المستودع لا يستعمله")
    for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
        ob.select_set(True)
    try:
        merged = M.combine_materials(selection_only=True, combine_images=False)
        print(f"MCPREP combine_materials ok={merged['ok']} before={len(merged['before'])} after={len(merged['after'])}")
    except Exception as exc:
        print(f"MCPREP combine_materials failed: {type(exc).__name__}: {exc}")


def main():
    args = parse_args()
    with open(args.project, encoding="utf-8") as fh:
        project = json.load(fh)
    with open(os.path.join(ROOT, "template", "style.tokens.json"), encoding="utf-8") as fh:
        tokens = json.load(fh)

    clear_scene()
    scene = bpy.context.scene
    render = tokens.get("render", {})
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = int(render.get("width", 1920))
    scene.render.resolution_y = int(render.get("height", 1080))
    scene.render.resolution_percentage = int(render.get("resolution_percentage", 100))
    scene.render.fps = int(render.get("fps", 24))
    scene.frame_end = int(max(s["end"] for s in project["shots"]) * scene.render.fps)

    scene.cycles.samples = int(render.get("samples", 32))
    scene.cycles.use_denoising = bool(render.get("denoise", True))
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = float(render.get("adaptive_threshold", 0.05))
    scene.cycles.use_light_tree = True
    scene.cycles.max_bounces = int(render.get("max_bounces", 4))
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.sample_clamp_indirect = float(render.get("sample_clamp_indirect", 10.0))
    scene.render.image_settings.compression = 15
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 1
    scene.cycles.use_fast_gi = True
    scene.render.use_persistent_data = True
    scene.render.film_transparent = False

    backend, gpu_count = configure_gpu(scene, args.device)
    if args.device == "gpu" and not gpu_count:
        print("SCENE_GPU none — تحذير: لا يوجد GPU؛ الرندر سيكون على المعالج وبطيئًا")
    else:
        print(f"SCENE_GPU {backend} devices={gpu_count} mode={scene.cycles.device} samples={scene.cycles.samples}")

    build_sky(tokens)
    build_ground(project["world"], tokens)
    build_lights(tokens)

    for character in project["characters"]:
        mats = [material(f"{character['id']}_c{i}", c) for i, c in enumerate(character["palette"])]
        build_character(character["id"], character, mats)
        print(f"CHAR {character['id']} parts={len(character_parts(character)[0])}")

    run_mcprep(args.mcprep)

    for shot in project["shots"]:
        cam = build_camera(shot)
        if scene.camera is None:
            scene.camera = cam
        marker = scene.timeline_markers.new(shot["id"], frame=int(round(shot["start"] * scene.render.fps)))
        marker.camera = cam
        print(f"SHOT {shot['id']} {shot['start']:.1f}-{shot['end']:.1f}s fov={shot['camera']['fov']}")

    os.makedirs(args.out, exist_ok=True)
    out = os.path.join(args.out, f"{project['id']}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print(f"SCENE_OK {out} objects={len(bpy.data.objects)} frames={scene.frame_end}")


if __name__ == "__main__":
    main()
