"""CSV-Export einer Bank in Umsätze umwandeln (Spaltenzuordnung automatisch oder von Hand). Ohne Home-Assistant-Abhängigkeit.

Ausgabe sind dieselben Umsätze wie beim PDF-Import: {"date", "valuta", "amount" (negativ = Ausgabe), "type", "counterparty",
"purpose", "iban", "key"}. Damit laufen Duplikaterkennung, Regeln und Zuordnung danach unverändert.

Ablauf: Text lesen (UTF-8 oder Windows-1252) -> Trennzeichen erkennen -> Kopfzeile finden (viele Banken schreiben vorher
Hinweiszeilen) -> Spalten per Namen zuordnen -> Zeilen umwandeln. Alles lässt sich über `mapping` überschreiben.
Streng: Ist in einer Zeile mit Datum der Betrag nicht lesbar, wird nichts importiert.
"""

from __future__ import annotations

import csv
import io
import re
from datetime import date
from typing import Any

from .bankstatement import assign_unique_keys, booking_key

FIELDS = ("date", "valuta", "amount", "debit", "credit", "sign", "type", "counterparty", "payee", "payer", "purpose", "iban", "account", "bankcode", "status", "own_iban", "balance")
FIELD_LABELS = {
    "date": "Buchungsdatum",
    "valuta": "Wertstellung (optional)",
    "amount": "Betrag (mit Vorzeichen)",
    "debit": "Ausgabe/Soll (eigene Spalte)",
    "credit": "Einnahme/Haben (eigene Spalte)",
    "sign": "Soll/Haben-Kennzeichen",
    "type": "Art/Buchungstext",
    "counterparty": "Name Gegenseite",
    "payee": "Empfänger (bei Ausgaben)",
    "payer": "Auftraggeber/Zahler (bei Einnahmen)",
    "purpose": "Verwendungszweck",
    "iban": "IBAN Gegenseite",
    "account": "Kontonummer Gegenseite (ohne IBAN)",
    "bankcode": "Bankleitzahl Gegenseite (ohne IBAN)",
    "status": "Status (vorgemerkt/gebucht)",
    "own_iban": "Eigene IBAN (Auftragskonto, optional)",
    "balance": "Saldo nach Buchung (optional)",
}
REQUIRED_ANY = ("amount", "debit", "credit")  # mindestens eine davon muss zugeordnet sein
MAX_PREAMBLE = 40
# Zu allgemeine Namen: nur bei genauem Treffer ("Umsatz"), nie als Teil eines anderen Namens ("Umsatztyp")
EXACT_ONLY = {"umsatz", "summe", "buchung", "details", "referenz", "datum"}
DELIMITERS = (";", ",", "\t", "|")

