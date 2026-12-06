"""Kontoauszug-Text (VR-Bank, als Rohtext aus dem PDF) in Umsätze umwandeln. Ohne Home-Assistant-Abhängigkeit.

Eingabe ist der Text von `pdftotext -raw` (Reihenfolge des Inhalts im PDF). Pro Buchung steht dort eine Kopfzeile
    "<Bu-Tag> <Wert> <Vorgang> <Betrag> <S|H>"
gefolgt von Empfänger/Auftraggeber und Verwendungszweck. S = Soll (Ausgabe), H = Haben (Einnahme).
Gebucht wird im Format {"date", "valuta", "amount" (negativ = Ausgabe), "type", "counterparty", "purpose", "iban"}.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any

HEAD = re.compile(r"^(\d{2})\.(\d{2})\. (\d{2})\.(\d{2})\. (.+?) ([\d.]+,\d{2}) ([SH])$")
BALANCE_OLD = re.compile(r"alter Kontostand vom (\d{2})\.(\d{2})\.(\d{4})")
BALANCE_NEW = re.compile(r"neuer Kontostand vom (\d{2})\.(\d{2})\.(\d{4}) ([\d.]+,\d{2}) ([SH])")
AMOUNT_LINE = re.compile(r"^([\d.]+,\d{2}) ([SH])$")
PAGE_BREAK = re.compile(r"^(Übertrag auf Blatt|Übertrag von Blatt)")
RULE = re.compile(r"^─{10,}$")
# Seitenkopf/-fuß des PDFs (gehört nicht zum Verwendungszweck, taucht je nach Leseprogramm an anderer Stelle auf)
NOISE_START = re.compile(r"^(erstellt am|Bitte beachten Sie die Hinweise|Kontonummer\b|Bu-Tag$)")
IBAN_LEN = {"DE": 22, "AT": 20, "LU": 20, "FR": 27, "NL": 18, "IE": 22, "ES": 24, "IT": 27, "CH": 21, "BE": 16, "GB": 22, "PL": 28, "CZ": 24, "HR": 21}
MERCHANT_SKIP = re.compile(r"payment gmbh|payone|sg-vr|vr payment", re.I)


def money(text: str, sign: str) -> float:
    value = float(text.replace(".", "").replace(",", "."))
    return round(-value if sign == "S" else value, 2)


@dataclass
class Statement:
    number: str = ""
    opening_date: str = ""
    opening: float = 0.0
    closing_date: str = ""
    closing: float = 0.0
    bookings: list[dict[str, Any]] = field(default_factory=list)
    layout: str = ""

    def check(self) -> float:
        """Abweichung zwischen Endsaldo und Anfangssaldo + Summe der Buchungen (soll 0 sein)."""
        return round(self.opening + sum(b["amount"] for b in self.bookings) - self.closing, 2)


def _clean_type(v: str) -> str:
    return re.sub(r"\s*PN:\d+", "", v).strip()


def _split_counterparty(lines: list[str]) -> tuple[str, str]:
    """Empfänger/Auftraggeber (bei Kartenzahlung der Händler) und Verwendungszweck."""
    if not lines:
        return "", ""
    idx = 0
    if len(lines) > 1 and MERCHANT_SKIP.search(lines[0]):
        idx = 1
    counterparty = lines[idx].strip()
    purpose = " ".join(l.strip() for i, l in enumerate(lines) if i != idx)
    return counterparty, re.sub(r"\s+", " ", purpose).strip()


def _iban(lines: list[str]) -> str | None:
    """IBAN der Gegenseite. Im PDF ist sie oft mitten in der Nummer umgebrochen (auch mit Leerzeichen)."""
    text = " ".join(l.strip() for l in lines)
    for m in re.finditer(r"IBAN:\s*([A-Z]{2})", text):
        tail = text[m.start() + 5 :]
        tail = tail.split("BIC:")[0] if "BIC:" in tail else tail[:60]
        compact = re.sub(r"\s+", "", tail)
        country = compact[:2]
        size = IBAN_LEN.get(country)
        if size and re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]+", compact[:size]) and len(compact[:size]) == size:
            return compact[:size]
    return None


def booking_key(b: dict[str, Any]) -> str:
    """Stabiler Schlüssel einer Buchung (Datum, Betrag, Art, Empfänger, Zweck) für den Duplikat-Abgleich."""
    raw = f'{b["date"]}|{b["amount"]:.2f}|{b["type"]}|{b["counterparty"]}|{b["purpose"]}'
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def parse_statement(text: str) -> Statement:
    st = Statement()
    lines = [l.rstrip() for l in text.splitlines()]
    m = re.search(r"Nr\.\s*\n?(\d+)/(\d{4})", text)
    for i, l in enumerate(lines):
        mo = BALANCE_OLD.search(l)
        if mo:
            st.opening_date = f"{mo.group(3)}-{mo.group(2)}-{mo.group(1)}"
            for nxt in lines[i + 1 : i + 8]:
                am = AMOUNT_LINE.match(nxt.strip())
                if am:
                    st.opening = money(am.group(1), am.group(2))
                    break
        mn = BALANCE_NEW.search(l)
        if mn:
            st.closing_date = f"{mn.group(3)}-{mn.group(2)}-{mn.group(1)}"
            st.closing = money(mn.group(4), mn.group(5))
    closing_year = int(st.closing_date[:4]) if st.closing_date else date.today().year
    closing_month = int(st.closing_date[5:7]) if st.closing_date else 12

    cur: dict[str, Any] | None = None
    block: list[str] = []
    in_entries = False

    def flush() -> None:
        nonlocal cur, block
        if cur is None:
            return
        counterparty, purpose = _split_counterparty(block)
        cur.update({"counterparty": counterparty, "purpose": purpose, "iban": _iban(block)})
        cur["key"] = booking_key(cur)
        st.bookings.append(cur)
        cur, block = None, []

    for line in lines:
        s = line.strip()
        if BALANCE_OLD.search(s):
            in_entries = True
            continue
        if not in_entries:
            continue
        if BALANCE_NEW.search(s) or RULE.match(s):
            flush()
            if BALANCE_NEW.search(s):
                break
            continue
        if PAGE_BREAK.match(s):
            flush()
            continue
        hm = HEAD.match(s)
        if hm:
            flush()
            d, mth, vd, vm, vorgang, amt, sign = hm.groups()
            year = closing_year - 1 if int(mth) > closing_month else closing_year
            vyear = closing_year - 1 if int(vm) > closing_month else closing_year
            cur = {
                "date": f"{year}-{mth}-{d}",
                "valuta": f"{vyear}-{vm}-{vd}",
                "amount": money(amt, sign),
                "type": _clean_type(vorgang),
            }
            block = []
        elif NOISE_START.match(s):
            flush()
        elif cur is not None and s:
            block.append(s)
    flush()
    mnr = re.search(r"Nr\.\s*(\d+)/(\d{4})", text)
    st.number = f"{mnr.group(1)}/{mnr.group(2)}" if mnr else ""
    return st


# --- Layout "Sparkasse": Kopf "Kontostand am TT.MM.JJJJ, Auszug Nr. n", Umsätze als "<Datum> <Buchungsart>", danach
# Verwendungszweck und der Betrag in einer eigenen Zeile (Soll mit "-", Haben ohne Vorzeichen; auch "720,00-" / "1.440,00+").
# Geprüft nur mit einem Demo-Auszug (Layout mit getrennten Spalten Soll/Haben); andere Sparkassen-Layouts können abweichen.
SP_OPEN = re.compile(r"Kontostand am (\d{2})\.(\d{2})\.(\d{4}), Auszug Nr\.\s*(\d+)\s*(-?[\d.]+,\d{2}[+-]?)?\s*$")
SP_CLOSE = re.compile(r"Kontostand am (\d{2})\.(\d{2})\.(\d{4}) um \d{2}:\d{2} Uhr\s*(-?[\d.]+,\d{2}[+-]?)?\s*$")
SP_HEAD = re.compile(r"^(\d{2})\.(\d{2})\.(\d{4})(?: (\d{2})\.(\d{2})\.(\d{4}))? (\S.*)$")
SP_AMOUNT = re.compile(r"^(-?)([\d.]+,\d{2})([+-]?)$")
SP_NOISE = re.compile(r"^(Kontoauszug \d+/\d{4}|Seite \d+ von \d+|Datum\b.*Betrag|Übertrag\b)")


def _sp_money(token: str) -> float | None:
    m = SP_AMOUNT.match(token.strip())
    if not m:
        return None
    value = float(m.group(2).replace(".", "").replace(",", "."))
    return round(-value if (m.group(1) == "-" or m.group(3) == "-") else value, 2)


def is_sparkasse(text: str) -> bool:
    return any(SP_OPEN.search(l.strip()) for l in text.splitlines())


def parse_sparkasse(text: str) -> Statement:
    st = Statement()
    cur: dict[str, Any] | None = None
    block: list[str] = []
    in_entries = False

    def flush(amount: float | None) -> None:
        nonlocal cur, block
        if cur is not None and amount is not None:
            cur["amount"] = amount
            cur.update({"counterparty": "", "purpose": re.sub(r"\s+", " ", " ".join(block)).strip(), "iban": _iban(block)})
            cur["key"] = booking_key(cur)
            st.bookings.append(cur)
        cur, block = None, []

    for raw in text.splitlines():
        s = raw.strip()
        mo = SP_OPEN.search(s)
        if mo and not in_entries:
            in_entries = True
            st.opening_date = f"{mo.group(3)}-{mo.group(2)}-{mo.group(1)}"
            st.number = f"{int(mo.group(4))}"
            if mo.group(5):
                st.opening = _sp_money(mo.group(5)) or 0.0
            continue
        if not in_entries:
            continue
        mc = SP_CLOSE.search(s)
        if mc:
            flush(None)
            st.closing_date = f"{mc.group(3)}-{mc.group(2)}-{mc.group(1)}"
            if mc.group(4):
                st.closing = _sp_money(mc.group(4)) or 0.0
            break
        if not s or SP_NOISE.match(s):
            continue
        if cur is None and not st.bookings and _sp_money(s) is not None and not st.opening:
            st.opening = _sp_money(s) or 0.0  # Anfangssaldo auf eigener Zeile
            continue
        hm = SP_HEAD.match(s)
        if hm:
            flush(None)
            d, mth, y, vd, vm, vy, kind = hm.groups()
            cur = {"date": f"{y}-{mth}-{d}", "valuta": f"{vy}-{vm}-{vd}" if vd else f"{y}-{mth}-{d}", "type": kind.strip()}
            continue
        amt = _sp_money(s)
        if cur is not None and amt is not None:
            flush(amt)
        elif cur is not None:
            block.append(s)
    if st.closing_date:
        st.number = f"{st.number}/{st.closing_date[:4]}" if st.number else ""
    return st


# Erkannte Layouts: (Kennung, Anzeigename, Erkennung, Parser). Neue Layouts hier ergänzen (siehe CONTRIBUTING).
LAYOUTS = (
    ("vr", "VR-Bank", lambda t: bool(BALANCE_OLD.search(t)), parse_statement),
    ("sparkasse", "Sparkasse", is_sparkasse, parse_sparkasse),
)
UNKNOWN_LAYOUT = (
    "Dieses PDF-Layout wird nicht erkannt. PDF-Auszüge sind von Bank zu Bank und sogar zwischen Filialen derselben Bank unterschiedlich "
    "aufgebaut; gelesen werden nur die bekannten Layouts (VR-Banken, Sparkasse mit getrennten Spalten Soll/Haben). "
    "Bitte die Umsätze als CSV aus dem Online-Banking exportieren oder das PDF mit einem Konverter in CSV umwandeln und die CSV hochladen."
)


UNKNOWN_LAYOUT_SHORT = "kein bekanntes Kontoauszug-Layout"


def parse_any(text: str) -> tuple[str | None, Statement]:
    """Layout erkennen und lesen. (Kennung, Auszug); Kennung None, wenn kein bekanntes Layout passt."""
    for key, _name, detect, parse in LAYOUTS:
        if detect(text):
            return key, parse(text)
    return None, Statement()


def assign_unique_keys(bookings: list[dict[str, Any]]) -> None:
    """Identische Umsätze (gleicher Schlüssel) bekommen eine laufende Nummer, damit jeder Schlüssel eindeutig bleibt."""
    seen: dict[str, int] = {}
    for b in bookings:
        n = seen.get(b["key"], 0) + 1
        seen[b["key"]] = n
        if n > 1:
            b["key"] = f'{b["key"]}-{n}'


def pdf_text(data: bytes) -> str:
    """Text eines Kontoauszug-PDFs (pypdf; die PDFs der Bank sind AES-verschlüsselt, daher wird `cryptography` gebraucht)."""
    import io

    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        reader.decrypt("")
    return "\n".join((p.extract_text() or "") for p in reader.pages)


def build_import(
    files: list[tuple[str, str]],
    existing: dict[str, Any] | None = None,
    last: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Auszüge (Name, Text) prüfen und zu einer Importdatei zusammenführen.

    Streng: Jeder Auszug muss auf den Cent aufgehen, mehrere müssen lückenlos aufeinander folgen. Bei Problemen wird
    nichts zusammengeführt (payload None). Dateien, die gar kein bekanntes Kontoauszug-Layout haben, werden dagegen übersprungen und in `skipped`
    gemeldet (T-087); die übrigen Dateien laufen normal durch. Sind alle Dateien unlesbar, bleibt es bei der Ablehnung. `last` ({"date", "closing"}) ist der zuletzt importierte Auszug und erzeugt
    nur Hinweise (Lücke bei einem fehlenden Monat). `existing` ist eine noch nicht importierte Importdatei und wird ergänzt.
    """
    problems: list[str] = []
    hinweise: list[str] = []
    parsed: list[tuple[str, Statement]] = []
    skipped: list[dict[str, str]] = []
    for name, text in files:
        layout, st = parse_any(text)
        if layout is None or not st.bookings or not st.opening_date or not st.closing_date:
            skipped.append({"datei": name, "grund": UNKNOWN_LAYOUT_SHORT})
            continue
        st.layout = layout
        parsed.append((name, st))
    if skipped and not parsed:
        problems += [f"{s['datei']}: {UNKNOWN_LAYOUT}" for s in skipped]
    else:
        hinweise += [f"{s['datei']}: übersprungen ({s['grund']})" for s in skipped]
    parsed.sort(key=lambda x: x[1].opening_date)
    reports: list[dict[str, Any]] = []
    bookings: list[dict[str, Any]] = []
    prev: Statement | None = None
    for name, st in parsed:
        diff = st.check()
        ok = abs(diff) < 0.005
        chain = prev is None or abs(prev.closing - st.opening) < 0.005
        if not ok:
            problems.append(f"{name}: Saldo weicht um {diff:+.2f} EUR ab")
        if not chain:
            problems.append(f"{name}: schließt nicht am vorherigen Auszug an")
        if prev is None and last:
            if st.opening_date == last.get("date") and abs(last.get("closing", 0) - st.opening) >= 0.005:
                hinweise.append(f"{name}: Anfangssaldo passt nicht zum Endsaldo des zuletzt importierten Auszugs ({last['date']})")
            elif st.opening_date > last.get("date", ""):
                hinweise.append(f"{name}: Zwischen dem zuletzt importierten Auszug (bis {last['date']}) und diesem (ab {st.opening_date}) fehlt vermutlich ein Auszug")
        reports.append({"datei": name, "von": st.opening_date, "bis": st.closing_date, "anzahl": len(st.bookings),
                        "anfangssaldo": st.opening, "endsaldo": st.closing, "saldo_ok": ok, "anschluss_ok": chain, "layout": st.layout})
        bookings.extend({**x, "datei": name} for x in st.bookings)
        prev = st
    assign_unique_keys(bookings)
    payload = None
    if not problems:
        old_bookings = list((existing or {}).get("bookings", []))
        old_statements = list((existing or {}).get("statements", []))
        have = {b["key"] for b in bookings}
        known = {r["datei"] for r in reports}
        payload = {
            "erstellt": date.today().isoformat(),
            "statements": [r for r in old_statements if r.get("datei") not in known] + reports,
            "bookings": [b for b in old_bookings if b["key"] not in have] + bookings,
        }
        if skipped:
            payload["skipped_files"] = skipped
    return {"statements": reports, "problems": problems, "hinweise": hinweise, "skipped": skipped, "new": len(bookings), "payload": payload}
