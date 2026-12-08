"""Zahlungskalender (T-019), Monatsprognose und ungewöhnliche Ausgaben (T-022). Reine Logik, lokal, nichts wird geändert."""

from __future__ import annotations

import calendar as cal
import statistics
from datetime import date
from typing import Any

from . import rhythm
from .bookings import category_slug, item_parts, item_view

OUTLIER_MIN_MONTHS = 4  # so viele frühere Monate mit Ausgaben braucht eine Kategorie für eine Aussage
OUTLIER_SIGMA = 2.0
OUTLIER_MIN_FACTOR = 1.3  # mindestens 30 % über dem Durchschnitt
OUTLIER_MIN_DIFF = 10.0  # und mindestens so viel mehr in Euro


def calendar_month(items: dict[str, dict[str, Any]], categories: dict[str, dict[str, Any]], bookings: dict[str, dict[str, Any]], ym: str, today: date) -> dict[str, Any]:
    """Alle im Monat ym fälligen Fixposten mit Fälligkeitstag, Betrag, Richtung und Stand (bezahlt / offen / überfällig).

    bezahlt: im Monat gibt es einen Umsatz mit diesem Posten. Überfällig: Fälligkeitstag liegt vor heute und nichts ist gebucht."""
    paid: dict[str, float] = {}
    for b in item_view(bookings):  # auch Teile einer Sammelabbuchung mit Posten (T-142)
        if b["date"][:7] == ym and b.get("kind") != "transfer":
            paid[b["item"]] = paid.get(b["item"], 0.0) + abs(b["amount"])
    rows = []
    for iid, it in items.items():
        try:
            if not it.get("rhythm") or not rhythm.is_active(it, ym) or not rhythm.is_due(it["rhythm"], ym):
                continue
        except (ValueError, KeyError):
            continue
        amount = rhythm.amount_for(it, ym) or 0.0
        if amount <= 0:
            continue
        income = (categories.get(it.get("category")) or {}).get("direction") == "income"
        dates = rhythm.day_dates(it["rhythm"], ym) or [rhythm.due_date(ym, it.get("due_day"))]  # Tage-Rhythmus: eine Zeile je Termin (T-075)
        for k, due in enumerate(dates, 1):
            done = iid in paid and paid[iid] >= amount * k - 0.005 if len(dates) > 1 else iid in paid
            state = "paid" if done else ("overdue" if due < today else "open")
            rows.append({"item": iid, "name": it.get("name"), "date": due.isoformat(), "amount": round(amount, 2), "income": income, "state": state,
                         "paid": round(paid[iid], 2) if iid in paid and (k == 1 or len(dates) == 1) else None})
    rows.sort(key=lambda r: (r["date"], r["name"] or ""))
    exp = [r for r in rows if not r["income"]]
    return {"month": ym, "rows": rows, "expense_total": round(sum(r["amount"] for r in exp), 2), "expense_open": round(sum(r["amount"] for r in exp if r["state"] != "paid"), 2),
            "income_total": round(sum(r["amount"] for r in rows if r["income"]), 2), "income_open": round(sum(r["amount"] for r in rows if r["income"] and r["state"] != "paid"), 2)}


def forecast(items: dict[str, dict[str, Any]], categories: dict[str, dict[str, Any]], bookings: dict[str, dict[str, Any]], ym: str, today: date) -> dict[str, Any]:
    """Voraussichtliche Ausgaben des Monats ym.

    Für vergangene Monate: tatsächliche Ausgaben. Für den laufenden Monat: bisher gebucht + noch offene Fixposten (fällig, nicht gebucht) + laufende
    Ausgaben (ohne Fixposten) hochgerechnet auf die restlichen Tage nach dem bisherigen Tagesdurchschnitt. Zukünftige Monate: nur Fixposten."""
    days_in = cal.monthrange(*rhythm.parse_ym(ym))[1]
    booked = var = 0.0
    for b in bookings.values():
        if b["date"][:7] != ym or b.get("kind") == "transfer" or b["amount"] >= 0:
            continue
        booked += -b["amount"]
        if not b.get("item"):
            var += -b["amount"] - sum(-a for _, a in item_parts(b) if a < 0)
    cm = calendar_month(items, categories, bookings, ym, today)
    open_fixed = cm["expense_open"]
    this_ym = today.strftime("%Y-%m")
    if ym < this_ym:
        return {"month": ym, "kind": "actual", "booked": round(booked, 2), "open_fixed": 0.0, "variable_rest": 0.0, "forecast": round(booked, 2)}
    if ym > this_ym:
        return {"month": ym, "kind": "planned", "booked": 0.0, "open_fixed": round(open_fixed, 2), "variable_rest": 0.0, "forecast": round(open_fixed, 2)}
    elapsed = max(today.day, 1)
    rest = round(var / elapsed * (days_in - today.day), 2)
    return {"month": ym, "kind": "forecast", "booked": round(booked, 2), "open_fixed": round(open_fixed, 2), "variable_rest": rest,
            "forecast": round(booked + open_fixed + rest, 2)}


def outliers(categories: dict[str, dict[str, Any]], spend: dict[str, dict[str, Any]], ym: str) -> list[dict[str, Any]]:
    """Kategorien, deren Ausgaben im Monat ym deutlich über dem üblichen Maß der bis zu 6 Vormonate liegen (Mittelwert + 2 Standardabweichungen,
    mindestens 30 % und 10 Euro darüber). Braucht mindestens 4 frühere Monate mit Ausgaben; sonst keine Aussage."""
    out = []
    y, m = rhythm.parse_ym(ym)
    prev = [f"{(y * 12 + m - 1 - i) // 12}-{(y * 12 + m - 1 - i) % 12 + 1:02d}" for i in range(1, 7)]
    for cid, cat in categories.items():
        if cat.get("archived") or cat.get("direction") == "income":
            continue
        months = (spend.get(category_slug(cat["name"])) or {}).get("months", {})
        hist = [months[p] for p in prev if months.get(p, 0) > 0]
        cur = months.get(ym, 0.0)
        if len(hist) < OUTLIER_MIN_MONTHS or cur <= 0:
            continue
        mean = statistics.mean(hist)
        sd = statistics.pstdev(hist)
        limit = max(mean + OUTLIER_SIGMA * sd, mean * OUTLIER_MIN_FACTOR)
        if cur > limit and cur - mean >= OUTLIER_MIN_DIFF:
            out.append({"id": cid, "name": cat["name"], "spent": round(cur, 2), "usual": round(mean, 2), "limit": round(limit, 2), "months": len(hist)})
    out.sort(key=lambda r: -(r["spent"] - r["usual"]))
    return out