# Spaltennamen (klein, ohne Umlaute und Sonderzeichen). Die erste Übereinstimmung gewinnt; genaue Treffer vor Teiltreffern.
ALIASES: dict[str, tuple[str, ...]] = {
    "date": ("buchungstag", "buchungsdatum", "butag", "datum", "date", "bookingdate", "transactiondate"),
    "valuta": ("valuta", "wertstellung", "wertstellungstag", "valutadatum", "valuedate", "wertstellungsdatum"),
    "amount": ("betrag", "betrageur", "betragineur", "umsatz", "amount", "summe"),
    "debit": ("soll", "belastung", "debit", "ausgang", "ausgabe", "lastschrift"),
    "credit": ("haben", "gutschrift", "credit", "eingang", "einnahme"),
    "sign": ("sollhaben", "sh", "kennzeichen", "debitcredit", "creditdebit", "sollhabenkennzeichen"),
    "type": ("buchungstext", "umsatzart", "vorgang", "buchungsart", "type", "transactiontype", "art", "transaktionstyp", "buchungsschluessel"),
    "counterparty": ("beguenstigterzahlungspflichtiger", "namezahlungsbeteiligter", "counterparty", "partnername", "gegenkontoname", "name",
                     "auftraggeberempfaenger", "empfaengerzahlungspflichtiger", "zahlungsbeteiligter"),
    "payee": ("zahlungsempfaenger", "empfaenger", "beguenstigter", "payee", "beguenstigtername"),
    "payer": ("zahlungspflichtiger", "auftraggeber", "payer", "zahler", "auftraggebername"),
    "purpose": ("verwendungszweck", "zweck", "beschreibung", "description", "reference", "referenz", "details", "mitteilung", "memo", "paymentreference", "buchungsdetails"),
    "iban": ("iban", "kontonummeriban", "ibanzahlungsbeteiligter", "ibanempfaenger", "beguenstigteriban", "counterpartyiban", "gegenkonto", "zahlungsbeteiligteriban"),
    "account": ("kontonummer", "kontonr", "ktonr"),
    "bankcode": ("blz", "bankleitzahl"),
    "status": ("status", "info", "buchungsstatus", "umsatzstatus"),
    "own_iban": ("ibanauftragskonto", "eigeneiban", "ibanauftraggeberkonto", "kontoiban"),
    "balance": ("saldonachbuchung", "saldo", "kontostandnachbuchung", "balance", "saldoeur"),
}
# Umsätze mit diesem Status sind noch nicht endgültig gebucht und werden nicht importiert (sie ändern sich meist noch)
PENDING = ("vorgemerkt", "pending", "reserviert", "ausstehend", "nichtgebucht")


def fold(text: str) -> str:
    """Spaltenname vergleichbar machen: klein, Umlaute aufgelöst, nur Buchstaben und Ziffern."""
    t = (text or "").lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    return re.sub(r"[^a-z0-9]", "", t)


def decode_text(data: bytes) -> tuple[str, str]:
    """(Text, Kodierung). Banken liefern UTF-8 (oft mit BOM) oder Windows-1252."""
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1"), "latin-1"


def sniff_delimiter(text: str) -> str:
    """Trennzeichen mit der gleichmäßigsten Verteilung über die ersten Zeilen."""
    lines = [l for l in text.splitlines() if l.strip()][:60]
    best, best_score = ";", -1.0
    for d in DELIMITERS:
        counts = [len(next(csv.reader([l], delimiter=d))) - 1 for l in lines]
        counts = [c for c in counts if c > 0]
        if not counts:
            continue
        top = max(set(counts), key=counts.count)
        score = counts.count(top) * 1.0 + top * 0.01
        if score > best_score:
            best, best_score = d, score
    return best


def read_rows(text: str, delimiter: str) -> list[list[str]]:
    return [[c.strip() for c in row] for row in csv.reader(io.StringIO(text), delimiter=delimiter)]


def detect_mapping(header: list[str]) -> dict[str, Any]:
    """Spalten anhand der Namen zuordnen: {Feld: Spaltenindex}. Genaue Treffer zuerst, dann Teiltreffer."""
    folded = [fold(h) for h in header]
    used: set[int] = set()
    out: dict[str, Any] = {}
    for exact in (True, False):
        for field in FIELDS:
            if field in out:
                continue
            for idx, name in enumerate(folded):
                if idx in used or not name:
                    continue
                hit = any(name == a for a in ALIASES[field]) if exact else any(
                    len(a) >= 5 and a not in EXACT_ONLY and a in name for a in ALIASES[field]
                )
                if hit:
                    out[field] = idx
                    used.add(idx)
                    break
    if "amount" in out:
        out.pop("debit", None)
        out.pop("credit", None)
    return out


def _is_header(row: list[str]) -> bool:
    m = detect_mapping(row)
    return "date" in m and any(f in m for f in REQUIRED_ANY)


def find_header(rows: list[list[str]]) -> int | None:
    for i, row in enumerate(rows[:MAX_PREAMBLE]):
        if len([c for c in row if c]) >= 2 and _is_header(row):
            return i
    return None


