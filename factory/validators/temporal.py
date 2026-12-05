"""Timing gate: no overlapping speech, everything fits a shot, honest durations."""

EPS = 1e-6


def check(project, report):
    shots = project.get("shots") or []
    lines = project.get("lines") or []

    ordered = sorted(shots, key=lambda s: s["start"])
    for prev, nxt in zip(ordered, ordered[1:]):
        if nxt["start"] < prev["end"] - EPS:
            report.error("E-TIME-01", f"مشهدان متداخلان: {prev['id']} و{nxt['id']}", "اجعل نهاية الأول قبل بداية الثاني")
        if abs(nxt["start"] - prev["end"]) > 0.5:
            report.warn("E-TIME-02", f"فراغ {nxt['start'] - prev['end']:.2f} ثانية بعد {prev['id']}", "اقتطع الفراغ")

    for s in shots:
        if s["end"] <= s["start"]:
            report.error("E-TIME-03", f"مدة غير صالحة في {s['id']}", "اجعل end أكبر من start")

    by_char = {}
    for ln in lines:
        if ln["end"] <= ln["start"]:
            report.error("E-TIME-04", f"السطر {ln['id']} ينتهي قبل أن يبدأ", "صحّح start وend")
        by_char.setdefault(ln["character"], []).append(ln)
        inside = any(s["start"] - EPS <= ln["start"] and ln["end"] <= s["end"] + EPS for s in shots)
        if not inside:
            report.error("E-TIME-05", f"السطر {ln['id']} خارج كل المشاهد", "وسّع المشهد أو حرّك السطر")

    for cid, items in by_char.items():
        items.sort(key=lambda x: x["start"])
        for prev, nxt in zip(items, items[1:]):
            if nxt["start"] < prev["end"] - EPS:
                report.error("E-TIME-06", f"{cid} يتكلم سطرين معًا: {prev['id']} ثم {nxt['id']}",
                             "أزح السطر الثاني")

    for ln in lines:
        rate = len(ln["text"]) / max(ln["end"] - ln["start"], 1e-6)
        if rate > 22:
            report.error("E-TIME-07", f"السطر {ln['id']} أسرع من الصوت الطبيعي ({rate:.0f} حرف/ثانية)",
                         "أطل المدة أو اختصر النص")
        elif rate < 4 and len(ln["text"]) > 12:
            report.warn("E-TIME-08", f"السطر {ln['id']} بطيء جدًا ({rate:.0f} حرف/ثانية)", "اقصر المدة")
