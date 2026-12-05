"""Template immutability: the structure is locked by fingerprints, not by trust."""

import hashlib
import json
import os

LOCK_NAME = "checksums.json"


def _paths(template_dir):
    for name in sorted(os.listdir(template_dir)):
        if name.endswith(".json") and name != LOCK_NAME:
            yield name, os.path.join(template_dir, name)


def digest(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def lock(template_dir):
    data = {name: digest(path) for name, path in _paths(template_dir)}
    with open(os.path.join(template_dir, LOCK_NAME), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.write("\n")
    return data


def verify(template_dir, report):
    lock_path = os.path.join(template_dir, LOCK_NAME)
    if not os.path.exists(lock_path):
        report.error("E-CONTRACT-01", "ملف بصمات القالب غير موجود",
                     "شغّل: python3 -m factory.cli lock")
        return
    with open(lock_path, encoding="utf-8") as fh:
        expected = json.load(fh)
    for name, path in _paths(template_dir):
        if name not in expected:
            report.error("E-CONTRACT-02", f"ملف غير مُقفل في القالب: {name}", "أعد توليد البصمات بعد المراجعة")
            continue
        if digest(path) != expected[name]:
            report.error("E-CONTRACT-03", f"القالب تغيّر: {name}", "أعد الملف إلى حالته أو أعد توليد البصمات بوعي")
    for name in expected:
        if name not in dict(_paths(template_dir)):
            report.error("E-CONTRACT-04", f"ملف قالب محذوف: {name}", "أعده")
