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

HEAD = re.compile(r"^(\d{2})\.(\d{2})\.\s+(\d{2})\.(\d{2})\.\s+(.+?)\s+([\d.]+,\d{2})\s+([SH])$")
BALANCE_OLD = re.compile(r"alter\s+Kontostand\s+vom\s+(\d{2})\.(\d{2})\.(\d{4})")
BALANCE_NEW = re.compile(r"neuer\s+Kontostand\s+vom\s+(\d{2})\.(\d{2})\.(\d{4})\s+([\d.]+,\d{2})\s+([SH])")
AMOUNT_LINE = re.compile(r"^([\d.]+,\d{2})\s+([SH])$")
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
    iban: str = ""  # eigene IBAN aus dem Kopf des Auszugs (leer, wenn nicht lesbar)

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


OWN_IBAN = re.compile(r"IBAN:\s*([A-Z]{2}\d{2}(?:\s*[A-Z0-9]{2,4}){3,8})\s+BIC")


def _own_iban(text: str, stop: re.Pattern[str]) -> str:
    """Eigene IBAN aus dem Kopf des Auszugs (vor dem Anfangssaldo), z. B. "IBAN: DE41 7606 ... BIC: ...". Leer, wenn nicht gefunden."""
    head = text
    m = stop.search(text)
    if m:
        head = text[: m.start()]
    for hm in OWN_IBAN.finditer(head):
        compact = re.sub(r"\s+", "", hm.group(1))
        size = IBAN_LEN.get(compact[:2])
        if size and len(compact) == size:
            return compact
    return ""


def parse_statement(text: str) -> Statement:
    st = Statement()
    st.iban = _own_iban(text, BALANCE_OLD)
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
    st.iban = _own_iban(text, SP_OPEN)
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


# --- Layout "Umsatzliste" (T-110): Umsatz-Export eines Kontos aus dem Online-Banking (PDF), kein Kontoauszug. Kopf "Filterparameter TT.MM.JJJJ - TT.MM.JJJJ ...",
# "EUR+921,71(Endsaldo)" und am Ende "EUR+7.796,18(Startsaldo)"; je Umsatz: Gegenseite, IBAN, Zweck, Betrag mit Vorzeichen ("+11,75 EUR"), Datum.
UL_FILTER = re.compile(r"Filterparameter\s+(\d{2})\.(\d{2})\.(\d{4})\s*-\s*(\d{2})\.(\d{2})\.(\d{4})")
UL_END = re.compile(r"EUR\s*([+-]?[\d.]+,\d{2})\s*\(Endsaldo\)")
UL_START = re.compile(r"EUR\s*([+-]?[\d.]+,\d{2})\s*\(Startsaldo\)")
UL_AMOUNT = re.compile(r"^\s*([+-])([\d.]+,\d{2})\s*EUR\s*$")
UL_DATE = re.compile(r"^(\d{2})\.(\d{2})\.(\d{4})$")
UL_IBAN = re.compile(r"^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$")
UL_NOISE = re.compile(r"^(Filterparameter\b|EUR\s*[+-]?[\d.]+,\d{2}\s*\((End|Start)saldo\)|BIC\s+\S+\s+Datum\b|IBAN\s+\S+\s+Uhrzeit\b|Kontoinhaber\b.*Abgefragt von|Umsätze$|Seite \d+ von \d+|Kundenportale)")


def is_umsatzliste(text: str) -> bool:
    return bool(UL_FILTER.search(text) and UL_END.search(text))


def _ul_money(token: str) -> float:
    return round(float(token.replace(".", "").replace(",", ".")), 2)


