"""Factory command line: hash | lock | validate | model | scene | plan."""

import argparse
import json
import os
import subprocess
import sys

from factory import contract, validate as V
from factory.voxel.bbmodel import write_bbmodel
from factory.voxel.spec import build_character


def cmd_hash(args):
    print(V.sha256_file(args.path))
    return 0


def cmd_lock(args):
    data = contract.lock(V.TEMPLATE_DIR)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


def cmd_validate(args):
    report, project = V.validate(args.project)
    print(report.render())
    if not report.ok:
        return 1
    print(f"سليم: {project['id']} — {len(project['characters'])} شخصية، {len(project['lines'])} سطر")
    return 0


def cmd_model(args):
    report, project = V.validate(args.project)
    if not report.ok:
        print(report.render())
        return 1
    os.makedirs(args.out, exist_ok=True)
    written = []
    for character in project["characters"]:
        parts, palette = build_character(character)
        path = os.path.join(args.out, f"{character['id']}.bbmodel")
        write_bbmodel(path, character["name"], parts, palette, character["id"])
        written.append(path)
    print("\n".join(written))
    return 0


def cmd_scene(args):
    report, project = V.validate(args.project)
    if not report.ok:
        print(report.render())
        return 1
    blender = os.environ.get("BLENDER", "blender")
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender", "build_scene.py")
    os.makedirs(args.out, exist_ok=True)
    cmd = [blender, "-b", "--factory-startup", "--python", script, "--",
           "--project", os.path.abspath(args.project), "--out", os.path.abspath(args.out),
           "--device", os.environ.get("RENDER_DEVICE", "gpu")]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    tail = "\n".join(line for line in proc.stdout.splitlines()
                     if line.startswith(("SCENE_", "CHAR", "SHOT", "MCPREP")))
    if proc.returncode != 0 or "SCENE_OK" not in proc.stdout:
        print(proc.stderr[-2000:])
        print(tail)
        print("فشل بناء المشهد. تحقق من متغير BLENDER.")
        return 1
    print(tail)
    return 0


def cmd_plan(args):
    report, project = V.validate(args.project)
    print(report.render())
    if not report.ok:
        return 1
    total = max(s["end"] for s in project["shots"])
    print(f"المدة الكلية: {total:.1f} ثانية")
    print(f"الشخصيات: {', '.join(c['id'] for c in project['characters'])}")
    print(f"المشاهد: {', '.join(s['id'] for s in project['shots'])}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="factory", description="مصنع قوالب الفيديو")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("hash", help="بصمة نص السكريبت المطبّع")
    p.add_argument("path")
    p.set_defaults(func=cmd_hash)

    p = sub.add_parser("lock", help="توليد بصمات القالب")
    p.set_defaults(func=cmd_lock)

    p = sub.add_parser("validate", help="تشغيل كل البوابات على مشروع")
    p.add_argument("project")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("model", help="توليد ملفات bbmodel للشخصيات")
    p.add_argument("project")
    p.add_argument("--out", default="build/models")
    p.set_defaults(func=cmd_model)

    p = sub.add_parser("scene", help="بناء مشهد Blender بلا رندر")
    p.add_argument("project")
    p.add_argument("--out", default="build/scenes")
    p.set_defaults(func=cmd_scene)

    p = sub.add_parser("plan", help="ملخص المشروع بعد الفحص")
    p.add_argument("project")
    p.set_defaults(func=cmd_plan)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
