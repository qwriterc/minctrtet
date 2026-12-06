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
import subprocess
import sys
import time

import bpy


def parse_args(argv=None):
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--allow-cpu", action="store_true", help="render on CPU when no GPU is found")
    p.add_argument("--denoise", choices=["auto", "off"], default="auto")
    p.add_argument("--frames", help="نطاق A-B لإطار تجربة أو مقطع قصير بدل المشهد كله")
    p.add_argument("--cpu", action="store_true", help="أرندر على المعالج قصدًا، للمقارنة")
    p.add_argument("--resume", action="store_true",
                   help="تجاوز الإطارات الموجودة بدل إعادة رندرها من الصفر")
    p.add_argument("--backend", choices=["auto", "cuda", "optix"], default="auto",
                   help="auto يجرّب CUDA أولًا لأن OptiX قد يفشل على سائقات كولاب")
    p.add_argument("--engine", choices=["auto", "cycles", "eevee"], default="auto",
                   help="eevee يحتاج سياق GPU عبر EGL، وهو أسرع بكثير إن عمل")
    p.add_argument("--samples", type=int, help="عدد العيّنات؛ الافتراضي من المشهد")
    return p.parse_args(argv)


def enable_gpu(scene, order=("CUDA", "OPTIX")):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in order:
        try:
            prefs.compute_device_type = backend
        except TypeError:
            continue
        prefs.get_devices()
        if not any(d.type in {"CUDA", "OPTIX"} for d in prefs.devices):
            continue
        for device in prefs.devices:
            device.use = device.type in {"CUDA", "OPTIX"}
        enabled = sorted({d.name for d in prefs.devices if d.use})
        if enabled:
            scene.cycles.device = "GPU"
            return backend, enabled
    scene.cycles.device = "CPU"
    return None, []


def gpu_probe(scene, *_):
    if getattr(gpu_probe, "done", False):
        return
    gpu_probe.done = True
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,utilization.gpu",
                              "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        out = "unavailable"
    print(f"RENDER_GPU mem={out or 'unavailable'}")


def main():
    args = parse_args()
    scene = bpy.context.scene
    is_eevee = args.engine == "eevee" or (
        args.engine == "auto" and str(getattr(scene.render, "engine", "")).startswith("BLENDER_EEVEE"))
    if args.engine != "auto":
        scene.render.engine = "BLENDER_EEVEE_NEXT" if is_eevee else "CYCLES"
    if args.samples:
        if is_eevee:
            scene.eevee.taa_render_samples = args.samples
        else:
            scene.cycles.samples = args.samples
    if is_eevee:
        samples = getattr(getattr(scene, "eevee", None), "taa_render_samples", 0)
        print(f"RENDER_DEVICE EEVEE taa_samples={samples}")
        names = []
        backend = "EEVEE"
    else:
        order = {"auto": ("CUDA", "OPTIX"), "cuda": ("CUDA",), "optix": ("OPTIX",)}[args.backend]
        backend, names = enable_gpu(scene, order)
        if args.cpu:
            backend, names = None, []
            scene.cycles.device = "CPU"
        used = ", ".join(names) or "CPU"
        print(f"RENDER_DEVICE {backend or 'CPU'} enabled={len(names)} [{used}]")

        if backend is None and not args.allow_cpu and not args.cpu:
            print("RENDER_ABORT لا يوجد جهاز CUDA/OptiX. الرندر على المعالج سيستغرق ساعات؛ "
                  "أضف --allow-cpu إن كانت هذه مسودة.", file=sys.stderr)
            sys.exit(2)

        # مزيل ضجيج OptiX يفشل على T4 في كولاب (Failed to create OptiX denoiser)،
        # وOpenImageDenoise يعمل على المعالج مع أي كرت.
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        if args.denoise == "off":
            scene.cycles.use_denoising = False

    os.makedirs(args.out, exist_ok=True)
    if args.frames:
        first, _, last = args.frames.partition("-")
        scene.frame_start = int(first)
        scene.frame_end = int(last or first)
    scene.render.filepath = os.path.join(args.out, "frame_")
    scene.render.image_settings.file_format = "PNG"
    if args.resume:
        scene.render.use_overwrite = False
        scene.render.use_placeholder = True
    bpy.app.handlers.render_pre.append(gpu_probe)
    samples = getattr(getattr(scene, "eevee", None), "taa_render_samples", 0) if is_eevee else scene.cycles.samples
    print(f"RENDER_START frames={scene.frame_start}-{scene.frame_end} "
          f"samples={samples} device={'EEVEE' if is_eevee else scene.cycles.device}")

    started = time.time()
    before = len([n for n in os.listdir(args.out) if n.endswith(".png")])
    try:
        bpy.ops.render.render(animation=True)
    except RuntimeError as exc:
        after = len([n for n in os.listdir(args.out) if n.endswith(".png")])
        if after > before:
            print(f"RENDER_PARTIAL written={after - before} reason={exc}", file=sys.stderr)
            sys.exit(3)
        print(f"RENDER_RETRY denoise=off reason={exc}")
        if not is_eevee:
            scene.cycles.use_denoising = False
        bpy.ops.render.render(animation=True)
    total = time.time() - started
    done = scene.frame_end - scene.frame_start + 1
    print(f"RENDER_TIMING frames={done} seconds={total:.1f} per_frame={total / done:.2f}")
    print(f"RENDER_DONE {scene.render.filepath}")


if __name__ == "__main__":
    main()
