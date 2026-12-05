"""Structural checks for project.json, without third-party dependencies."""

REQUIRED = ("id", "title", "script", "world", "characters", "shots", "lines")
WORLD_PRESETS = {"meadow", "harbor", "desert", "snowfield", "canyon"}
CAMERA_MODES = {"static", "push_in", "orbit"}
FACING = {"north", "south", "east", "west"}
MAX_CHARACTERS = 8
MAX_LINES = 300


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _vec(v, n):
    return isinstance(v, list) and len(v) == n and all(_is_num(x) for x in v)


def check(project, report):
    for key in REQUIRED:
        if key not in project:
            report.error("E-SCHEMA-01", f"الحقل المطلوب غائب: {key}", "أضف الحقل كما في template/scene.template.json")

    if not isinstance(project.get("title", ""), str) or len(project.get("title", "")) < 3:
        report.error("E-SCHEMA-02", "العنوان فارغ أو أقصر من 3 أحرف", "اكتب عنوانًا حقيقيًا للفيديو")

    script = project.get("script") or {}
    if not isinstance(script.get("sha256", ""), str) or len(script.get("sha256", "")) != 64:
        report.error("E-SCHEMA-03", "بصمة السكريبت غير صحيحة", "شغّل: python3 -m factory.cli hash scripts/<id>/script.txt")

    world = project.get("world") or {}
    if world.get("preset") not in WORLD_PRESETS:
        report.error("E-SCHEMA-04", f"عالم غير معروف: {world.get('preset')!r}",
                     "اختر واحدًا من: " + ", ".join(sorted(WORLD_PRESETS)))
    if not _vec(world.get("size"), 3):
        report.error("E-SCHEMA-05", "حجم العالم يجب أن يكون ثلاثة أرقام", "مثال: [24, 8, 24]")

    chars = project.get("characters")
    if not isinstance(chars, list) or not chars:
        report.error("E-SCHEMA-06", "لا توجد شخصيات", "أضف شخصية واحدة على الأقل")
        chars = []
    if len(chars) > MAX_CHARACTERS:
        report.error("E-SCHEMA-07", f"عدد الشخصيات {len(chars)} يتجاوز {MAX_CHARACTERS}",
                     "قلّل الشخصيات؛ أكثر من ذلك لا يميّزه المشاهد")
    seen = set()
    for c in chars:
        cid = c.get("id", "?")
        if cid in seen:
            report.error("E-SCHEMA-08", f"معرّف شخصية مكرر: {cid}", "اجعل كل معرّف فريدًا")
        seen.add(cid)
        if not _vec(c.get("position"), 2):
            report.error("E-SCHEMA-09", f"موضع الشخصية {cid} يجب أن يكون رقمين", "مثال: [-3.0, -2.0]")
        pal = c.get("palette") or []
        if not isinstance(pal, list) or len(pal) < 2 or not all(
                isinstance(p, str) and len(p) == 7 and p.startswith("#") for p in pal):
            report.error("E-SCHEMA-10", f"لوحة ألوان {cid} غير صحيحة", "ألوان بصيغة #RRGGBB، اثنان على الأقل")
        h = c.get("height")
        if not _is_num(h) or not 1.0 <= float(h) <= 4.0:
            report.error("E-SCHEMA-11", f"طول {cid} خارج 1.0–4.0", "اختر طولًا واقعيًا")
        if c.get("facing") and c["facing"] not in FACING:
            report.error("E-SCHEMA-12", f"اتجاه غير معروف لـ{cid}", "north أو south أو east أو west")

    shots = project.get("shots") or []
    for s in shots:
        cam = s.get("camera") or {}
        if cam.get("mode") not in CAMERA_MODES:
            report.error("E-SCHEMA-13", f"نمط كاميرا غير معروف في {s.get('id')}", "static أو push_in أو orbit")
        if not _vec(cam.get("pos"), 3) or not _vec(cam.get("look_at"), 3):
            report.error("E-SCHEMA-14", f"كاميرا {s.get('id')} ناقصة الإحداثيات", "pos وlook_at ثلاثة أرقام")
        fov = cam.get("fov")
        if not _is_num(fov) or not 20 <= float(fov) <= 90:
            report.error("E-SCHEMA-15", f"زاوية {s.get('id')} خارج 20–90", "اختر زاوية معقولة")

    lines = project.get("lines") or []
    if len(lines) > MAX_LINES:
        report.error("E-SCHEMA-16", f"عدد الأسطر {len(lines)} يتجاوز {MAX_LINES}", "اختصِر السكريبت")
    for ln in lines:
        if ln.get("character") not in seen:
            report.error("E-SCHEMA-17", f"السطر {ln.get('id')} ينسب إلى شخصية غير موجودة: {ln.get('character')}",
                         "استخدم معرّفًا من قائمة الشخصيات")
        text = ln.get("text", "")
        if not isinstance(text, str) or not text.strip():
            report.error("E-SCHEMA-18", f"السطر {ln.get('id')} فارغ", "اكتب نصّه")
        elif len(text) > 300:
            report.error("E-SCHEMA-19", f"السطر {ln.get('id')} أطول من 300 حرف", "قسّمه إلى سطرين")
