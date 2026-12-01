"""Kurse aus einer CSV-Datei lesen (Rücknahmepreise von Fondsgesellschaften, Börsen- oder Portal-Exporte).

Reine Logik ohne Home-Assistant-Abhängigkeit. Erkennt Trennzeichen, Kopfzeile (auch nach einem Vorspann), Datums- und Kursspalte;
Dezimalkomma und -punkt, Datumsformate wie 31.01.2026, 2026-01-31 oder 01/31/2026. Kurse behalten ihre Nachkommastellen (bis 6).
"""

from __future__ import annotations

import re
from typing import Any

from . import csvimport as ci

DATE_NAMES = ("datum", "date", "stichtag", "bewertungstag", "handelstag", "tag", "day", "time", "zeit")
# Reihenfolge = Vorrang. "Ausgabepreis" (inkl. Aufschlag) ist absichtlich nicht dabei.
PRICE_NAMES = (
    "ruecknahmepreis", "rucknahmepreis", "rcknahmepreis", "redemptionprice", "nav", "nettoinventarwert", "anteilspreis", "schlusskurs",
    "closingprice", "close", "adjclose", "schluss", "kurs", "preis", "price", "last", "letzter", "wert", "value",
)
MAX_PRICE_DECIMALS = 6
MAX_ROWS = 20000


def parse_price(text: str) -> float | None:
    """Kurs aus "1.234,5678", "88.1", "88,10 EUR"; None, wenn nicht lesbar oder nicht positiv."""
    s = (text or "").strip().replace(" ", " ")
    s = re.sub(r"(eur|€|euro|chf|usd|\$|gbp|£)", "", s, flags=re.I).replace(" ", "").replace("'", "")
    if not s or not re.fullmatch(r"\d[\d.,]*", s):
        return None
    dec = ci._decimal_sign(s)
    if dec:
        ip, _, fp = s.rpartition(dec)
        s = f"{re.sub(r'[.,]', '', ip)}.{fp}"
    else:
        s = re.sub(r"[.,]", "", s)
    try:
        v = float(s)
    except ValueError:
        return None
    return round(v, MAX_PRICE_DECIMALS) if v > 0 else None


def _find_header(rows: list[list[str]]) -> tuple[int, int, int] | None:
    """(Kopfzeile, Datumsspalte, Kursspalte) anhand der Spaltennamen."""
    for i, row in enumerate(rows[: ci.MAX_PREAMBLE]):
        folded = [ci.fold(c) for c in row]
        dcol = next((j for j, c in enumerate(folded) if c in DATE_NAMES), None)
        if dcol is None:
            continue
        for name in PRICE_NAMES:
            pcol = next((j for j, c in enumerate(folded) if j != dcol and (c == name or (len(name) >= 4 and name in c) and "ausgabe" not in c)), None)
            if pcol is not None:
                return i, dcol, pcol
    return None


def _guess_columns(rows: list[list[str]]) -> tuple[int, int, int] | None:
    """Ohne Kopfzeile: erste Spalte mit Datumswerten und die nächste mit Zahlen."""
    sample = [r for r in rows[:30] if r]
    for dcol in range(max((len(r) for r in sample), default=0)):
        if sample and sum(1 for r in sample if len(r) > dcol and ci.parse_date(r[dcol])) >= max(1, len(sample) * 0.7):
            for pcol in range(len(sample[0])):
                if pcol != dcol and sum(1 for r in sample if len(r) > pcol and parse_price(r[pcol])) >= max(1, len(sample) * 0.7):
                    return -1, dcol, pcol
    return None


def summarize(res: dict[str, Any], known: dict[str, float]) -> dict[str, Any]:
    """Zusammenfassung für Probelauf und Ergebnis: Spalten, Zeitraum, neue und geänderte Tage gegenüber den vorhandenen Kursen."""
    prices = res["prices"]
    return {
        "headers": res["headers"], "date_col": res["date_col"], "price_col": res["price_col"], "count": res["count"],
        "first": res["first"], "last": res["last"], "skipped": res["skipped"],
        "neu": sum(1 for x in prices if x not in known),
        "geaendert": sum(1 for x, v in prices.items() if x in known and known[x] != v),
        "beispiele": [[x, prices[x]] for x in sorted(prices)[-3:]],
    }


def parse(text: str, date_col: int | None = None, price_col: int | None = None, date_order: str = "dmy") -> dict[str, Any]:
    """Liest Kurse. Ergebnis: {ok, prices {Datum: Kurs}, count, first, last, skipped, headers, date_col, price_col, delimiter, problems}."""
    text = (text or "").lstrip("﻿")
    out: dict[str, Any] = {"ok": False, "prices": {}, "count": 0, "first": None, "last": None, "skipped": 0, "headers": [],
                           "date_col": None, "price_col": None, "delimiter": None, "problems": []}
    if not text.strip():
        out["problems"].append("Die Datei ist leer.")
        return out
    delim = ci.sniff_delimiter(text)
    rows = ci.read_rows(text, delim)
    out["delimiter"] = delim
    found = _find_header(rows) or _guess_columns(rows)
    header = -1
    if found:
        header, dcol, pcol = found
    else:
        dcol, pcol = date_col, price_col
    if date_col is not None:
        dcol = date_col
    if price_col is not None:
        pcol = price_col
    if header >= 0:
        out["headers"] = rows[header]
    elif rows:
        out["headers"] = [f"Spalte {i + 1}" for i in range(max(len(r) for r in rows[:30]))]
    if dcol is None or pcol is None:
        out["problems"].append("Datums- und Kursspalte wurden nicht erkannt. Bitte im Dialog zuordnen.")
        return out
    out["date_col"], out["price_col"] = dcol, pcol
    body = rows[header + 1 :] if header >= 0 else rows
    if len(body) > MAX_ROWS:
        out["problems"].append(f"Die Datei hat mehr als {MAX_ROWS} Zeilen.")
        return out
    prices: dict[str, float] = {}
    skipped = 0
    for row in body:
        if not any(c.strip() for c in row):
            continue
        if max(dcol, pcol) >= len(row):
            skipped += 1
            continue
        day, price = ci.parse_date(row[dcol], date_order), parse_price(row[pcol])
        if not day or price is None:
            skipped += 1
            continue
        prices[day] = price  # bei doppelten Tagen gilt die letzte Zeile
    out["skipped"] = skipped
    if not prices:
        out["problems"].append("Keine gültigen Zeilen (Datum und Kurs) gefunden.")
        return out
    if skipped > len(prices) * 0.2 + 3:
        out["problems"].append(f"{skipped} Zeilen konnten nicht gelesen werden (nur {len(prices)} gültige). Spalten prüfen.")
        return out
    days = sorted(prices)
    out.update(ok=True, prices=prices, count=len(prices), first=days[0], last=days[-1])
    return out
