"""Wertpapierabrechnungen (PDF) lesen (T-136): Käufe, Wiederanlagen, Umschichtungen und Verkäufe samt Bestand je Unterdepot.

Unterstützt wird genau ein Layout (Abrechnungen eines Fondsanbieters mit "UnionDepot", "Unterdepot-Nr." und der Tabelle
"Buchungs-/Preisdatum, Umsatzart, Betrag, Ausgabeaufschlag, Preis, Anteile"). Alles andere (Quartalsauszug, andere Anbieter, unbekannte
Umsatzart, Bestand stimmt nicht) wird abgelehnt und nichts importiert. Ohne Home-Assistant-Abhängigkeit.

Der Text kommt aus pypdf im Layout-Modus (`pdf_text`), das ergibt Zeilen wie im Druckbild. Die Prüfung ist streng, wie beim Kontoauszug:
je Unterdepot und Fonds muss Vortrag + Summe der Anteile genau den ausgewiesenen "Bestand am ..." ergeben.
"""

from __future__ import annotations

import hashlib
import io
import re
from typing import Any

DATE = r"\d{2}\.\d{2}\.\d{4}"
NUM = r"-?(?:\d{1,3}(?:\.\d{3})+|\d+),\d+"
ISIN = r"[A-Z]{2}[A-Z0-9]{9}\d"

RE_DATE_LINE = re.compile(rf"^(?P<d>{DATE})(?:\s+(?P<rest>.+))?$")
RE_ROW = re.compile(rf"^(?:(?P<pd>{DATE})\s+)?(?P<art>[A-Za-zÄÖÜäöüß][A-Za-zÄÖÜäöüß \-]*?)(?:\s*\*\d+)?\s+(?P<nums>{NUM}(?:\s+{NUM}){{2,4}})$")
RE_FUND_HEAD = re.compile(rf"^Fonds:\s+(?P<name>.+?)\s+ISIN:\s*(?P<isin>{ISIN})\b")
RE_FUND_MORE = re.compile(rf"^(?P<name>.+?)\s+ISIN:\s*(?P<isin>{ISIN})\b")
RE_UD = re.compile(r"^Unterdepot-Nr\.:\s*(?P<ud>\d{10})\s*$")
RE_VORTRAG = re.compile(rf"^Vortrag(?:\s+(?=\S)(?!vom\s)(?P<name>.+?))?(?:\s+vom\s+(?P<vd>{DATE}))?\s+(?P<u>{NUM})$")
RE_BESTAND = re.compile(rf"^Bestand(?:\s+(?=\S)(?!am\s)(?P<name>.+?))?\s+am\s+(?P<d>{DATE})\s+(?P<u>{NUM})$")
RE_DIST = re.compile(rf"^Ausschüttung\s*(?:\*\d+)?\s+(?P<a>{NUM})$")
RE_KEST = re.compile(rf"^abgeführte Kapitalertragsteuer\s+(?P<a>{NUM})$")
RE_KIST = re.compile(rf"^abgeführte Kirchensteuer\s+(?P<a>{NUM})$")
RE_TAXABLE = re.compile(rf"^Die steuerpflichtigen Erträge betragen\s+(?P<a>{NUM})\s+Euro")
RE_DEPOT = re.compile(r"^UnionDepot:\s*(?P<n>\d{8})\b")
RE_NR = re.compile(r"^Abrechnung Nr\.\s*(?P<n>\d+)\b")
RE_LETTER = re.compile(r"^(?P<d>\d{1,2})\. (?P<m>Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember) (?P<y>\d{4})$")
MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
RE_STOP = re.compile(r"^(Steuerübersicht per|Depotübersicht zum|Sämtliche Umsätze in Ihrem Depot dokumentieren)")