def _decimal_sign(s: str) -> str | None:
    """Welches Zeichen ist das Dezimalzeichen? Kommen Punkt und Komma vor, gilt das letzte. Ein einzelnes Zeichen ist
    Dezimalzeichen, außer es steht genau vor drei Ziffern (dann Tausendertrenner: "1.234" = 1234)."""
    last_comma, last_dot = s.rfind(","), s.rfind(".")
    if last_comma >= 0 and last_dot >= 0:
        return "," if last_comma > last_dot else "."
    for ch, pos in ((",", last_comma), (".", last_dot)):
        if pos >= 0:
            if s.count(ch) > 1:
                return None
            return None if len(s) - pos - 1 == 3 else ch
    return None


def parse_amount(text: str) -> float | None:
    """Betrag aus "1.234,56", "-1234.56", "1,234.56", "12,34-", "12,34 EUR" ... None, wenn nicht lesbar."""
    s = (text or "").strip().replace(" ", " ")
    if not s:
        return None
    neg = False
    if s.endswith("-"):
        neg, s = True, s[:-1]
    if s.startswith("(") and s.endswith(")"):
        neg, s = True, s[1:-1]
    s = re.sub(r"(eur|€|euro)", "", s, flags=re.I)
    s = s.replace(" ", "")
    if s.startswith("-"):
        neg, s = not neg, s[1:]
    elif s.startswith("+"):
        s = s[1:]
    if not re.fullmatch(r"[\d.,']+", s) or not re.search(r"\d", s):
        return None
    s = s.replace("'", "")
    dec = _decimal_sign(s)
    if dec:
        ip, _, fp = s.rpartition(dec)
        ip = re.sub(r"[.,]", "", ip)
        s = f"{ip}.{fp}"
    else:
        s = re.sub(r"[.,]", "", s)
    try:
        v = float(s)
    except ValueError:
        return None
    return round(-v if neg else v, 2)


def parse_date(text: str, order: str = "dmy") -> str | None:
    """ISO-Datum aus 31.01.2026, 31.01.26, 2026-01-31, 31/01/2026 (order "mdy": 01/31/2026). Zeitangaben werden ignoriert."""
    s = (text or "").strip()
    if not s:
        return None
    s = re.split(r"[ T]", s)[0]
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        y, mo, d = (int(x) for x in m.groups())
    else:
        m = re.fullmatch(r"(\d{1,2})[./-](\d{1,2})[./-](\d{2}|\d{4})", s)
        if not m:
            return None
        a, b, y = m.groups()
        y = int(y) + (2000 if len(m.group(3)) == 2 else 0)
        d, mo = (int(b), int(a)) if order == "mdy" else (int(a), int(b))
    try:
        return date(y, mo, d).isoformat()
    except ValueError:
        return None


def _cell(row: list[str], idx: Any) -> str:
    if isinstance(idx, list):
        return " ".join(c for c in (_cell(row, i) for i in idx) if c)
    if idx is None or not isinstance(idx, int) or idx < 0 or idx >= len(row):
        return ""
    return row[idx]


def _counterparty(row: list[str], fields: dict[str, Any], amount: float) -> str:
    """Name der Gegenseite: eigene Spalte, sonst je nach Richtung Empfänger (Ausgabe) oder Auftraggeber (Einnahme)."""
    name = _cell(row, fields.get("counterparty"))
    if not name:
        first, second = ("payee", "payer") if amount < 0 else ("payer", "payee")
        name = _cell(row, fields.get(first)) or _cell(row, fields.get(second))
    return re.sub(r"\s+", " ", name).strip()


