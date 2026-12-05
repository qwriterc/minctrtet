"""Mouth shapes with Rhubarb Lip Sync (MIT, command line, JSON output).

A wav in, a list of (start, end, shape) out. The mapping keeps six shapes so any
voxel face rig can drive them directly.
"""

import json
import os
import shutil
import subprocess

SHAPES = {
    "A": "mouth_closed_m",
    "B": "mouth_closed_m",
    "C": "mouth_open_small",
    "D": "mouth_open_wide",
    "E": "mouth_open_round",
    "F": "mouth_open_wide",
    "G": "mouth_closed_f",
    "H": "mouth_open_round",
    "X": "mouth_closed_idle",
}

DEFAULT_BIN = "rhubarb"


def find_binary(path=None):
    candidate = path or os.environ.get("RHUBARB", DEFAULT_BIN)
    return candidate if shutil.which(candidate) or os.path.exists(candidate) else None


def parse_cues(payload):
    """Validate and normalise Rhubarb's JSON into sorted (start, end, shape) rows."""
    cues = payload.get("mouthCues")
    if not isinstance(cues, list) or not cues:
        raise ValueError("لا توجد mouthCues في مخرج Rhubarb")
    rows = []
    previous_end = -1.0
    for cue in cues:
        value = str(cue.get("value", "X")).upper()
        if value not in SHAPES:
            value = "X"
        start, end = float(cue["start"]), float(cue["end"])
        if end <= start:
            raise ValueError(f"مدى زمني غير صالح: {start}–{end}")
        if start < previous_end - 1e-6:
            raise ValueError("الحركات غير مرتبة زمنيًا")
        previous_end = end
        rows.append({"start": round(start, 3), "end": round(end, 3), "shape": SHAPES[value]})
    return rows


def run(audio_path, dialog_path, out_path=None, binary=None, recognizer="phonetic"):
    """Run Rhubarb and return the parsed cues.

    ``phonetic`` is the default because pocketSphinx only recognises English
    dialog, and every line this factory writes is Arabic.
    """
    exe = find_binary(binary)
    if exe is None:
        raise FileNotFoundError("لم أجد rhubarb؛ حمّله من صفحة إصدارات المشروع أو اضبط RHUBARB")
    out_path = out_path or os.path.splitext(audio_path)[0] + ".mouth.json"
    cmd = [exe, "-f", "json", "-o", out_path, "-r", recognizer]
    if dialog_path:
        cmd += ["-d", dialog_path]
    cmd.append(audio_path)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Rhubarb فشل: {proc.stderr.strip()[:400]}")
    with open(out_path, encoding="utf-8") as fh:
        return parse_cues(json.load(fh))
