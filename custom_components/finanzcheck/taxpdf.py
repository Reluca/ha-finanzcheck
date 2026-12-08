"""PDF für das Steuerjahr (T-115): kleine PDF-Ausgabe ohne Zusatzpaket (nur Text, Standardschrift Courier, A4 quer).

Seite 1: Übersicht je Steuerart mit Gesamtsumme; danach je Steuerart eine Seite (bei vielen Buchungen mit Fortsetzungsseiten) mit Summe und Einzelbuchungen.
Die Zahlen stammen aus `taxyear.report` und sind dieselben wie in der Auswertung und in der CSV. Der Seiteninhalt wird nicht komprimiert (lesbar, prüfbar).
"""

from __future__ import annotations

from typing import Any

W, H, MARGIN = 842, 595, 40
SIZE, LEAD = 8, 11
CHARS = int((W - 2 * MARGIN) / (SIZE * 0.6))  # Courier: Zeichenbreite 0,6 x Schriftgröße
ROWS = int((H - 2 * MARGIN - 40) / LEAD)  # Zeilen je Seite unter der Kopfzeile

T = {
    "de": {"title": "Steuerjahr {year}", "app": "FinanzCheck", "overview": "Übersicht nach Steuerart", "type": "Steuerart", "count": "Anzahl", "gross": "Brutto", "share": "Anteil",
           "ded": "Absetzbar", "total": "Gesamt", "date": "Datum", "cp": "Gegenseite", "purpose": "Verwendungszweck", "note": "Beleghinweis", "contract": "Vertragsnr.", "cont": "(Fortsetzung)",
           "page": "Seite {n} von {m}", "none": "Keine Buchungen in diesem Jahr.",
           "hint": "Nur Ausgaben, nur Gesamtsumme des Haushalts. Maßgeblich ist das Buchungsdatum (Zahlungstag). Keine Steuerberechnung und keine Prüfung der Absetzbarkeit.",
           "round": "Der absetzbare Betrag ist je Buchung auf Cent gerundet (Brutto mal Anteil), die Summen sind die Summen der gerundeten Werte.", "cur": "Währung: {c}"},
    "en": {"title": "Tax year {year}", "app": "FinanzCheck", "overview": "Overview by tax type", "type": "Tax type", "count": "Count", "gross": "Gross", "share": "Share",
           "ded": "Deductible", "total": "Total", "date": "Date", "cp": "Counterparty", "purpose": "Purpose", "note": "Receipt note", "contract": "Contract no.", "cont": "(continued)",
           "page": "Page {n} of {m}", "none": "No transactions in this year.",
           "hint": "Expenses only, household total only. The booking date (payment day) counts. No tax calculation and no check whether an item is deductible.",
           "round": "The deductible amount is rounded to the cent per transaction (gross times share); totals are the sums of the rounded values.", "cur": "Currency: {c}"},
}


def _num(cents: int, lang: str) -> str:
    s = f"{abs(cents) / 100:,.2f}"
    if lang == "de":
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return ("-" if cents < 0 else "") + s


def _date(iso: str, lang: str) -> str:
    return f"{iso[8:10]}.{iso[5:7]}.{iso[:4]}" if lang == "de" and len(iso) >= 10 else iso


def _cut(text: str, n: int) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else text[: n - 1] + "…"


def _pct(share: float, lang: str) -> str:
    s = f"{share:g}"
    return (s.replace(".", ",") if lang == "de" else s) + " %"