def iban_from_bank(account: str, bankcode: str) -> str | None:
    """Deutsche IBAN aus Kontonummer und Bankleitzahl (DE + Prüfziffer + 8 Stellen BLZ + 10 Stellen Konto). Für wenige Banken mit
    Sonderregeln stimmt das Ergebnis nicht; es dient nur dem Abgleich mit eigenen Konten und der Erkennung."""
    a, b = re.sub(r"\D", "", account or ""), re.sub(r"\D", "", bankcode or "")
    if not a or len(a) > 10 or len(b) != 8:
        return None
    bban = b + a.zfill(10)
    check = 98 - int(bban + "131400") % 97  # D=13, E=14, Prüfziffer 00
    return f"DE{check:02d}{bban}"


def _clean_iban(v: str) -> str | None:
    c = re.sub(r"\s+", "", v or "").upper()
    return c if re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", c) else None


def convert(rows: list[list[str]], header_row: int, fields: dict[str, Any], options: dict[str, Any]) -> dict[str, Any]:
    """Zeilen unterhalb der Kopfzeile in Umsätze umwandeln. Gibt {"bookings", "problems", "skipped"} zurück."""
    order = options.get("date_order", "dmy")
    invert = bool(options.get("invert"))
    out: list[dict[str, Any]] = []
    problems: list[str] = []
    skipped = 0
    pending = 0
    balances: list[float | None] = []
    own: set[str] = set()
    for n, row in enumerate(rows[header_row + 1 :], start=header_row + 2):
        if not any(row):
            continue
        d = parse_date(_cell(row, fields.get("date")), order)
        if d is None:
            skipped += 1  # Fußzeilen, Zwischensummen u. Ä.
            continue
        if "status" in fields and any(p in fold(_cell(row, fields["status"])) for p in PENDING):
            pending += 1
            continue
        amount: float | None = None
        if "amount" in fields:
            amount = parse_amount(_cell(row, fields["amount"]))
            if amount is not None and "sign" in fields:
                mark = fold(_cell(row, fields["sign"]))
                if mark[:1] in ("s", "d"):  # Soll / Debit
                    amount = -abs(amount)
                elif mark[:1] in ("h", "c"):  # Haben / Credit
                    amount = abs(amount)
        else:
            debit = parse_amount(_cell(row, fields.get("debit"))) if "debit" in fields else None
            credit = parse_amount(_cell(row, fields.get("credit"))) if "credit" in fields else None
            if debit is not None or credit is not None:
                amount = round(abs(credit or 0.0) - abs(debit or 0.0), 2)
        if amount is None:
            problems.append(f"Zeile {n}: Betrag nicht lesbar ({_cell(row, fields.get('amount', fields.get('debit', fields.get('credit'))))!r})")
            continue
        if invert:
            amount = -amount
        valuta = parse_date(_cell(row, fields.get("valuta")), order) or d
        b = {
            "date": d,
            "valuta": valuta,
            "amount": amount,
            "type": re.sub(r"\s+", " ", _cell(row, fields.get("type"))).strip(),
            "counterparty": _counterparty(row, fields, amount),
            "purpose": re.sub(r"\s+", " ", _cell(row, fields.get("purpose"))).strip(),
            "iban": _clean_iban(_cell(row, fields.get("iban")))
            or iban_from_bank(_cell(row, fields.get("account")), _cell(row, fields.get("bankcode"))),
        }
        b["key"] = booking_key(b)
        out.append(b)
        if "own_iban" in fields:
            mine = _clean_iban(_cell(row, fields["own_iban"]))
            if mine:
                own.add(mine)
        if "balance" in fields:
            bal = parse_amount(_cell(row, fields["balance"]))
            balances.append(None if bal is None else (-bal if invert else bal))
    res = {"bookings": out, "problems": problems, "skipped": skipped, "pending": pending, "own_iban": next(iter(own)) if len(own) == 1 else None,
           "own_ibans": len(own)}
    res.update(_saldo_check(out, balances))
    return res