def parse_umsatzliste(text: str) -> Statement:
    """Umsatz-Export als PDF lesen. Anfangssaldo = Startsaldo, Endsaldo = Endsaldo des Exports (Stand zum Abruf), Zeitraum aus dem Filter."""
    st = Statement()
    mf = UL_FILTER.search(text)
    if mf:
        st.opening_date = f"{mf.group(3)}-{mf.group(2)}-{mf.group(1)}"
        st.closing_date = f"{mf.group(6)}-{mf.group(5)}-{mf.group(4)}"
    me, ms = UL_END.search(text), UL_START.search(text)
    if me:
        st.closing = _ul_money(me.group(1).lstrip("+"))
        st.closing = -abs(st.closing) if me.group(1).startswith("-") else st.closing
    if ms:
        st.opening = _ul_money(ms.group(1).lstrip("+"))
        st.opening = -abs(st.opening) if ms.group(1).startswith("-") else st.opening
    mi = re.search(r"^IBAN\s+([A-Z]{2}\d{2}[A-Z0-9]{11,30})\s+Uhrzeit", text, re.M)
    st.iban = mi.group(1) if mi else ""
    block: list[str] = []
    amount: float | None = None
    for raw in text.splitlines():
        s = raw.strip()
        if not s or UL_NOISE.match(s):
            continue
        ma = UL_AMOUNT.match(raw)
        if ma:
            amount = _ul_money(ma.group(2)) * (-1 if ma.group(1) == "-" else 1)
            continue
        md = UL_DATE.match(s)
        if md and amount is not None:
            day = f"{md.group(3)}-{md.group(2)}-{md.group(1)}"
            name = block[0] if block else ""
            rest = block[1:]
            iban = rest[0] if rest and UL_IBAN.match(rest[0]) else None
            if iban:
                rest = rest[1:]
            b = {"date": day, "valuta": day, "amount": round(amount, 2), "type": "Umsatz", "counterparty": name,
                 "purpose": re.sub(r"\s+", " ", " ".join(rest)).strip(), "iban": iban or _iban(rest)}
            b["key"] = booking_key(b)
            st.bookings.append(b)
            block, amount = [], None
            continue
        block.append(s)
    st.bookings.reverse()  # der Export steht absteigend, intern aufsteigend wie bei Auszügen
    return st