def _pages(rep: dict[str, Any], lang: str, cur: str) -> list[list[tuple[str, bool]]]:
    t = T[lang]
    pages: list[list[tuple[str, bool]]] = []
    # Übersichtsseite
    w_type = CHARS - 9 - 14 - 8 - 14 - 4
    head = f"{t['type']:<{w_type}}  {t['count']:>7}  {t['gross']:>13}  {t['share']:>7}  {t['ded']:>13}"
    p: list[tuple[str, bool]] = [(t["overview"], True), ("", False), (head, True), ("-" * len(head), False)]
    for g in rep["types"]:
        sh = _pct(g["share"], lang) if g["share"] is not None else ""
        p.append((f"{_cut(g['name'], w_type):<{w_type}}  {g['count']:>7}  {_num(g['gross_cents'], lang):>13}  {sh:>7}  {_num(g['deductible_cents'], lang):>13}", False))
    if not rep["types"]:
        p.append((t["none"], False))
    p.append(("-" * len(head), False))
    tot_share = _pct(rep["deductible_cents"] / rep["gross_cents"] * 100, lang) if rep["gross_cents"] else ""
    p.append((f"{t['total']:<{w_type}}  {rep['count']:>7}  {_num(rep['gross_cents'], lang):>13}  {tot_share:>7}  {_num(rep['deductible_cents'], lang):>13}", True))
    p += [("", False), (t["hint"], False), (t["round"], False), (t["cur"].format(c=cur), False)]
    pages.append(p)
    # je Steuerart eine Seite
    wd, wg, ws, wa, wv = 10, 12, 8, 12, 16
    rest = CHARS - wd - wg - ws - wa - wv - 7 * 2
    wc, wp = int(rest * 0.27), int(rest * 0.38)
    wn = rest - wc - wp
    cols = f"{t['date']:<{wd}}  {t['cp']:<{wc}}  {t['purpose']:<{wp}}  {t['gross']:>{wg}}  {t['share']:>{ws}}  {t['ded']:>{wa}}  {t['contract']:<{wv}}  {t['note']:<{wn}}"
    for g in rep["types"]:
        per = ROWS - 7
        chunks = [g["entries"][i:i + per] for i in range(0, len(g["entries"]), per)] or [[]]
        for n, chunk in enumerate(chunks):
            title = f"{g['name']}" + (f" {t['cont']}" if n else "")
            p = [(_cut(title, CHARS), True), (f"{t['gross']}: {_num(g['gross_cents'], lang)}   {t['share']}: {_pct(g['share'], lang) if g['share'] is not None else '-'}   "
                                             f"{t['ded']}: {_num(g['deductible_cents'], lang)}   {t['count']}: {g['count']}", True), ("", False), (cols, True), ("-" * len(cols), False)]
            for e in chunk:
                p.append((f"{_date(e['date'], lang):<{wd}}  {_cut(e['counterparty'], wc):<{wc}}  {_cut(e['purpose'], wp):<{wp}}  {_num(e['gross_cents'], lang):>{wg}}  "
                          f"{_pct(e['share'], lang):>{ws}}  {_num(e['deductible_cents'], lang):>{wa}}  {_cut(e.get('contract') or '', wv):<{wv}}  {_cut(e['note'], wn):<{wn}}", False))
            pages.append(p)
    return pages


def _esc(text: str) -> bytes:
    raw = text.encode("cp1252", errors="replace")
    return raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def build_pdf(rep: dict[str, Any], language: str = "de", currency: str = "EUR") -> bytes:
    """PDF-Bytes der Auswertung `rep` (aus taxyear.report)."""
    lang = "en" if str(language).lower().startswith("en") else "de"
    t = T[lang]
    pages = _pages(rep, lang, currency)
    objs: list[bytes] = [b"", b"", b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>",
                         b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier-Bold /Encoding /WinAnsiEncoding >>"]
    kids = []
    for n, lines in enumerate(pages, 1):
        y = H - MARGIN
        ops = [b"BT /F2 10 Tf %d %d Td (" % (MARGIN, y) + _esc(f"{t['app']} - " + t["title"].format(year=rep["year"])) + b") Tj ET"]
        foot = t["page"].format(n=n, m=len(pages))
        ops.append(b"BT /F1 8 Tf %d %d Td (" % (MARGIN, MARGIN - 18) + _esc(foot) + b") Tj ET")
        y -= 26
        for text, bold in lines:
            if text:
                ops.append(b"BT /%s %d Tf %d %d Td (" % (b"F2" if bold else b"F1", SIZE, MARGIN, y) + _esc(text) + b") Tj ET")
            y -= LEAD
        stream = b"\n".join(ops)
        objs.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")  # Inhalt: Objekt 4 + 2n
        content_no = len(objs)
        objs.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents %d 0 R >>" % (W, H, content_no))
        kids.append(len(objs))
    objs[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objs[1] = b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % k for k in kids) + b"] /Count %d >>" % len(kids)
    title = t["app"] + " - " + t["title"].format(year=rep["year"])
    objs.append(b"<< /Title (" + _esc(title) + b") /Producer (FinanzCheck) >>")
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += b"trailer\n<< /Size %d /Root 1 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, len(objs), xref)
    return bytes(out)