def _saldo_check(bookings: list[dict[str, Any]], balances: list[float | None]) -> dict[str, Any]:
    """Saldospalte Zeile für Zeile prüfen (T-110): Stand nach Buchung = Stand davor + Betrag. Die Reihenfolge der Datei (neueste zuerst oder
    zuletzt) wird erkannt, indem beide ausprobiert werden. Ohne durchgehende Saldospalte: opening/closing/saldo_ok None."""
    empty = {"opening": None, "closing": None, "saldo_ok": None}
    if not bookings or len(balances) != len(bookings) or any(b is None for b in balances):
        return empty
    pairs = list(zip((b["amount"] for b in bookings), balances))
    for seq in (pairs, pairs[::-1]):
        if all(abs(seq[i - 1][1] + seq[i][0] - seq[i][1]) < 0.005 for i in range(1, len(seq))):
            return {"opening": round(seq[0][1] - seq[0][0], 2), "closing": seq[-1][1], "saldo_ok": True}
    seq = pairs if bookings[0]["date"] <= bookings[-1]["date"] else pairs[::-1]
    return {"opening": round(seq[0][1] - seq[0][0], 2), "closing": seq[-1][1], "saldo_ok": False}


LISTING_MAX = 300


def listing(bookings: list[dict[str, Any]]) -> list[list[Any]]:
    """Alle erkannten Umsätze für die Vorschau im Dialog: [Datum, Betrag, Text] (Text: Art, Gegenseite, Zweck; gekürzt)."""
    out = []
    for b in bookings[:LISTING_MAX]:
        text = " · ".join(x for x in (b.get("type"), b.get("counterparty"), b.get("purpose")) if x)
        out.append([b["date"], b["amount"], text[:90]])
    return out


