"""Blender stage importer: OBJ (Meshport export) or our bbmodel, plus a recording.

Recording JSON (from factory_recording) drives the entities' positions; the mesh
carries the look. Never renders — geometry, camera and playback keyframes only.

    blender -b --factory-startup --python factory/blender/import_stage.py -- \
        --mesh stage.obj --recording recording.json --out build/stages
"""

import argparse
import json
import os
import sys

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

DEFAULT_HZ = 20


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--mesh")
    p.add_argument("--bbmodel")
    p.add_argument("--recording")
    p.add_argument("--out", required=True)
    return p.parse_args(argv)


def import_mesh(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif ext in {".gltf", ".glb"}:
        bpy.ops.import_scene.gltf(filepath=path)
    else:
        raise ValueError(f"صيغة غير مدعومة: {ext}")


def load_recording(path):
    with open(path, encoding="utf-8") as fh:
        payload = json.load(fh)
    frames = payload.get("frames")
    if not isinstance(frames, list) or not frames:
        raise ValueError("التسجيل بلا إطارات")
    hz = float(payload.get("hz") or DEFAULT_HZ)
    if hz <= 0:
        raise ValueError("تردد غير صالح")
    return frames, hz


def build_entities(frames, hz):
    """One empty per tracked entity, with location keyframes at recording times."""
    names = set()
    for frame in frames:
        for name in (frame.get("entities") or {}):
            names.add(name)
    roots = {}
    for name in sorted(names):
        root = bpy.data.objects.new(f"stage_{name}", None)
        bpy.context.scene.collection.objects.link(root)
        roots[name] = root
    for frame in frames:
        time = float(frame.get("t", 0.0))
        for name, state in (frame.get("entities") or {}).items():
            root = roots[name]
            pos = state.get("pos") or {}
            root.location = (pos.get("x", 0.0), pos.get("y", 0.0), pos.get("z", 0.0))
            root.keyframe_insert("location", frame=int(round(time * hz)))
    return roots


def main():
    args = parse_args()
    if not args.recording:
        raise ValueError("لا يوجد ملف تسجيل؛ مرّر --recording")
    bpy.ops.wm.read_factory_settings(use_empty=True)

    if args.mesh:
        import_mesh(args.mesh)

    frames, hz = load_recording(args.recording)
    build_entities(frames, hz)

    scene = bpy.context.scene
    scene.render.fps = int(hz)
    scene.frame_end = int(frames[-1].get("t", 0.0) * hz)

    os.makedirs(args.out, exist_ok=True)
    out = os.path.join(args.out, "stage.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print(f"STAGE_OK {out} frames={scene.frame_end} fps={scene.render.fps} entities={len(frames[-1].get('entities', {}))}")


if __name__ == "__main__":
    main()
