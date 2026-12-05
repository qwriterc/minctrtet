"""Render a saved scene on the GPU, inside the same Blender process.

Device preferences are NOT stored in .blend: they belong to the user settings,
so `blender -b scene.blend -a` starts a process where no CUDA/OptiX device is
enabled and Cycles silently renders on the CPU. This script enables the device
first and refuses to render when none is found.

    blender -b build/scenes/demo.blend -P factory/blender/render_scene.py -- \
        --out /content/out --allow-cpu
"""

import argparse
import os
import sys

import bpy


def parse_args(argv=None):
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--allow-cpu", action="store_true", help="render on CPU when no GPU is found")
    p.add_argument("--denoise", choices=["auto", "off"], default="auto")
    p.add_argument("--frames", help="نطاق A-B لإطار تجربة أو مقطع قصير بدل المشهد كله")
    return p.parse_args(argv)


def enable_gpu(scene):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
        except TypeError:
            continue
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type in {"CUDA", "OPTIX"}]
        if gpus:
            for device in prefs.devices:
                device.use = device.type in {"CUDA", "OPTIX"}
            scene.cycles.device = "GPU"
            return backend, [g.name for g in gpus]
    scene.cycles.device = "CPU"
    return None, []


def main():
    args = parse_args()
    scene = bpy.context.scene
    backend, names = enable_gpu(scene)
    print(f"RENDER_DEVICE {backend or 'CPU'} devices={names}")

    if backend is None and not args.allow_cpu:
        print("RENDER_ABORT لا يوجد جهاز CUDA/OptiX. الرندر على المعالج سيستغرق ساعات؛ "
              "أضف --allow-cpu إن كانت هذه مسودة.", file=sys.stderr)
        sys.exit(2)

    # مزيل ضجيج OptiX يفشل على T4 في كولاب (Failed to create OptiX denoiser)،
    # وOpenImageDenoise يعمل على المعالج مع أي كرت.
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if args.denoise == "off":
        scene.cycles.use_denoising = False

    os.makedirs(args.out, exist_ok=True)
    if args.frames:
        first, _, last = args.frames.partition("-")
        scene.frame_start = int(first)
        scene.frame_end = int(last or first)
    scene.render.filepath = os.path.join(args.out, "frame_")
    scene.render.image_settings.file_format = "PNG"
    print(f"RENDER_START frames={scene.frame_start}-{scene.frame_end} "
          f"samples={scene.cycles.samples} device={scene.cycles.device}")

    try:
        bpy.ops.render.render(animation=True)
    except RuntimeError as exc:
        print(f"RENDER_RETRY denoise=off reason={exc}")
        scene.cycles.use_denoising = False
        bpy.ops.render.render(animation=True)
    print(f"RENDER_DONE {scene.render.filepath}")


if __name__ == "__main__":
    main()