# Umsatzarten mit Anteilen: Name -> (Seite, Hinweis für die Buchung)
KNOWN_ART = {
    "Anlage": ("buy", "Kauf"),
    "Wiederanlage": ("buy", "Wiederanlage (Ertragsausschüttung)"),
    "Verkauf": ("sell", "Verkauf"),
    "Verkauf mit Kauf": ("sell", "Verkauf mit Kauf"),
    "Umschichtung Verkauf": ("sell", "Verkauf mit Kauf (Umschichtung)"),
}
# Zusatzzeile hinter dem Datum, die eine Anlage als Teil einer Umschichtung kennzeichnet
SWITCH_MARK = ("umschichtung kauf", "kauf mit verkauf")
UNITS_TOL = 0.0015  # Anteile werden mit drei Nachkommastellen ausgewiesen


class DepotPdfError(Exception):
    """Dokument nicht lesbar oder nicht unterstützt (Meldung für den Nutzer)."""


def pdf_text(data: bytes) -> str:
    """Text eines Abrechnungs-PDFs über pypdf im Layout-Modus (Zeilen wie im Druckbild)."""
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        reader.decrypt("")
    return "\n".join((p.extract_text(extraction_mode="layout") or "") for p in reader.pages)


def _num(s: str) -> float:
    return float(s.replace(".", "").replace(",", "."))


def _iso(d: str) -> str:
    return f"{d[6:10]}-{d[3:5]}-{d[0:2]}"


def _lines(text: str) -> list[str]:
    out = []
    for raw in str(text).splitlines():
        line = re.sub(r"\s*X{6,}$", "", raw.strip())  # Datenschutzfeld rechts neben dem Text
        line = re.sub(r"[ \t ]{2,}", "   ", line.strip())
        if line:
            out.append(line)
    return out


def digest(text: str) -> str:
    """Kennung des Inhalts (für 'gleiche Datei zweimal hochgeladen'): Hash des bereinigten Textes."""
    return hashlib.sha1("\n".join(_lines(text)).encode("utf-8")).hexdigest()[:16]


