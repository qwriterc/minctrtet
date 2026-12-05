"""Write a .bbmodel document that Blockbench exports to glTF and OBJ.

Format 4.9 keys only; every element is an axis-aligned box with a flat colour.
Each palette colour becomes a tiny solid PNG carried inside the document and
every face points at it: without a face texture Blockbench drops the geometry
from its exports, so the colours have to live in the file.
"""

import base64
import json
import struct
import uuid
import zlib


def _uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"voxel:{name}"))


def _png(hex_colour, size=16):
    rgb = tuple(int(hex_colour.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    raw = b"".join(b"\x00" + bytes(rgb) * size for _ in range(size))

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(png).decode("ascii")


def _faces(texture_index):
    return {side: {"uv": [0, 0, 4, 4], "texture": texture_index}
            for side in ("north", "east", "south", "west", "up", "down")}


def character_to_bbmodel(name, parts, palette, model_id=None):
    textures = [
        {
            "name": f"colour_{i}",
            "id": str(i),
            "uuid": _uid(f"tex:{model_id or name}:{i}"),
            "source": _png(colour),
            "width": 16,
            "height": 16,
            "uv_width": 16,
            "uv_height": 16,
            "particle": False,
            "render_mode": "default",
            "visible": True,
            "mode": "bitmap",
        }
        for i, colour in enumerate(palette)
    ]

    elements, outliner = [], []
    for part in parts:
        uid = _uid(part["name"])
        index = int(part.get("color", 0)) % max(len(palette), 1)
        elements.append({
            "name": part["name"],
            "box_uv": False,
            "rescale": False,
            "locked": False,
            "light_emission": 0,
            "render_order": "default",
            "allow_mirror_modeling": True,
            "from": list(part["from"]),
            "to": list(part["to"]),
            "autouv": 0,
            "color": index,
            "origin": list(part["from"]),
            "faces": _faces(index),
            "uuid": uid,
        })
        outliner.append({"name": part["name"], "origin": list(part["from"]), "uuid": uid})

    return {
        "meta": {"format_version": "4.9", "model_format": "free", "box_uv": False},
        "name": name,
        "model_identifier": model_id or name,
        "visible_box": [1, 1, 0],
        "variable_placeholders": "",
        "multi_file_ruleset": "",
        "variable_placeholder_buttons": [],
        "timeline_setups": [],
        "unhandled_root_fields": {},
        "resolution": {"width": 16, "height": 16},
        "elements": elements,
        "groups": [],
        "outliner": outliner,
        "textures": textures,
    }


def write_bbmodel(path, name, parts, palette, model_id=None):
    doc = character_to_bbmodel(name, parts, palette, model_id)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent="\t")
    return doc
