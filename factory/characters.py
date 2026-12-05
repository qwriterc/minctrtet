"""Character library: original designs, loaded from characters/*.json."""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIBRARY = os.path.join(ROOT, "characters")

REQUIRED = ("id", "name", "palette", "height", "voice")


def load(character_id):
    path = os.path.join(LIBRARY, f"{character_id}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"شخصية غير موجودة في المكتبة: {character_id}")
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    missing = [k for k in REQUIRED if k not in data]
    if missing:
        raise ValueError(f"ملف الشخصية {character_id} ناقص: {', '.join(missing)}")
    return data


def available():
    if not os.path.isdir(LIBRARY):
        return []
    return sorted(os.path.splitext(n)[0] for n in os.listdir(LIBRARY) if n.endswith(".json"))