def parse_document(text: str) -> dict[str, Any]:
    """Eine Abrechnung lesen. Wirft DepotPdfError, wenn das Layout nicht erkannt wird oder die Prüfung nicht aufgeht.

    Ergebnis: {depot, nr, date, rows: [...], bestand: [...], units_check: n}. Jede Zeile (row): ud, isin, name, date (Buchungsdatum),
    price_date, art, side, units (positiv), price, amount, surcharge (Ausgabeaufschlag in %), note, und bei Wiederanlagen tax_info.
    """
    lines = _lines(text)
    if not lines:
        raise DepotPdfError("Kein Text im PDF gefunden (gescannt oder leer)")
    joined = "\n".join(lines)
    if "Abrechnung Nr." not in joined:
        if "Quartal" in joined or "Depotauszug" in joined or "Depotübersicht" in joined:
            raise DepotPdfError("Das ist ein Auszug oder eine Bestandsübersicht, keine Wertpapierabrechnung (nichts importiert)")
        raise DepotPdfError("Unbekanntes Layout: keine Wertpapierabrechnung im unterstützten Format")
    depot = nr = letter = None
    for ln in lines:
        m = RE_DEPOT.match(ln)
        if m and not depot:
            depot = m.group("n")
        m = RE_NR.match(ln)
        if m and not nr:
            nr = m.group("n")
        m = RE_LETTER.match(ln)
        if m and not letter:
            letter = f"{m.group('y')}-{MONTHS.index(m.group('m')) + 1:02d}-{int(m.group('d')):02d}"
    if not depot or "Unterdepot-Nr.:" not in joined:
        raise DepotPdfError("Unbekanntes Layout: Depotnummer oder Unterdepot nicht gefunden")

    rows: list[dict[str, Any]] = []
    vortrag: dict[tuple[str, str], float] = {}  # (ud, isin) -> Anteile vor den Umsätzen
    bestand: dict[tuple[str, str], tuple[float, str]] = {}
    unknown: list[str] = []
    ud = None
    funds: dict[str, str] = {}  # Fondsname -> ISIN des aktuellen Unterdepots
    in_head = False
    active = False
    dates: list[str] = []
    marker = ""
    cur_name: str | None = None
    dist: dict[str, Any] | None = None
    last_wieder: dict[str, Any] | None = None

    def fund_by_name(name: str) -> tuple[str, str] | None:
        if name in funds:
            return name, funds[name]
        key = re.sub(r"\s+", " ", name).strip().lower()
        for n, i in funds.items():
            if re.sub(r"\s+", " ", n).strip().lower() == key:
                return n, i
        return None

    def fund_for(name: str | None) -> tuple[str, str] | None:
        if name is None:
            return next(iter(funds.items())) if len(funds) == 1 else None
        return fund_by_name(name)

    for ln in lines:
        if RE_STOP.match(ln):
            active = False
            ud = None
            continue
        m = RE_UD.match(ln)
        if m:
            ud, funds, in_head, active = m.group("ud"), {}, True, True
            if ud[:8] != depot:
                raise DepotPdfError("Unterdepot passt nicht zur Depotnummer der Abrechnung")
            dates, marker, cur_name, dist, last_wieder = [], "", None, None, None
            continue
        if not active or ud is None:
            continue
        if in_head:
            parts = [re.sub(r"^Fonds:\s*", "", x).strip() for x in re.sub(r"Verwaltungsvergütung:\s*[0-9,]+\s*%\s*p\.\s*a\.", "|", ln).split("|")]
            hits = [RE_FUND_MORE.match(x) for x in parts if x]
            if hits and all(hits):  # auch wenn der Druck zwei Fonds in eine Zeile setzt
                for h in hits:
                    funds[h.group("name").strip()] = h.group("isin")
                continue
            if ln.startswith("Hinweis:") or ln.startswith("- gefördert") or ln.startswith("Buchungs-/") or ln.startswith("Preisdatum"):
                if ln.startswith("Buchungs-/"):
                    in_head = False
                continue
            in_head = False
        if ln.startswith("Buchungs-/") or ln.startswith("Preisdatum") or ln.startswith("Fortsetzung auf Seite") or ln.startswith("Hinweis:") or ln.startswith("- gefördert"):
            continue
        m = RE_VORTRAG.match(ln)
        if m:
            f = fund_for(m.group("name"))
            if f is None:
                raise DepotPdfError("Fonds im Vortrag nicht eindeutig zuzuordnen")
            vortrag[(ud, f[1])] = _num(m.group("u"))
            continue
        m = RE_BESTAND.match(ln)
        if m:
            f = fund_for(m.group("name"))
            if f is None:
                raise DepotPdfError("Fonds im Bestand nicht eindeutig zuzuordnen")
            bestand[(ud, f[1])] = (_num(m.group("u")), _iso(m.group("d")))
            continue
        m = RE_DIST.match(ln)
        if m:
            dist = {"ausschuettung": _num(m.group("a"))}
            continue
        m = RE_KEST.match(ln)
        if m and dist is not None:
            dist["kapitalertragsteuer"] = abs(_num(m.group("a")))  # inklusive Solidaritätszuschlag
            continue
        m = RE_KIST.match(ln)
        if m and dist is not None:
            dist["kirchensteuer"] = abs(_num(m.group("a")))
            continue
        m = RE_TAXABLE.match(ln)
        if m:
            if last_wieder is not None and last_wieder.get("tax_info") is not None:
                last_wieder["tax_info"]["steuerpflichtig"] = _num(m.group("a"))
            continue
        if ln.startswith("inklusive Solidaritätszuschlag"):
            continue
        m = RE_ROW.match(ln)
        if m:
            art = re.sub(r"\s+", " ", m.group("art")).strip()
            if art not in KNOWN_ART:
                raise DepotPdfError(f"Umsatzart „{art}“ wird nicht unterstützt (nichts importiert)")
            side, base_note = KNOWN_ART[art]
            nums = [_num(x) for x in re.findall(NUM, m.group("nums"))]
            if len(nums) == 3:
                amount, surcharge, price, units = nums[0], None, nums[1], nums[2]
            elif len(nums) == 4:
                amount, surcharge, price, units = nums[0], nums[1], nums[2], nums[3]
            else:
                raise DepotPdfError("Zeile mit unerwarteter Spaltenzahl in der Umsatztabelle")
            f = fund_for(cur_name)
            if f is None:
                raise DepotPdfError("Fonds einer Buchung nicht eindeutig zuzuordnen")
            pd = m.group("pd")
            if pd:
                bd = dates[-1] if dates else pd
            else:
                if not dates:
                    raise DepotPdfError("Buchung ohne Datum")
                bd, pd = (dates[-2], dates[-1]) if len(dates) >= 2 else (dates[-1], dates[-1])
            if side == "sell" and units > 0:
                units = -units  # Verkäufe sind negativ ausgewiesen; ein positiver Wert wäre unplausibel
            note = base_note
            if side == "buy" and marker:
                note = "Kauf mit Verkauf (Umschichtung)"
            row: dict[str, Any] = {"ud": ud[8:], "ud_full": ud, "isin": f[1], "name": f[0], "date": _iso(bd), "price_date": _iso(pd), "art": art, "side": side,
                                   "units": round(abs(units), 3), "price": price, "amount": amount, "surcharge": surcharge, "note": note}
            if art == "Wiederanlage":
                info = dict(dist or {})
                row["tax_info"] = info
                last_wieder = row
            rows.append(row)
            dates, marker, cur_name, dist = [], "", None, None
            continue
        m = RE_DATE_LINE.match(ln)
        if m:
            rest = (m.group("rest") or "").lower()
            if rest and re.search(rf"\d,\d+\s*(kauf|verkauf)|^(kauf|verkauf|umschichtung)", rest) is None and not any(k in rest for k in SWITCH_MARK):
                unknown.append(ln)
            dates.append(m.group("d"))
            if any(k in rest for k in SWITCH_MARK):
                marker = rest
            continue
        # Fondsname vor einer Buchung (mehrere Fonds im Unterdepot)
        f = fund_by_name(ln)
        if f is not None:
            cur_name = f[0]
            continue
        if len(re.findall(NUM, ln)) >= 3:
            unknown.append(ln)
    if unknown:
        raise DepotPdfError(f"{len(unknown)} Zeile(n) der Umsatztabelle nicht erkannt (nichts importiert)")
    if not rows:
        raise DepotPdfError("Keine Buchung in der Abrechnung gefunden")

    # Prüfung: Vortrag + Anteile = Bestand je Unterdepot und Fonds
    problems = []
    sums: dict[tuple[str, str], float] = {}
    for r in rows:
        k = (r["ud_full"], r["isin"])
        sums[k] = sums.get(k, 0.0) + (r["units"] if r["side"] == "buy" else -r["units"])
    for k, total in sums.items():
        if k not in bestand:
            problems.append("Bestand fehlt")
        elif k not in vortrag:
            problems.append("Vortrag fehlt")
        elif abs(vortrag[k] + total - bestand[k][0]) > UNITS_TOL:
            problems.append("Bestand stimmt nicht mit Vortrag und Buchungen überein")
    if problems:
        raise DepotPdfError(f"Prüfung nicht bestanden: {problems[0]} (nichts importiert)")
    for r in rows:
        r["bestand"] = bestand[(r["ud_full"], r["isin"])][0]
        r["bestand_date"] = bestand[(r["ud_full"], r["isin"])][1]
    for r in rows:
        ti = r.get("tax_info")
        if ti is not None:
            ti["steuern"] = round((ti.get("kapitalertragsteuer") or 0.0) + (ti.get("kirchensteuer") or 0.0), 2)
    return {"depot": depot, "nr": nr, "date": letter, "rows": rows,
            "bestand": [{"ud": k[0][8:], "ud_full": k[0], "isin": k[1], "units": v[0], "date": v[1]} for k, v in sorted(bestand.items())]}


