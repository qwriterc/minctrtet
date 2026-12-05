"""Placement gate: characters inside the world, apart, and framed by a camera."""

import math

MIN_GAP = 1.0


def check(project, report, tokens=None):
    size = (project.get("world") or {}).get("size") or [24, 8, 24]
    half_x, half_z = size[0] / 2.0, size[2] / 2.0
    chars = project.get("characters") or []
    gap = MIN_GAP
    if tokens:
        gap = float((tokens.get("characters") or {}).get("min_gap", MIN_GAP))

    for c in chars:
        x, z = c["position"]
        if abs(x) > half_x or abs(z) > half_z:
            report.error("E-SPACE-01", f"الشخصية {c['id']} خارج حدود العالم ({x}, {z})",
                         f"أبقِ الموضع داخل {half_x} و{half_z}")

    for i, a in enumerate(chars):
        for b in chars[i + 1:]:
            d = math.dist(a["position"], b["position"])
            if d < gap:
                report.error("E-SPACE-02", f"{a['id']} و{b['id']} متقاربان ({d:.2f} م)",
                             f"اترك {gap} متر على الأقل بين أي شخصيتين")

    for shot in project.get("shots") or []:
        cam = shot["camera"]
        pos = cam["pos"]
        fov = math.radians(float(cam["fov"]))
        for c in chars:
            cx, _, cz = pos[0], pos[1], pos[2]
            dx, dz = c["position"][0] - cx, c["position"][1] - cz
            dist = math.hypot(dx, dz)
            if dist == 0:
                report.error("E-SPACE-03", f"الكاميرا في موضع الشخصية {c['id']}", "أبعد الكاميرا")
                continue
            ang = 2 * math.atan2(c.get("height", 2.2) * 0.5, dist)
            if ang > fov:
                report.error("E-SPACE-04",
                             f"الشخصية {c['id']} لا تدخل كادر {shot['id']} (تحتاج {math.degrees(ang):.0f}° من {math.degrees(fov):.0f}°)",
                             "أبعد الكاميرا أو ارفع الزاوية")
