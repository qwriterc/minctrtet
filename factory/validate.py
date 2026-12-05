"""Run every gate in order and return one report."""

import hashlib
import json
import os
import unicodedata

from factory import contract
from factory.errors import Report
from factory.validators import brand, license, schema, spatial, temporal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_DIR = os.path.join(ROOT, "template")


def normalise_text(text):
    text = unicodedata.normalize("NFC", text).replace("\r\n", "\n").replace("\r", "\n")
    lines = [ln.rstrip() for ln in text.split("\n")]
    return "\n".join(lines).strip("\n") + "\n"


def sha256_text(text):
    return hashlib.sha256(normalise_text(text).encode("utf-8")).hexdigest()


def sha256_file(path):
    with open(path, encoding="utf-8") as fh:
        return sha256_text(fh.read())


def load_tokens(path=None):
    path = path or os.path.join(TEMPLATE_DIR, "style.tokens.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def validate(project_path, template_dir=None, tokens=None):
    report = Report()
    template_dir = template_dir or TEMPLATE_DIR
    try:
        with open(project_path, encoding="utf-8") as fh:
            project = json.load(fh)
    except FileNotFoundError:
        report.error("E-IN-01", f"ملف المشروع غير موجود: {project_path}", "تحقق من المسار")
        return report, None
    except json.JSONDecodeError as exc:
        report.error("E-IN-02", f"JSON غير صالح: {exc.msg} (سطر {exc.lineno})", "أصلح الصياغة")
        return report, None

    contract.verify(template_dir, report)

    script = project.get("script") or {}
    script_path = os.path.join(ROOT, script.get("path", ""))
    if not script.get("path") or not os.path.exists(script_path):
        report.error("E-IN-03", f"ملف السكريبت غير موجود: {script.get('path')}", "أنشئ scripts/<id>/script.txt")
    elif sha256_file(script_path) != script.get("sha256"):
        report.error("E-IN-04", "بصمة السكريبت لا تطابق النص الحالي",
                     "شغّل: python3 -m factory.cli hash " + script.get("path", ""))

    schema.check(project, report)
    brand.check(project, report)
    spatial.check(project, report, tokens)
    temporal.check(project, report)
    license.check(project, report)
    return report, project