def build_import(files: list[tuple[str, str]], existing: dict[str, Any] | None = None) -> dict[str, Any]:
    """Abrechnungen (Dateiname, Text) lesen. Streng je Datei: nicht lesbare oder nicht unterstützte Dateien werden gemeldet und nicht übernommen,
    lesbare laufen durch. Gleiche Inhalte (z. B. Kopie "(1)") und gleiche Buchungen in mehreren Dateien zählen nur einmal.

    Ergebnis: {payload | None, documents: [...], skipped: [{datei, grund}], doppelt: [...], problems: [...]}.
    """
    docs: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    doppelt: list[dict[str, str]] = []
    seen = {d["digest"]: d["datei"] for d in (existing or {}).get("documents", [])} if existing else {}
    for name, text in files:
        try:
            dig = digest(text)
            if dig in seen:
                doppelt.append({"datei": name, "gleich": seen[dig]})
                continue
            doc = parse_document(text)
        except DepotPdfError as err:
            skipped.append({"datei": name, "grund": str(err)})
            continue
        except Exception as err:  # noqa: BLE001 - unlesbare Datei darf den Rest nicht verhindern
            skipped.append({"datei": name, "grund": f"Nicht lesbar ({type(err).__name__})"})
            continue
        seen[dig] = name
        docs.append({"datei": name, "digest": dig, **doc})
    all_docs = list((existing or {}).get("documents", [])) + docs
    payload = {"documents": all_docs} if all_docs else None
    return {"payload": payload, "documents": [{"datei": d["datei"], "nr": d["nr"], "date": d["date"], "buchungen": len(d["rows"])} for d in docs],
            "skipped": skipped, "doppelt": doppelt, "problems": [s["grund"] for s in skipped] if not docs and skipped else []}