def analyse(data: bytes, mapping: dict[str, Any] | None = None, profiles: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Eine CSV-Datei untersuchen. `mapping` ({"fields": {...}, "options": {...}}) überschreibt die automatische Erkennung;
    ohne `mapping` wird ein gespeichertes Profil mit gleicher Kopfzeile bevorzugt (`profiles`)."""
    text, enc = decode_text(data)
    if "\x00" in text:
        return {"ok": False, "error": "Das ist keine Textdatei (CSV)."}
    delim = (mapping or {}).get("delimiter") or sniff_delimiter(text)
    rows = read_rows(text, delim)
    hrow = find_header(rows)
    if hrow is None:
        return {"ok": False, "error": "Keine Kopfzeile mit Datum und Betrag gefunden. Bitte die Spalten von Hand zuordnen.", "delimiter": delim, "rows": rows[:12]}
    header = rows[hrow]
    detected = detect_mapping(header)
    source = "auto"
    fields, options = dict(detected), {"date_order": "dmy", "invert": False}
    sig = [fold(h) for h in header]
    for prof in profiles or []:
        if prof.get("header") == sig:
            fields, options, source = dict(prof["fields"]), {**options, **prof.get("options", {})}, "profil"
            break
    if mapping and mapping.get("fields") is not None:
        fields = {k: v for k, v in mapping["fields"].items() if v not in (None, "", -1)}
        options = {**options, **mapping.get("options", {})}
        source = "manuell"
    problems: list[str] = []
    if "date" not in fields:
        problems.append("Es ist keine Spalte für das Buchungsdatum zugeordnet.")
    if not any(f in fields for f in REQUIRED_ANY):
        problems.append("Es ist keine Spalte für den Betrag (oder Soll/Haben) zugeordnet.")
    for extra in ("own_iban", "balance"):  # Eigene IBAN und Saldo auch bei gemerkten Profilen nutzen (T-110)
        if extra not in fields and extra in detected and detected[extra] not in fields.values():
            fields[extra] = detected[extra]
    conv = {"bookings": [], "problems": [], "skipped": 0, "pending": 0, "own_iban": None, "own_ibans": 0, "opening": None, "closing": None, "saldo_ok": None}
    if not problems:
        conv = convert(rows, hrow, fields, options)
        problems += conv["problems"][:10]
        if len(conv["problems"]) > 10:
            problems.append(f"… und {len(conv['problems']) - 10} weitere Zeilen mit nicht lesbarem Betrag")
        if not conv["bookings"] and not conv["problems"]:
            problems.append("Keine Umsätze gefunden.")
    bk = conv["bookings"]
    return {
        "ok": not problems,
        "problems": problems,
        "encoding": enc,
        "delimiter": delim,
        "header_row": hrow,
        "columns": header,
        "fields": fields,
        "options": options,
        "mapping_source": source,
        "signature": sig,
        "preview": rows[hrow + 1 : hrow + 6],
        "count": len(bk),
        "listing": listing(bk),
        "skipped": conv["skipped"],
        "pending": conv["pending"],
        "own_iban": conv["own_iban"],
        "own_ibans": conv["own_ibans"],
        "opening": conv["opening"],
        "closing": conv["closing"],
        "saldo_ok": conv["saldo_ok"],
        "von": min((b["date"] for b in bk), default=None),
        "bis": max((b["date"] for b in bk), default=None),
        "summe": round(sum(b["amount"] for b in bk), 2),
        "bookings": bk,
    }


def build_import(
    files: list[tuple[str, bytes]],
    mapping: dict[str, Any] | None = None,
    existing: dict[str, Any] | None = None,
    profiles: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """CSV-Dateien (Name, Bytes) prüfen und zu einer Importdatei zusammenführen (wie `bankstatement.build_import`).

    Salden gibt es in CSV-Exporten meist nicht: "saldo_ok"/"anschluss_ok" sind None (nicht geprüft). Bei Problemen wird nichts
    zusammengeführt (payload None). `analysis` enthält Spalten, Zuordnung und Vorschau der ersten Datei für die Oberfläche.
    """
    problems: list[str] = []
    hinweise: list[str] = []
    reports: list[dict[str, Any]] = []
    bookings: list[dict[str, Any]] = []
    analysis: dict[str, Any] | None = None
    for name, data in files:
        a = analyse(data, mapping, profiles)
        if analysis is None:
            analysis = {k: v for k, v in a.items() if k != "bookings"}
        if not a.get("ok"):
            problems += [f"{name}: {p}" for p in (a.get("problems") or [a.get("error", "nicht lesbar")])]
            continue
        reports.append({"datei": name, "von": a["von"], "bis": a["bis"], "anzahl": a["count"], "anfangssaldo": a.get("opening"),
                        "endsaldo": a.get("closing"), "saldo_ok": a.get("saldo_ok"), "anschluss_ok": None, "format": "csv", "own_iban": a.get("own_iban")})
        bookings.extend({**x, "datei": name, "own_iban": a.get("own_iban")} for x in a["bookings"])
        if a.get("saldo_ok") is False:
            hinweise.append(f"{name}: Die Saldospalte passt nicht zu den Beträgen (Stand nach Buchung ≠ Stand davor + Betrag). Bitte Datei prüfen.")
        if a.get("own_ibans", 0) > 1:
            hinweise.append(f"{name}: enthält Umsätze mehrerer eigener Konten; das Konto muss von Hand gewählt werden")
        if a.get("pending"):
            hinweise.append(f"{name}: {a['pending']} vorgemerkte Umsätze übersprungen (noch nicht endgültig gebucht, beim nächsten Export dabei)")
    assign_unique_keys(bookings)
    payload = None
    if not problems and reports:
        old_bookings = list((existing or {}).get("bookings", []))
        old_statements = list((existing or {}).get("statements", []))
        have = {b["key"] for b in bookings}
        known = {r["datei"] for r in reports}
        payload = {
            "erstellt": date.today().isoformat(),
            "statements": [r for r in old_statements if r.get("datei") not in known] + reports,
            "bookings": [b for b in old_bookings if b["key"] not in have] + bookings,
        }
    return {"statements": reports, "problems": problems, "hinweise": hinweise, "new": len(bookings), "payload": payload,
            "analysis": analysis, "format": "csv"}
