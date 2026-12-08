"""Strukturierte Kontoauszugsformate: CAMT.053 (ISO-20022-XML) und MT940 (SWIFT-Text) (T-028).

Ohne Home-Assistant-Abhängigkeit und ohne neue Pakete (nur Standardbibliothek). Beide Formate liefern Umsätze in derselben Form wie
`bankstatement`/`csvimport` ({"date", "valuta", "amount", "type", "counterparty", "purpose", "iban", "key"}) und zusätzlich Anfangs- und
Endsaldo, daher gilt wie beim PDF die strenge Saldenprüfung (Anfangssaldo + Umsätze = Endsaldo, auf den Cent).

Sicherheit: Die Datei wird nur lokal verarbeitet. XML mit Dokumenttyp-/Entity-Deklarationen wird abgelehnt (Schutz vor Entity-Bomben).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from .bankstatement import assign_unique_keys, booking_key

MAX_BYTES = 10 * 1024 * 1024
UNKNOWN = ("Das Format wurde nicht erkannt. Erwartet wird CAMT.053 (XML) oder MT940 (Text). Alternativ den Auszug als CSV exportieren.")


@dataclass
class Account:
    """Ein Konto mit Auszug aus einer Datei: Salden (falls vorhanden) und Umsätze."""

    iban: str = ""
    opening: float | None = None
    opening_date: str | None = None
    closing: float | None = None
    closing_date: str | None = None
    bookings: list[dict[str, Any]] = field(default_factory=list)
    pending: int = 0
    merged: bool = False

    def check(self) -> float | None:
        """Abweichung zwischen Endsaldo und Anfangssaldo + Umsätze (None, wenn Salden fehlen)."""
        if self.opening is None or self.closing is None:
            return None
        return round(self.opening + sum(b["amount"] for b in self.bookings) - self.closing, 2)


def decode(data: bytes) -> str:
    """Text einer Datei: UTF-8 (mit oder ohne BOM), sonst Windows-1252 (alte MT940-Dateien)."""
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1", "replace")


def detect(data: bytes) -> str | None:
    """"camt053", "mt940" oder None (Format nicht erkannt)."""
    head = data[:4096]
    text = decode(head)
    if "<" in text and ("camt.053" in text or "camt.052" in text or "BkToCstmrStmt" in text or "BkToCstmrAcctRpt" in text or "<Stmt" in text or "<Document" in text):
        return "camt053"
    if re.search(r"^\s*:20:", decode(data[:20000]), re.M) and re.search(r"^\s*:6[02][FM]:", decode(data), re.M):
        return "mt940"
    return None


def _num(text: str) -> float:
    return round(float(text.strip().replace(" ", "").replace(",", ".")), 2)


def _iso(day: str | None) -> str | None:
    """"2026-11-03" oder "2026-11-03T10:00:00" -> "2026-11-03"."""
    if not day:
        return None
    day = day.strip()[:10]
    try:
        date.fromisoformat(day)
    except ValueError:
        return None
    return day


# ------------------------------------------------------------------ CAMT.053

def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _child(el: ET.Element | None, *path: str) -> ET.Element | None:
    for name in path:
        if el is None:
            return None
        el = next((c for c in el if _local(c.tag) == name), None)
    return el


def _children(el: ET.Element | None, name: str) -> list[ET.Element]:
    return [] if el is None else [c for c in el if _local(c.tag) == name]


def _text(el: ET.Element | None, *path: str) -> str:
    t = _child(el, *path)
    return (t.text or "").strip() if t is not None and t.text else ""


def _all_text(el: ET.Element | None, name: str) -> list[str]:
    """Alle Nachkommen mit diesem Namen (ohne Namensraum), Text bereinigt."""
    if el is None:
        return []
    return [(e.text or "").strip() for e in el.iter() if _local(e.tag) == name and (e.text or "").strip()]


def _balance(stmt: ET.Element, codes: tuple[str, ...]) -> tuple[float, str | None] | None:
    for bal in _children(stmt, "Bal"):
        code = _text(bal, "Tp", "CdOrPrtry", "Cd")
        if code in codes:
            amt = _child(bal, "Amt")
            if amt is None or not (amt.text or "").strip():
                continue
            value = _num(amt.text)
            if _text(bal, "CdtDbtInd") == "DBIT":
                value = -value
            return value, _iso(_text(bal, "Dt", "Dt") or _text(bal, "Dt", "DtTm"))
    return None


def parse_camt053(data: bytes) -> list[Account]:
    """CAMT.053-Datei -> Konten mit Salden und Umsätzen. Wirft ValueError bei ungültigem oder unsicherem XML."""
    if len(data) > MAX_BYTES:
        raise ValueError("Datei zu groß (mehr als 10 MB)")
    head = decode(data[:200000])
    if re.search(r"<!DOCTYPE|<!ENTITY", head, re.I):
        raise ValueError("Die XML-Datei enthält eine Dokumenttyp-Deklaration und wird aus Sicherheitsgründen nicht gelesen")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as err:
        raise ValueError(f"Kein gültiges XML ({err})") from None
    stmts = [e for e in root.iter() if _local(e.tag) in ("Stmt", "Rpt")]  # CAMT.053 = Stmt, CAMT.052 (Tagesumsätze, T-110) = Rpt
    if not stmts:
        raise ValueError("Keine Kontoauszüge (Stmt) und keine Umsatzberichte (Rpt) in der Datei gefunden")
    accounts: list[Account] = []
    for st in stmts:
        acc = Account(iban=_text(st, "Acct", "Id", "IBAN") or _text(st, "Acct", "Id", "Othr", "Id"))
        opening = _balance(st, ("OPBD", "PRCD"))
        closing = _balance(st, ("CLBD",))
        if opening:
            acc.opening, acc.opening_date = opening
        if closing:
            acc.closing, acc.closing_date = closing
        for entry in _children(st, "Ntry"):
            status = _text(entry, "Sts") or _text(entry, "Sts", "Cd")
            if status and status not in ("BOOK", "BOOKED"):
                acc.pending += 1
                continue
            amt = _child(entry, "Amt")
            if amt is None or not (amt.text or "").strip():
                continue
            value = _num(amt.text)
            credit = _text(entry, "CdtDbtInd") == "CRDT"
            if _text(entry, "RvslInd").lower() == "true":  # Storno: umgekehrte Richtung
                credit = not credit
            amount = value if credit else -value
            booked = _iso(_text(entry, "BookgDt", "Dt") or _text(entry, "BookgDt", "DtTm"))
            if booked is None:
                continue
            valuta = _iso(_text(entry, "ValDt", "Dt") or _text(entry, "ValDt", "DtTm")) or booked
            # Gegenseite: bei Gutschrift der Auftraggeber, bei Lastschrift der Empfänger
            party, acct = ("Dbtr", "DbtrAcct") if credit else ("Cdtr", "CdtrAcct")
            details = _children(_child(entry, "NtryDtls"), "TxDtls")
            first = details[0] if details else None
            name = _text(first, "RltdPties", party, "Nm") or _text(first, "RltdPties", party, "Pty", "Nm")
            iban = _text(first, "RltdPties", acct, "Id", "IBAN") or None
            purpose_parts = []
            for d in details:
                purpose_parts += _all_text(_child(d, "RmtInf"), "Ustrd")
                if not purpose_parts:
                    purpose_parts += _all_text(_child(d, "RmtInf"), "Ref")
            extra = _text(entry, "AddtlNtryInf")
            if not purpose_parts and extra:
                purpose_parts = [extra]
            kind = _text(entry, "BkTxCd", "Prtry", "Cd") or _text(entry, "BkTxCd", "Domn", "Cd") or extra or "Umsatz"
            purpose = re.sub(r"\s+", " ", " ".join(purpose_parts)).strip()[:400]
            booking = {"date": booked, "valuta": valuta, "amount": round(amount, 2), "type": kind[:60],
                       "counterparty": re.sub(r"\s+", " ", name)[:70], "purpose": purpose, "iban": iban}
            booking["key"] = booking_key(booking)
            acc.bookings.append(booking)
        accounts.append(acc)
    return accounts


# ------------------------------------------------------------------ MT940

TAG = re.compile(r"^:(\d{2}[A-Z]?):(.*)$")
IBAN_RX = re.compile(r"\b([A-Z]{2}\d{2}[A-Z0-9]{11,30})\b")


def iban_from_account(blz: str, number: str, country: str = "DE") -> str:
    """Deutsche IBAN aus Bankleitzahl (8 Stellen) und Kontonummer (bis 10 Stellen), z. B. MT940 `:25:76069559/0002670259`. Sonst leer."""
    blz, number = re.sub(r"\D", "", blz), re.sub(r"\D", "", number)
    if country != "DE" or len(blz) != 8 or not number or len(number) > 10:
        return ""
    bban = blz + number.zfill(10)
    check = 98 - int(bban + "131400") % 97
    return f"DE{check:02d}{bban}"


def _mt_date(yymmdd: str) -> str:
    """"261103" -> "2026-11-03" (Jahr 00-79 = 2000er, sonst 1900er)."""
    yy = int(yymmdd[:2])
    return f"{2000 + yy if yy < 80 else 1900 + yy}-{yymmdd[2:4]}-{yymmdd[4:6]}"


def _mt_balance(value: str) -> tuple[float, str]:
    """":60F:C261101EUR1234,56" -> (1234.56, "2026-11-01"); D = Soll (negativ)."""
    m = re.match(r"([CD])(\d{6})([A-Z]{3})([\d,]+)", value.strip())
    if not m:
        raise ValueError(f"Saldo nicht lesbar: {value[:30]}")
    amount = _num(m.group(4))
    return (-amount if m.group(1) == "D" else amount), _mt_date(m.group(2))


def _field86(info: str) -> dict[str, Any]:
    """:86:-Mehrzweckfeld. Deutsche Struktur "GVC?00Text?20…?32Name": Unterfelder nach "?nn"; sonst Freitext."""
    flat = re.sub(r"\s*\r?\n", "", info) if "?" in info else re.sub(r"\s*\r?\n\s*", " ", info)
    if not re.search(r"\?\d{2}", flat):
        return {"type": "", "name": "", "purpose": re.sub(r"\s+", " ", flat).strip(), "iban": (IBAN_RX.search(flat) or [None, None])[1]}
    parts: dict[str, str] = {}
    gvc = flat.split("?", 1)[0].strip()
    for m in re.finditer(r"\?(\d{2})([^?]*)", flat):
        parts[m.group(1)] = parts.get(m.group(1), "") + m.group(2)
    purpose = " ".join(parts[k].strip() for k in sorted(parts) if "20" <= k <= "29" or "60" <= k <= "63").strip()
    name = " ".join(parts.get(k, "").strip() for k in ("32", "33")).strip()
    iban = (IBAN_RX.search(purpose) or [None, None])[1]
    return {"type": parts.get("00", "").strip() or gvc, "name": name, "purpose": re.sub(r"\s+", " ", purpose).strip(), "iban": iban}


def parse_mt940(data: bytes) -> list[Account]:
    """MT940-Datei -> Konten mit Salden und Umsätzen. Wirft ValueError bei unbrauchbarem Inhalt."""
    if len(data) > MAX_BYTES:
        raise ValueError("Datei zu groß (mehr als 10 MB)")
    lines: list[tuple[str, str]] = []  # (Tag, Inhalt) mit angehängten Folgezeilen
    for raw in decode(data).replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        m = TAG.match(raw.strip("﻿"))
        if m:
            lines.append((m.group(1), m.group(2)))
        elif raw.strip() == "-" or raw.startswith("-}") or raw.startswith("{") or raw.startswith("}"):
            continue
        elif lines and raw.strip():
            lines[-1] = (lines[-1][0], lines[-1][1] + "\n" + raw.rstrip())
    accounts: list[Account] = []
    cur: Account | None = None
    last: dict[str, Any] | None = None
    for tag, value in lines:
        if tag == "20":
            cur = Account()
            accounts.append(cur)
            last = None
        elif cur is None:
            continue
        elif tag == "25":
            raw25 = value.replace(" ", "").strip()
            m25 = re.match(r"^(\d{8})/(\d{1,10})", raw25)  # BLZ/Kontonummer statt IBAN (T-110): IBAN berechnen
            cur.iban = (IBAN_RX.search(raw25) or [None, ""])[1] or (iban_from_account(m25.group(1), m25.group(2)) if m25 else raw25[:34])
        elif tag in ("60F", "60M"):
            cur.opening, cur.opening_date = _mt_balance(value)
        elif tag in ("62F", "62M"):
            cur.closing, cur.closing_date = _mt_balance(value)
        elif tag == "61":
            m = re.match(r"(\d{6})(\d{4})?(R?[CD])([A-Z])?([\d,]+)([A-Z])([A-Z0-9]{3})([^\n]*)", value.split("\n")[0].strip())
            if not m:
                raise ValueError(f"Umsatzzeile (:61:) nicht lesbar: {value[:40]}")
            value_day = _mt_date(m.group(1))
            booked = value_day
            if m.group(2):  # Buchungstag MMTT, Jahr vom Wertstellungstag (Jahreswechsel beachten)
                year = int(value_day[:4])
                month = int(m.group(2)[:2])
                if month == 12 and int(value_day[5:7]) == 1:
                    year -= 1
                elif month == 1 and int(value_day[5:7]) == 12:
                    year += 1
                booked = f"{year}-{m.group(2)[:2]}-{m.group(2)[2:]}"
            amount = _num(m.group(5))
            sign = m.group(3)
            credit = sign.endswith("C")
            if sign.startswith("R"):  # Storno
                credit = not credit
            last = {"date": booked, "valuta": value_day, "amount": amount if credit else -amount, "type": m.group(7), "counterparty": "",
                    "purpose": "", "iban": None}
            cur.bookings.append(last)
        elif tag == "86" and last is not None:
            f = _field86(value)
            last["counterparty"] = re.sub(r"\s+", " ", f["name"])[:70]
            last["purpose"] = f["purpose"][:400]
            last["iban"] = f["iban"]
            if f["type"]:
                last["type"] = f["type"][:60]
            last = None
    if not accounts:
        raise ValueError("Keine Kontoauszüge (:20:) in der Datei gefunden")
    for acc in accounts:
        for b in acc.bookings:
            b["key"] = booking_key(b)
    return accounts


# ------------------------------------------------------------------ Import

def parse_file(name: str, data: bytes) -> tuple[str, list[Account]]:
    fmt = detect(data)
    if fmt == "camt053":
        return fmt, parse_camt053(data)
    if fmt == "mt940":
        return fmt, parse_mt940(data)
    raise ValueError(UNKNOWN)


def is_structured(files: list[tuple[str, bytes]]) -> bool:
    """Sind alle Dateien CAMT.053 oder MT940 (dann geht der Upload diesen Weg statt über CSV)?"""
    return bool(files) and all(detect(d) is not None for _, d in files)


def merge_blocks(accounts: list[Account], name: str, problems: list[str]) -> list[Account]:
    """Mehrere aufeinanderfolgende Blöcke desselben Kontos (z. B. MT940 mit einem Block je Tag, T-110) zu einem Konto zusammenfassen:
    Anfangssaldo des ersten, Endsaldo des letzten Blocks. Schließt ein Block nicht am vorherigen an, wird das als Problem gemeldet."""
    out: list[Account] = []
    for acc in accounts:
        prev = out[-1] if out else None
        if prev is not None and acc.iban and acc.iban == prev.iban:
            if prev.closing is not None and acc.opening is not None and abs(prev.closing - acc.opening) >= 0.005:
                problems.append(f"{name}: Block ab {acc.opening_date} schließt nicht an den vorherigen an (Konto {acc.iban[-4:]})")
            diff = acc.check()
            if diff is not None and abs(diff) >= 0.005:
                problems.append(f"{name}: Saldo weicht um {diff:+.2f} EUR ab (Block ab {acc.opening_date})")
            prev.bookings += acc.bookings
            prev.pending += acc.pending
            prev.closing, prev.closing_date = acc.closing, acc.closing_date
            prev.merged = True
            continue
        out.append(acc)
    return out


def build_import(files: list[tuple[str, bytes]], existing: dict[str, Any] | None = None) -> dict[str, Any]:
    """CAMT.053-/MT940-Dateien prüfen und zu einer Importdatei zusammenführen (wie `bankstatement.build_import`).

    Streng: Hat eine Datei Anfangs- und Endsaldo, muss sie auf den Cent aufgehen; sonst wird nichts zusammengeführt (payload None).
    Fehlen die Salden, ist `saldo_ok` None (nicht geprüft) und es kommt ein Hinweis. Vorgemerkte Umsätze werden übersprungen.
    Nicht lesbare Dateien und Dateien ohne Umsätze werden übersprungen und in `skipped` gemeldet (T-087); sind alle unlesbar, bleibt es bei der Ablehnung."""
    problems: list[str] = []
    skipped: list[dict[str, str]] = []
    hinweise: list[str] = []
    reports: list[dict[str, Any]] = []
    bookings: list[dict[str, Any]] = []
    for name, data in files:
        try:
            fmt, accounts = parse_file(name, data)
        except ValueError as err:
            skipped.append({"datei": name, "grund": str(err)})
            continue
        accounts = merge_blocks(accounts, name, problems)
        total = 0
        oks: list[bool] = []
        checked = True
        pending = 0
        days: list[str] = []
        opening = closing = own_iban = None
        for acc in accounts:
            diff = acc.check()
            if diff is None:
                checked = False
            elif acc.merged:
                oks.append(abs(diff) < 0.005)  # Block-Salden wurden in merge_blocks einzeln geprüft; hier die Gesamtsumme
                if abs(diff) >= 0.005 and not any(name in p and "Block" in p for p in problems):
                    problems.append(f"{name}: Saldo weicht um {diff:+.2f} EUR ab (Konto {acc.iban[-4:]})")
            else:
                oks.append(abs(diff) < 0.005)
                if abs(diff) >= 0.005:
                    problems.append(f"{name}: Saldo weicht um {diff:+.2f} EUR ab" + (f" (Konto {acc.iban[-4:]})" if acc.iban else ""))
            pending += acc.pending
            total += len(acc.bookings)
            bookings.extend({**x, "datei": name, "own_iban": acc.iban or None} for x in acc.bookings)
            days += [b["date"] for b in acc.bookings]
            if len(accounts) == 1:
                opening, closing = acc.opening, acc.closing
                own_iban = acc.iban or None
        if not total and not pending:
            skipped.append({"datei": name, "grund": "keine Umsätze gefunden"})
            continue
        if not checked:
            hinweise.append(f"{name}: Anfangs- oder Endsaldo fehlt in der Datei, die Salden konnten nicht geprüft werden")
        if pending:
            hinweise.append(f"{name}: {pending} vorgemerkte Umsätze übersprungen (noch nicht endgültig gebucht, beim nächsten Export dabei)")
        if len(accounts) > 1:
            hinweise.append(f"{name}: enthält {len(accounts)} Kontoauszüge; alle Umsätze werden übernommen")
        reports.append({"datei": name, "von": min(days, default=None), "bis": max(days, default=None), "anzahl": total, "anfangssaldo": opening,
                        "endsaldo": closing, "saldo_ok": (all(oks) if oks and checked else None), "anschluss_ok": None, "format": fmt, "layout": fmt, "own_iban": own_iban})
    if skipped and not reports:
        problems += [f"{s['datei']}: {s['grund']}" for s in skipped]
    else:
        hinweise += [f"{s['datei']}: übersprungen ({s['grund']})" for s in skipped]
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
        if skipped:
            payload["skipped_files"] = skipped
    return {"statements": reports, "problems": problems, "hinweise": hinweise, "skipped": skipped, "new": len(bookings), "payload": payload}
