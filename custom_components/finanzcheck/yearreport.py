"""Jahresanalyse mit Hochrechnung und Fixkostenanteil sowie steuerrelevante Umsätze mit CSV-Export je Kalenderjahr (T-039). Reine Logik."""

from __future__ import annotations

import calendar as cal
import csv
import io
from datetime import date
from typing import Any

from .bookings import booking_shares


def analysis(bookings: dict[str, dict[str, Any]], categories: dict[str, dict[str, Any]], year: int, today: date) -> dict[str, Any]:
    """Einnahmen, Ausgaben und Saldo je Monat des Jahres (Umbuchungen zählen nicht), Fixkostenanteil (Ausgaben mit Fixposten an allen Ausgaben),
    Ausgaben je Kategorie und Hochrechnung für das laufende Jahr (bisherige Ausgaben auf das ganze Jahr nach vergangener Zeit; für abgeschlossene
    Jahre gleich dem tatsächlichen Wert). Steuerrelevant markierte Umsätze werden getrennt summiert."""
    months = {f"{year}-{m:02d}": {"month": f"{year}-{m:02d}", "income": 0.0, "expense": 0.0, "fixed": 0.0} for m in range(1, 13)}
    cats: dict[str, float] = {}
    tax_exp = tax_inc = 0.0
    tax_n = 0
    for b in bookings.values():
        if b.get("kind") == "transfer" or b["date"][:4] != str(year):
            continue
        row = months[b["date"][:7]]
        for sh in booking_shares(b):
            amt = sh["amount"]
            if amt >= 0:
                row["income"] += amt
            else:
                row["expense"] += -amt
                if b.get("item"):
                    row["fixed"] += -amt
                cid = sh.get("category") or ""
                cats[cid] = cats.get(cid, 0.0) + (-amt)
        if b.get("tax_relevant"):
            tax_n += 1
            if b["amount"] >= 0:
                tax_inc += b["amount"]
            else:
                tax_exp += -b["amount"]
    rows = []
    for r in months.values():
        rows.append({**{k: round(v, 2) if isinstance(v, float) else v for k, v in r.items()}, "balance": round(r["income"] - r["expense"], 2)})
    inc, exp, fixed = (round(sum(r[k] for r in months.values()), 2) for k in ("income", "expense", "fixed"))
    if year < today.year:
        frac = 1.0
    elif year > today.year:
        frac = 0.0
    else:
        frac = ((today.month - 1) + today.day / cal.monthrange(today.year, today.month)[1]) / 12
    proj = None
    if frac > 0 and (frac >= 1.0 or frac >= 1 / 12):  # vor Ende des ersten Monats keine Hochrechnung
        proj = {"income": round(inc / frac, 2), "expense": round(exp / frac, 2), "balance": round((inc - exp) / frac, 2)}
    top = sorted(({"category": c, "name": (categories.get(c) or {}).get("name") or "Ohne Kategorie", "amount": round(v, 2)} for c, v in cats.items()), key=lambda x: -x["amount"])
    return {"year": year, "months": rows, "income": inc, "expense": exp, "balance": round(inc - exp, 2), "fixed": fixed, "variable": round(exp - fixed, 2),
            "fixed_share": round(fixed / exp * 100, 1) if exp > 0 else None, "categories": top, "projection": proj, "complete": year < today.year,
            "tax": {"count": tax_n, "expense": round(tax_exp, 2), "income": round(tax_inc, 2)}}


def tax_csv(bookings: dict[str, dict[str, Any]], categories: dict[str, dict[str, Any]], items: dict[str, dict[str, Any]], year: int) -> str:
    """CSV (Semikolon, Dezimalpunkt) aller steuerrelevant markierten Umsätze eines Kalenderjahres. Aufgeteilte Umsätze erscheinen mit einer Zeile je Teil."""
    out = io.StringIO(newline="")
    w = csv.writer(out, delimiter=";", lineterminator="\r\n")
    w.writerow(["date", "counterparty", "purpose", "amount", "category", "item", "note"])
    rows = []
    for b in bookings.values():
        if not b.get("tax_relevant") or b["date"][:4] != str(year):
            continue
        for sh in booking_shares(b):
            rows.append((b["date"], b.get("counterparty") or "", b.get("purpose") or "", f'{sh["amount"]:.2f}', (categories.get(sh.get("category") or "") or {}).get("name", ""),
                         (items.get(b.get("item") or "") or {}).get("name", ""), sh.get("note") or ""))
    for r in sorted(rows):
        w.writerow(r)
    return out.getvalue()
