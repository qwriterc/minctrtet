"""Licence gate: every asset carries a credit, and only shareable licences pass."""

import re

ALLOWED = {
    "cc0", "pdm", "cc-by", "cc-by-sa", "public domain", "public-domain",
    "by", "by-sa",
}
# Openverse sends the bare CC codes ("by", "by-sa", "pdm"); credits written by hand
# use the "cc-by" form. Both spellings name the same licences.
DENIED = {"cc-by-nc", "cc-by-nd", "cc-by-nc-sa", "cc-by-nc-nd", "all rights reserved", "unknown"}
DATE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")


def normalise(lic):
    text = str(lic).strip().lower().replace("_", "-")
    text = re.sub(r"\s+", " ", text)
    if text.startswith(("cc ", "by ")):
        text = text.replace(" ", "-")
    return text


def check(project, report):
    credits = project.get("credits") or []
    by_id = {}
    for entry in credits:
        cid = entry.get("id", "?")
        if cid in by_id:
            report.error("E-LIC-01", f"رصيد مكرر للمعرّف {cid}", "احذف التكرار")
        by_id[cid] = entry
        lic = normalise(entry.get("license", ""))
        if lic in DENIED:
            report.error("E-LIC-02", f"ترخيص ممنوع للأصل {cid}: {lic}", "استبدله بأصل CC0 أو CC-BY")
        elif lic not in ALLOWED:
            report.error("E-LIC-03", f"ترخيص غير معروف للأصل {cid}: {lic or '(فارغ)'}",
                         "المسموح: " + ", ".join(sorted(ALLOWED)))
        if not str(entry.get("author", "")).strip():
            report.error("E-LIC-04", f"الأصل {cid} بلا مؤلف", "سجّل اسم المؤلف")
        if not str(entry.get("source", "")).startswith("https://"):
            report.error("E-LIC-05", f"الأصل {cid} بلا رابط مصدر", "ضع رابط الصفحة الأصلية")
        if not DATE.match(str(entry.get("fetched", ""))):
            report.error("E-LIC-06", f"تاريخ جلب غير صالح للأصل {cid}", "بصيغة YYYY-MM-DD")

    for track in project.get("music") or []:
        asset = track.get("asset")
        if asset not in by_id:
            report.error("E-LIC-07", f"الموسيقى {asset} بلا رصيد", "أضف مدخلًا في credits")
