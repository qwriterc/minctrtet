"""Write a .bbmodel document that Blockbench loads and exports to glTF.

Format 4.9 keys only; every element is an axis-aligned box with a flat colour.
The colours travel as textures in Blockbench, so each palette entry becomes a
1x1 PNG-free "colour face" described by a material name instead: we keep the
palette in element["color"] (an index) and in the project metadata, and the
Blender side reads the palette from project.json.
"""

import json
import uuid


def _uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"voxel:{name}"))


def _faces(from_, to):
    uv = [0, 0, 4, 4]
    return {side: {"uv": list(uv), "texture": None} for side in
            ("north", "east", "south", "west", "up", "down")}


def character_to_bbmodel(name, parts, palette, model_id=None):
    elements = []
    outliner = []
    for part in parts:
        uid = _uid(part["name"])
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
            "color": int(part.get("color", 0)) % max(len(palette), 1),
            "origin": list(part["from"]),
            "faces": _faces(part["from"], part["to"]),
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
        "textures": [],
        "palette": list(palette),
    }


def write_bbmodel(path, name, parts, palette, model_id=None):
    doc = character_to_bbmodel(name, parts, palette, model_id)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent="\t")
    return doc
