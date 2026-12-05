"""Turn a character entry from project.json into a list of voxel boxes.

Geometry only: parts, sizes, palette indices. No textures, no game data.
Coordinates are metres, Y up, matching Blender and Blockbench.
"""

PARTS = ("head", "torso", "arm_left", "arm_right", "leg_left", "leg_right")


def build_character(character):
    """Return (parts, palette) for one character dict from the scene contract."""
    palette = list(character["palette"])
    h = float(character["height"])
    width = round(h * 0.34, 3)
    depth = round(h * 0.22, 3)
    leg_h = round(h * 0.42, 3)
    torso_h = round(h * 0.32, 3)
    head_h = round(h - leg_h - torso_h, 3)
    arm_w = round(width * 0.22, 3)

    parts = []
    z0 = -depth / 2

    def box(name, x0, x1, y0, y1, z1, color):
        parts.append({
            "name": name,
            "from": [round(x0, 3), round(y0, 3), z0],
            "to": [round(x1, 3), round(y1, 3), round(z1, 3)],
            "color": color,
        })

    box("leg_left", -width * 0.45, -width * 0.05, 0.0, leg_h, depth, 1 if len(palette) > 1 else 0)
    box("leg_right", width * 0.05, width * 0.45, 0.0, leg_h, depth, 1 if len(palette) > 1 else 0)
    box("torso", -width / 2, width / 2, leg_h, leg_h + torso_h, depth, 0)
    box("arm_left", -width / 2 - arm_w, -width / 2, leg_h + torso_h * 0.15, leg_h + torso_h, depth, 0)
    box("arm_right", width / 2, width / 2 + arm_w, leg_h + torso_h * 0.15, leg_h + torso_h, depth, 0)
    box("head", -width * 0.36, width * 0.36, leg_h + torso_h, h, depth * 1.05, 0)
    return parts, palette
