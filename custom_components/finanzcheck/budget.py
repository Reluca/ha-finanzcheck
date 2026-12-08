"""Monatsbudgets je Kategorie (T-020) mit optionalem Übertrag in den Folgemonat (T-021). Reine Logik ohne Home-Assistant-Abhängigkeit.

Je Kategorie (nur Ausgaben-Kategorien): `budget` (Betrag pro Monat), `budget_carry` (nicht Verbrauchtes in den Folgemonat übertragen) und
`budget_from` (erster Monat, ab dem das Budget gilt). Ausgegeben ist die Summe der Ausgaben der Kategorie im Monat (Erstattungen mindern, Umbuchungen
zählen nicht, aufgeteilte Umsätze je Teil), wie in der Kategorie-Auswertung.

Übertrag: Was in einem Monat vom verfügbaren Betrag (Budget + Übertrag) übrig bleibt, wird zum Übertrag des Folgemonats. Eine Überschreitung wird
nicht vom Folgemonat abgezogen (der Übertrag ist nie negativ); jeder Monat beginnt dann wieder mit dem vollen Budget. Der Übertrag wird ab
`budget_from` höchstens 36 Monate zurück berechnet."""

from __future__ import annotations

from datetime import date
from typing import Any

from .bookings import category_slug
from .rhythm import month_index

WARN_PERCENT = 80.0
MAX_MONTHS = 36


def _ym(index: int) -> str:
    return f"{index // 12}-{index % 12 + 1:02d}"


def _spent(spend: dict[str, dict[str, Any]], cat: dict[str, Any], ym: str) -> float:
    return round(float((spend.get(category_slug(cat["name"])) or {}).get("months", {}).get(ym, 0.0)), 2)


def category_status(cat: dict[str, Any], spend: dict[str, dict[str, Any]], ym: str) -> dict[str, Any] | None:
    """Budgetstand einer Kategorie im Monat ym (None: kein Budget oder Budget gilt noch nicht)."""
    budget = cat.get("budget")
    start = cat.get("budget_from") or ym
    if not budget or budget <= 0 or ym < start:
        return None
    carry_on = bool(cat.get("budget_carry"))
    cin = 0.0
    if carry_on:
        first = max(month_index(start), month_index(ym) - MAX_MONTHS)
        for i in range(first, month_index(ym)):
            avail = budget + cin
            cin = max(0.0, round(avail - _spent(spend, cat, _ym(i)), 2))
    available = round(budget + cin, 2)
    spent = _spent(spend, cat, ym)
    percent = round(spent / available * 100, 1) if available > 0 else None
    level = "over" if spent > available + 1e-9 else "warn" if percent is not None and percent >= WARN_PERCENT else "ok"
    return {"budget": round(float(budget), 2), "carry": carry_on, "carry_in": round(cin, 2), "available": available, "spent": spent,
            "remaining": round(available - spent, 2), "percent": percent, "level": level, "from": start}


def status(categories: dict[str, dict[str, Any]], spend: dict[str, dict[str, Any]], ym: str, months: int = 12) -> list[dict[str, Any]]:
    """Alle Kategorien mit Budget (nicht archiviert, Ausgaben) für den Monat ym, dazu der Verlauf der letzten `months` Monate (ausgegeben,
    verfügbar). Sortiert: überschrittene zuerst, dann nach Prozent."""
    out: list[dict[str, Any]] = []
    for cid, cat in categories.items():
        if cat.get("archived") or cat.get("direction") == "income":
            continue
        st = category_status(cat, spend, ym)
        if st is None:
            continue
        hist = []
        for i in range(month_index(ym) - months + 1, month_index(ym) + 1):
            m = _ym(i)
            h = category_status(cat, spend, m)
            hist.append({"month": m, "spent": _spent(spend, cat, m), "available": h["available"] if h else None})
        out.append({"id": cid, "name": cat["name"], **st, "history": hist})
    out.sort(key=lambda r: ({"over": 0, "warn": 1, "ok": 2}[r["level"]], -(r["percent"] or 0), r["name"]))
    return out


def month_series(categories: dict[str, dict[str, Any]], spend: dict[str, dict[str, Any]], today: date) -> dict[str, dict[str, Any]]:
    """Verfügbarer Betrag (Budget plus Übertrag) je Monat für die Langzeitstatistik (T-133), gleiche Rechnung wie `category_status`.

    Nur Kategorien mit Budget (nicht archiviert, keine Einnahmen). Erster Monat: `budget_from`, sonst der erste Monat mit Ausgaben in der Kategorie,
    sonst der laufende Monat; letzter Monat: der laufende. Rückgabe: {slug: {"name": Kategoriename, "months": {"YYYY-MM": verfügbar}}} (Schlüssel wie
    bei `bookings.spending_by_category_month`, damit sich Ausgegeben und Verfügbar in der Statistik über den Namensteil zuordnen lassen)."""
    now = month_index(f"{today.year:04d}-{today.month:02d}")
    out: dict[str, dict[str, Any]] = {}
    for cat in categories.values():
        if cat.get("archived") or cat.get("direction") == "income" or not (cat.get("budget") or 0) > 0:
            continue
        slug = category_slug(cat["name"])
        spent_months = sorted((spend.get(slug) or {}).get("months", {}))
        first = cat.get("budget_from") or (spent_months[0] if spent_months else _ym(now))
        months: dict[str, float] = {}
        for i in range(month_index(first), now + 1):
            st = category_status(cat, spend, _ym(i))
            if st is not None:
                months[_ym(i)] = st["available"]
        if months:
            entry = out.setdefault(slug, {"name": cat["name"], "months": {}})
            entry["months"].update(months)  # zwei Kategorien mit gleichem Namensteil: spätere überschreiben dieselben Monate
    return out


def month_series_names(bm: dict[str, dict[str, Any]]) -> dict[str, str]:
    return {f"budget_{slug}_month": f"FinanzCheck Budget: {e['name']}" for slug, e in bm.items()}