# Erkannte Layouts: (Kennung, Anzeigename, Erkennung, Parser). Neue Layouts hier ergänzen (siehe CONTRIBUTING).
LAYOUTS = (
    ("vr", "VR-Bank", lambda t: bool(BALANCE_OLD.search(t)), parse_statement),
    ("sparkasse", "Sparkasse", is_sparkasse, parse_sparkasse),
    ("umsatzliste", "Umsatzliste", is_umsatzliste, parse_umsatzliste),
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


def _de(value: float) -> str:
    """Betrag mit deutschem Dezimalkomma für Hinweistexte."""
    return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def build_import(
    files: list[tuple[str, str]],
    existing: dict[str, Any] | None = None,
    last: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Auszüge (Name, Text) prüfen und zu einer Importdatei zusammenführen.

    Streng: Jeder Auszug muss auf den Cent aufgehen (Salden in sich stimmig); sonst wird nichts zusammengeführt (payload None).
    Eine Lücke in der Kette (Anfangssaldo passt nicht zum Endsaldo des vorherigen Auszugs, vermutlich fehlt ein Auszug) lehnt nicht mehr ab (T-113):
    sie wird als Hinweis und in `luecken` gemeldet (`anschluss_ok` False), die Auszüge werden importiert. Dateien, die gar kein bekanntes Kontoauszug-Layout haben, werden dagegen übersprungen und in `skipped`
    gemeldet (T-087); die übrigen Dateien laufen normal durch. Sind alle Dateien unlesbar, bleibt es bei der Ablehnung. `last` ({"date", "closing"}) ist der zuletzt importierte Auszug und erzeugt
    nur Hinweise (Lücke bei einem fehlenden Monat). `existing` ist eine noch nicht importierte Importdatei und wird ergänzt.
    """
    problems: list[str] = []
    hinweise: list[str] = []
    parsed: list[tuple[str, Statement]] = []
    skipped: list[dict[str, str]] = []
    for name, text in files:
        layout, st = parse_any(text)
        if layout is not None and st.bookings and (not st.opening_date or not st.closing_date):
            # Layout erkannt, aber ein Saldo fehlt: das ist kein unbekanntes Layout (T-101), sondern ein Lesefehler.
            fehlt = "Endsaldo" if st.opening_date else "Anfangssaldo"
            skipped.append({"datei": name, "grund": f"{fehlt} nicht gefunden"})
            continue
        if layout is None or not st.bookings or not st.opening_date or not st.closing_date:
            skipped.append({"datei": name, "grund": UNKNOWN_LAYOUT_SHORT})
            continue
        st.layout = layout
        parsed.append((name, st))
    if skipped and not parsed:
        problems += [f"{s['datei']}: {UNKNOWN_LAYOUT}" for s in skipped]
    else:
        hinweise += [f"{s['datei']}: übersprungen ({s['grund']})" for s in skipped]
    parsed.sort(key=lambda x: (x[1].opening_date, x[1].closing_date))
    # Ketten je Konto (T-104): Zuordnung über die eigene IBAN im Auszug; ohne IBAN über die Salden (Endsaldo = Anfangssaldo des nächsten).
    chains: list[dict[str, Any]] = []
    periods: list[tuple[str, Statement]] = []  # Umsatz-Exporte (T-110): beliebiger Zeitraum, kein Anschluss an Auszüge
    for name, st in parsed:
        if st.layout == "umsatzliste":
            periods.append((name, st))
            continue
        chain = next((c for c in chains if st.iban and c["iban"] == st.iban), None)
        if chain is None and not st.iban:
            chain = next((c for c in chains if abs(c["tail"].closing - st.opening) < 0.005 and c["tail"].closing_date <= st.opening_date), None)
            if chain is None and len(chains) == 1:  # nur ein Konto bekannt: eine Lücke ist eine Lücke, kein zweites Konto
                chain = chains[0]
        if chain is None and st.iban:  # IBAN neu: ohne IBAN gelesene Kette übernehmen, wenn die Salden passen
            chain = next((c for c in chains if not c["iban"] and abs(c["tail"].closing - st.opening) < 0.005), None)
            if chain is not None:
                chain["iban"] = st.iban
        if chain is None:
            chain = {"iban": st.iban, "tail": None, "items": []}
            chains.append(chain)
        chain["items"].append((name, st))
        chain["tail"] = st
    multi = len(chains) > 1
    reports: list[dict[str, Any]] = []
    bookings: list[dict[str, Any]] = []
    luecken: list[dict[str, Any]] = []
    for n, chain in enumerate(chains, 1):
        label = f" (Konto …{chain['iban'][-10:]})" if chain["iban"] else (f" (Kette {n})" if multi else "")
        prev: Statement | None = None
        for name, st in chain["items"]:
            diff = st.check()
            ok = abs(diff) < 0.005
            link = prev is None or abs(prev.closing - st.opening) < 0.005
            if not ok:
                problems.append(f"{name}: Saldo weicht um {diff:+.2f} EUR ab")
            if not link and prev is not None:
                hinweise.append(f"{name}: Lücke in der Kette{label}: Der Anfangssaldo ({_de(st.opening)}) passt nicht zum Endsaldo ({_de(prev.closing)}) des vorherigen Auszugs "
                                f"(bis {prev.closing_date}). Vermutlich fehlt ein Auszug zwischen {prev.closing_date} und {st.opening_date}; er lässt sich später nachimportieren.")
                luecken.append({"datei": name, "konto": chain["iban"] or None, "kette": n if multi else None, "von": prev.closing_date, "bis": st.opening_date,
                                "endsaldo_vorher": prev.closing, "anfangssaldo": st.opening})
            if prev is None and last and not multi:
                if st.opening_date == last.get("date") and abs(last.get("closing", 0) - st.opening) >= 0.005:
                    hinweise.append(f"{name}: Anfangssaldo passt nicht zum Endsaldo des zuletzt importierten Auszugs ({last['date']})")
                elif st.opening_date > last.get("date", ""):
                    hinweise.append(f"{name}: Zwischen dem zuletzt importierten Auszug (bis {last['date']}) und diesem (ab {st.opening_date}) fehlt vermutlich ein Auszug")
            reports.append({"datei": name, "von": st.opening_date, "bis": st.closing_date, "anzahl": len(st.bookings),
                            "anfangssaldo": st.opening, "endsaldo": st.closing, "saldo_ok": ok, "anschluss_ok": link, "layout": st.layout,
                            "own_iban": chain["iban"] or None, "kette": n if multi else None})
            bookings.extend({**x, "datei": name, "own_iban": chain["iban"] or None} for x in st.bookings)
            prev = st
    for name, st in periods:
        diff = st.check()
        if abs(diff) >= 0.005:
            problems.append(f"{name}: Saldo weicht um {diff:+.2f} EUR ab")
        reports.append({"datei": name, "von": st.opening_date, "bis": st.closing_date, "anzahl": len(st.bookings), "anfangssaldo": st.opening,
                        "endsaldo": st.closing, "saldo_ok": abs(diff) < 0.005, "anschluss_ok": None, "layout": st.layout, "format": "pdf",
                        "own_iban": st.iban or None, "kette": None})
        bookings.extend({**x, "datei": name, "own_iban": st.iban or None} for x in st.bookings)
    reports.sort(key=lambda r: (r["von"], r["datei"]))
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
        if luecken:
            payload["luecken"] = luecken
    return {"statements": reports, "problems": problems, "hinweise": hinweise, "skipped": skipped, "luecken": luecken, "new": len(bookings), "payload": payload}
