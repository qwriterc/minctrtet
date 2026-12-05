"""Brand gate: no game names anywhere a viewer can read them.

Normalisation strips spaces, punctuation, digits-as-letters and doubled letters so
"m i n e - c r a f t", "M1NECRAFT" and "Mineecraft" all match.
"""

import re
import unicodedata

FORBIDDEN = (
    "minecraft", "mine craft", "minecraf", "mojang", "creeper", "enderman",
    "endermen", "herbrine", "herobrine", "steve", "netherite", "redstone",
    "command block", "blockbench", "mcprep", "optifine", "bedrock edition",
)

LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})

SURFACES = ("title", "description")


def normalise(text):
    text = unicodedata.normalize("NFKC", str(text)).lower().translate(LEET)
    text = re.sub(r"[\s\-_.·,'’\"!?()\[\]{}/\\|+*#~^&%]", "", text)
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    return text


def scan(value):
    """Return the list of forbidden words found in any surface of a value."""
    flat = normalise(value)
    return [w for w in FORBIDDEN if normalise(w) and normalise(w) in flat]


def check(project, report, extra_surfaces=()):
    surfaces = []
    for key in SURFACES:
        if project.get(key):
            surfaces.append((key, project[key]))
    for c in project.get("characters", []):
        surfaces.append((f"characters[{c.get('id')}].name", c.get("name", "")))
    for ln in project.get("lines", []):
        surfaces.append((f"lines[{ln.get('id')}]", ln.get("text", "")))
    for name, value in list(extra_surfaces):
        surfaces.append((name, value))

    for name, value in surfaces:
        hits = scan(value)
        if hits:
            report.error("E-BRAND-01", f"كلمة محظورة في {name}: {', '.join(sorted(set(hits)))}",
                         "أعد صياغة النص؛ لا تُذكر هذه الأسماء في أي نص منشور")
