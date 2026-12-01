"""Reine Logik für Rhythmus und Beträge (ohne Home-Assistant-Abhängigkeit).

Monate werden als "YYYY-MM"-Strings geführt (ym).

Rhythmus-Formen:
  {"every": n, "from": "YYYY-MM"}   alle n Monate ab "from" (1=monatlich, 3=quartalsweise, 12=jährlich)
  {"months": [2, 5, 8, 11]}         feste Monatsliste in jedem Jahr
"""

from __future__ import annotations

import calendar
from datetime import date
from typing import Any


def parse_ym(ym: str) -> tuple[int, int]:
    year, month = ym.split("-")
    y, m = int(year), int(month)
    if not 1 <= m <= 12:
        raise ValueError(f"Ungültiger Monat: {ym}")
    return y, m


def month_index(ym: str) -> int:
    y, m = parse_ym(ym)
    return y * 12 + m - 1


def is_due(rhythm: dict[str, Any], ym: str) -> bool:
    """Ist der Posten im Monat ym fällig?"""
    if "months" in rhythm:
        return parse_ym(ym)[1] in rhythm["months"]
    every = int(rhythm.get("every", 1))
    if every < 1:
        raise ValueError("every muss >= 1 sein")
    start = rhythm.get("from")
    if start is None:
        if every != 1:
            raise ValueError("Rhythmus mit every > 1 braucht 'from'")
        return True
    diff = month_index(ym) - month_index(start)
    return diff >= 0 and diff % every == 0


def amount_for(item: dict[str, Any], ym: str) -> float | None:
    """Plan-Betrag des Postens im Monat ym (gültige Historie), None wenn keiner gilt."""
    valid = [a for a in item.get("amounts", []) if a["from"] <= ym]
    if not valid:
        return None
    return float(max(valid, key=lambda a: a["from"])["amount"])


def is_active(item: dict[str, Any], ym: str) -> bool:
    if item.get("archived"):
        return False
    if item.get("start") and ym < item["start"]:
        return False
    if item.get("end") and ym > item["end"]:
        return False
    return True


def align_first_amount(item: dict[str, Any], start: str) -> None:
    """Beginnt der Posten früher, als der erste Betrag gilt, wird dieser auf den Start vorgezogen.

    Sonst hätte der Posten vor dem ersten Betrag keinen gültigen Betrag und würde als 0 geplant.
    """
    amounts = sorted(item.get("amounts", []), key=lambda a: a["from"])
    if amounts and amounts[0]["from"] > start:
        amounts[0] = {**amounts[0], "from": start}
    item["amounts"] = amounts


def planned(item: dict[str, Any], ym: str) -> float:
    """Geplanter Betrag im Monat ym (0, wenn nicht fällig oder nicht aktiv)."""
    if not is_active(item, ym) or not is_due(item["rhythm"], ym):
        return 0.0
    return amount_for(item, ym) or 0.0


def due_date(ym: str, due_day: Any) -> date:
    """Fälligkeitsdatum im Monat ym (due_day 1-31, "end" = Monatsende, leer = 1.)."""
    y, m = parse_ym(ym)
    last = calendar.monthrange(y, m)[1]
    if due_day == "end":
        return date(y, m, last)
    return date(y, m, min(max(int(due_day or 1), 1), last))


def is_auto(item: dict[str, Any], categories: dict[str, dict[str, Any]] | None) -> bool:
    """Gilt der Plan-Betrag automatisch als Ist? Posten-Einstellung, sonst die der Kategorie."""
    value = item.get("auto_actual")
    if value is None:
        return bool((categories or {}).get(item.get("category"), {}).get("auto_actual"))
    return bool(value)


def month_summary(
    items: dict[str, dict[str, Any]],
    actuals: dict[str, float],
    ym: str,
    today: date | None = None,
    categories: dict[str, dict[str, Any]] | None = None,
    bank_actuals: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Plan und Ist je Richtung für einen Monat.

    Vorrang beim Ist: von Hand erfasst > aus zugeordneten Kontoumsätzen (bank_actuals) > automatisch (auto_actual).

    Mit today: Posten, die automatisch ein-/abgehen (auto_actual), gelten ab dem Fälligkeitstag als Ist = Plan,
    solange kein Ist-Wert von Hand erfasst ist. Ein von Hand erfasster Wert hat immer Vorrang.
    """
    by_dir: dict[str, dict[str, float]] = {}
    rows = []
    for item_id, item in items.items():
        plan = planned(item, ym)
        actual = actuals.get(f"{item_id}|{ym}")
        auto = False
        source = "manual" if actual is not None else None
        if actual is None and bank_actuals and f"{item_id}|{ym}" in bank_actuals:
            actual, source = bank_actuals[f"{item_id}|{ym}"], "bank"
        enabled = is_auto(item, categories)
        if (
            actual is None and plan > 0 and today is not None and enabled
            and due_date(ym, item.get("due_day")) <= today
        ):
            actual, auto, source = plan, True, "auto"
        if plan == 0.0 and actual is None:
            continue
        d = by_dir.setdefault(item["direction"], {"plan": 0.0, "actual": 0.0})
        d["plan"] += plan
        # Ist überschreibt den Plan, wenn erfasst, sonst gilt der Plan als offen.
        d["actual"] += actual if actual is not None else 0.0
        rows.append(
            {
                "id": item_id,
                "name": item["name"],
                "category": item["category"],
                "direction": item["direction"],
                "due_day": item.get("due_day"),
                "plan": round(plan, 2),
                "actual": actual,
                "actual_auto": auto,
                "actual_source": source,
                "auto_enabled": enabled,
            }
        )
    for d in by_dir.values():
        d["plan"] = round(d["plan"], 2)
        d["actual"] = round(d["actual"], 2)
    return {"month": ym, "totals": by_dir, "items": rows}
