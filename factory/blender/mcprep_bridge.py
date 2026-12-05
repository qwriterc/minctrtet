"""MCprep inside Blender, headless. Runs under `blender -b --python`.

Enable it with the operator, not addon_utils.enable(): the addon reads its
preferences during registration and they do not exist yet on a fresh profile,
which raises AttributeError: 'NoneType' object has no attribute 'mob_path'.

The asset pack (MCprep_resources) is deleted in vendor/, so game-derived skies,
mobs and rigs are unavailable by design. What remains is material tooling.
"""

import bpy


def enable(module="MCprep_addon"):
    """Enable MCprep without a UI. Returns True when registration completed."""
    import addon_utils

    bpy.ops.preferences.addon_enable(module=module)
    return addon_utils.check(module)[1]


def material_names(objects):
    seen = []
    for ob in objects:
        for slot in ob.material_slots:
            if slot.material and slot.material.name not in seen:
                seen.append(slot.material.name)
    return seen


def combine_materials(selection_only=True, combine_images=True):
    """Merge duplicate materials on the selection.

    Built around texture-bearing game materials, so on our generated flat
    materials it may report FINISHED without merging anything; treat the result
    as advisory and compare material counts before and after.
    """
    before = material_names(bpy.context.selected_objects)
    try:
        result = bpy.ops.mcprep.combine_materials(
            selection_only=selection_only, combine_images=combine_images)
    except RuntimeError as exc:
        return {"ok": False, "error": str(exc)[:300], "before": before, "after": before}
    after = material_names(bpy.context.selected_objects)
    return {"ok": True, "result": sorted(result), "before": before, "after": after}


def report(assets_dir=None):
    """State of the addon, including whether the game asset pack is present."""
    import os

    if assets_dir is None:
        here = os.path.dirname(os.path.abspath(__file__))
        assets_dir = os.path.join(
            here, "..", "..", "vendor", "gpl-mcprep", "src", "MCprep_addon", "MCprep_resources")
    return {
        "enabled": "MCprep_addon" in bpy.context.preferences.addons.keys(),
        "operators": len([o for o in dir(bpy.ops.mcprep) if not o.startswith("_")]),
        "assets_present": os.path.isdir(assets_dir),
    }