# ---------- Probelauf: Abrechnungen gegen die vorhandenen Depots, Positionen und Buchungen halten ----------

DATE_TOL_DAYS = 5  # gleiche Buchung mit abweichendem Datum (z. B. Valuta statt Buchungsdatum bei einem früheren Tabellenimport) gilt als vorhanden
HELD_TOL = 0.0015


def _slot(depot_name: str, ud: str, isin: str, day: str, side: str, units: float) -> str:
    """Schlüssel wie beim bisherigen Plan-Import (importer.apply_plan): Depot, Unterdepot, ISIN, Datum, Richtung, Anteile."""
    return f"import|{depot_name}|{ud}|{isin}|{day}|{side}|{units}"


def _days(a: str, b: str) -> int:
    from datetime import date

    return abs((date.fromisoformat(a) - date.fromisoformat(b)).days)


def _fee_part(amount: float, surcharge: float | None) -> float:
    """Im Betrag enthaltener Ausgabeaufschlag in EUR (nur Information)."""
    if not surcharge:
        return 0.0
    return round(amount - amount / (1 + surcharge / 100.0), 2)


def plan_import(depots: dict[str, Any], positions: dict[str, Any], transactions: dict[str, Any], payload: dict[str, Any],
                create_positions: bool = True) -> dict[str, Any]:
    """Importplan aus den gelesenen Abrechnungen. Schreibt nichts.

    Je Buchung ein Status: neu, vorhanden (gleicher Schlüssel oder gleiche Buchung mit Datumsabweichung), doppelt (in den Dateien mehrfach),
    depot_unbekannt, position_fehlt (nur ohne `create_positions`). Ergebnis: rows (alle, für die Tabelle), add (zu buchen), new_positions,
    stats, abgleich (Bestand laut Abrechnung gegen FinanzCheck), hinweise.
    """
    by_number = {re.sub(r"\D", "", str(d.get("number") or "")): did for did, d in depots.items() if d.get("number")}
    docs = payload.get("documents", [])
    rows_out: list[dict[str, Any]] = []
    add: list[dict[str, Any]] = []
    new_pos: dict[tuple[str, str, str], dict[str, Any]] = {}
    seen: set[tuple[Any, ...]] = set()
    slots = {t.get("slot") for t in transactions.values() if t.get("slot")}
    stats = {"neu": 0, "vorhanden": 0, "doppelt": 0, "depot_unbekannt": 0, "position_fehlt": 0, "positionen_neu": 0, "wiederanlagen": 0, "verkaeufe": 0}
    unknown_depots: set[str] = set()
    matched_eff: dict[str, str] = {}  # vorhandene Buchung -> Datum laut Abrechnung (für den Bestandsabgleich)

    def find_position(did: str, ud: str, isin: str) -> str | None:
        exact = [pid for pid, p in positions.items() if p.get("depot") == did and p.get("isin") == isin and (p.get("ud") or "") == ud]
        if exact:
            return exact[0]
        loose = [pid for pid, p in positions.items() if p.get("depot") == did and p.get("isin") == isin and (p.get("ud") or "-") in ("-", "")]
        return loose[0] if len(loose) == 1 else None

    for doc in docs:
        did = by_number.get(re.sub(r"\D", "", str(doc.get("depot") or "")))
        for r in doc.get("rows", []):
            key = (doc.get("depot"), r["ud"], r["isin"], r["date"], r["side"], r["units"])
            base = {"datei": doc.get("datei"), "depot_nr": doc.get("depot"), "ud": r["ud"], "isin": r["isin"], "name": r["name"], "date": r["date"], "price_date": r.get("price_date"),
                    "art": r["art"], "side": r["side"], "units": r["units"], "price": r["price"], "amount": r["amount"], "surcharge": r.get("surcharge"),
                    "fee_included": _fee_part(r["amount"], r.get("surcharge")), "note": r["note"], "tax_info": r.get("tax_info")}
            if key in seen:
                stats["doppelt"] += 1
                rows_out.append({**base, "status": "doppelt", "reason": "Dieselbe Buchung steht schon in einer anderen Datei dieses Uploads"})
                continue
            seen.add(key)
            if did is None:
                unknown_depots.add(str(doc.get("depot")))
                stats["depot_unbekannt"] += 1
                rows_out.append({**base, "status": "depot_unbekannt", "reason": "Kein Depot mit dieser Nummer angelegt"})
                continue
            base["depot"] = did
            base["depot_name"] = depots[did].get("name", "")
            pid = find_position(did, r["ud"], r["isin"])
            if pid is None:
                nk = (did, r["ud"], r["isin"])
                if not create_positions:
                    stats["position_fehlt"] += 1
                    rows_out.append({**base, "status": "position_fehlt", "reason": "Keine Position mit dieser ISIN im Unterdepot"})
                    continue
                if nk not in new_pos:
                    new_pos[nk] = {"depot": did, "ud": r["ud"], "isin": r["isin"], "name": r["name"], "ref": f"new:{len(new_pos)}"}
                    stats["positionen_neu"] += 1
                base["position"] = new_pos[nk]["ref"]
                base["position_name"] = r["name"]
                base["position_new"] = True
            else:
                base["position"] = pid
                base["position_name"] = positions[pid].get("name", r["name"])
                slot = _slot(base["depot_name"], r["ud"], r["isin"], r["date"], r["side"], r["units"])
                dup = None
                if slot in slots:
                    dup = ("gleicher Schlüssel wie bisheriger Import", 0, next((tid for tid, t in transactions.items() if t.get("slot") == slot), None))
                else:
                    best = None
                    for tid, t in transactions.items():
                        if t.get("position") == pid and t.get("side") == r["side"] and abs(float(t.get("units") or 0) - r["units"]) <= 0.0005:
                            d = _days(t["date"], r["date"])
                            if d <= DATE_TOL_DAYS and (best is None or d < best[1]):
                                best = (tid, d)
                    if best:
                        dup = ("gleiche Buchung vorhanden" + (f" (Datum weicht um {best[1]} Tage ab)" if best[1] else ""), best[1], best[0])
                if dup:
                    stats["vorhanden"] += 1
                    if dup[2]:
                        matched_eff[dup[2]] = r["date"]
                    rows_out.append({**base, "status": "vorhanden", "reason": dup[0]})
                    continue
            stats["neu"] += 1
            if r["art"] == "Wiederanlage":
                stats["wiederanlagen"] += 1
            if r["side"] == "sell":
                stats["verkaeufe"] += 1
            ti = r.get("tax_info") or {}
            note = r["note"]
            if ti.get("ausschuettung"):
                note += f", Ausschüttung {_de(ti['ausschuettung'])} EUR"
            if r.get("surcharge"):
                note += f", inkl. {_de(r['surcharge'])} % Ausgabeaufschlag"
            row = {**base, "status": "neu", "reason": "", "note": note}
            rows_out.append(row)
            add.append({"depot": did, "ud": r["ud"], "isin": r["isin"], "position": base["position"], "date": r["date"], "side": r["side"], "units": r["units"], "price": r["price"], "fees": 0.0,
                        "note": note, "slot": _slot(base["depot_name"], r["ud"], r["isin"], r["date"], r["side"], r["units"]),
                        **({"tax": ti["steuern"]} if ti.get("steuern") else {})})

    # Bestandsabgleich: neuester "Bestand am ..." je Unterdepot und ISIN gegen die Summe der Buchungen bis zu diesem Tag
    latest: dict[tuple[str, str, str], dict[str, Any]] = {}
    for doc in docs:
        did = by_number.get(re.sub(r"\D", "", str(doc.get("depot") or "")))
        if did is None:
            continue
        for b in doc.get("bestand", []):
            k = (did, b["ud"], b["isin"])
            if k not in latest or b["date"] > latest[k]["date"]:
                latest[k] = {**b, "depot": did, "depot_name": depots[did].get("name", "")}
    abgleich: list[dict[str, Any]] = []
    for (did, ud, isin), b in sorted(latest.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2])):
        pid = find_position(did, ud, isin)
        held = 0.0
        if pid is not None:
            for tid, t in transactions.items():
                if t.get("position") != pid:
                    continue
                eff = matched_eff.get(tid, t["date"])
                if eff <= b["date"]:
                    held += float(t["units"]) if t["side"] == "buy" else -float(t["units"])
        for a in add:
            if (a["depot"], a["ud"], a["isin"]) == (did, ud, isin) and a["date"] <= b["date"]:
                held += a["units"] if a["side"] == "buy" else -a["units"]
        held = round(held, 3)
        abgleich.append({"depot_name": b["depot_name"], "ud": ud, "isin": isin, "name": (positions.get(pid, {}) if pid else {}).get("name") or next((v["name"] for k2, v in new_pos.items() if k2 == (did, ud, isin)), isin),
                         "date": b["date"], "laut_abrechnung": b["units"], "in_finanzcheck": held, "ok": abs(held - b["units"]) <= HELD_TOL})
    hinweise = []
    if unknown_depots:
        hinweise.append("Depot nicht angelegt, nichts importiert für Depotnummer: " + ", ".join(sorted(unknown_depots)) + ". Bitte zuerst das Depot mit dieser Nummer anlegen.")
    if stats["position_fehlt"]:
        hinweise.append(f"{stats['position_fehlt']} Buchungen ohne passende Position (Anlegen neuer Positionen ist ausgeschaltet).")
    return {"rows": rows_out, "add": add, "new_positions": list(new_pos.values()), "stats": stats, "abgleich": abgleich, "hinweise": hinweise}


def _de(v: float) -> str:
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
