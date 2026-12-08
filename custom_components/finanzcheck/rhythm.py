"""Reine Logik für Rhythmus und Beträge (ohne Home-Assistant-Abhängigkeit).

Monate werden als "YYYY-MM"-Strings geführt (ym).

Rhythmus-Formen:
  {"every": n, "from": "YYYY-MM"}   alle n Monate ab "from" (1=monatlich, 3=quartalsweise, 12=jährlich)
  {"months": [2, 5, 8, 11]}         feste Monatsliste in jedem Jahr
  {"days": 14, "first": "YYYY-MM-DD"}  alle 7/14/28 Tage ab dem ersten Termin (T-075); im Monat fallen 2 bis 5 Termine an, der Plan-Betrag gilt je Termin
"""

from __future__ import annotations

import calendar
import re
from datetime import date, timedelta
from typing import Any

DAY_STEPS = (7, 14, 28)


def parse_ym(ym: str) -> tuple[int, int]:
    year, month = ym.split("-")
    y, m = int(year), int(month)
    if not 1 <= m <= 12:
        raise ValueError(f"Ungültiger Monat: {ym}")
    return y, m


def parse_day(value: Any) -> date | None:
    """Datum aus Text: JJJJ-MM-TT (auch mit Uhrzeit dahinter) oder TT.MM.JJJJ (auch T.M.JJJJ); sonst None (T-140)."""
    text = str(value or "").strip()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})(?:[T ].*)?", text) or None
    parts = (m.group(1), m.group(2), m.group(3)) if m else None
    if parts is None:
        m = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", text)
        parts = (m.group(3), m.group(2), m.group(1)) if m else None
    if parts is None:
        return None
    try:
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    except ValueError:
        return None


def month_index(ym: str) -> int:
    y, m = parse_ym(ym)
    return y * 12 + m - 1


def day_dates(rhythm: dict[str, Any], ym: str) -> list[date]:
    """Termine eines Tage-Rhythmus ({"days": n, "first": Datum}) im Monat ym (leer bei anderem Rhythmus oder vor dem ersten Termin)."""
    if "days" not in rhythm:
        return []
    step = int(rhythm["days"])
    if step not in DAY_STEPS:
        raise ValueError("days muss 7, 14 oder 28 sein")
    first = date.fromisoformat(rhythm["first"])
    y, m = parse_ym(ym)
    start, end = date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])
    k = 0 if first >= start else (start - first).days // step + (1 if (start - first).days % step else 0)
    d = first + timedelta(days=k * step)
    out = []
    while d <= end:
        out.append(d)
        d += timedelta(days=step)
    return out


def occurrences(rhythm: dict[str, Any], ym: str) -> int:
    """Wie oft fällt der Posten im Monat an? Monatsrhythmen 0 oder 1, Tage-Rhythmus je nach Kalender 2 bis 5."""
    if "days" in rhythm:
        return len(day_dates(rhythm, ym))
    return 1 if is_due(rhythm, ym) else 0


def is_due(rhythm: dict[str, Any], ym: str) -> bool:
    """Ist der Posten im Monat ym fällig?"""
    if "days" in rhythm:
        return bool(day_dates(rhythm, ym))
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
    return (amount_for(item, ym) or 0.0) * occurrences(item["rhythm"], ym)


def item_due_date(item: dict[str, Any], ym: str) -> date:
    """Erster Fälligkeitstag des Postens im Monat: beim Tage-Rhythmus der erste Termin, sonst der Fälligkeitstag des Postens."""
    days = day_dates(item.get("rhythm") or {}, ym)
    return days[0] if days else due_date(ym, item.get("due_day"))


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
            and item_due_date(item, ym) <= today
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


def can_be_overdue(item: dict[str, Any]) -> bool:
    """Kann der Posten überfällig sein? Nur mit Fälligkeitstag (oder Tage-Rhythmus) und höchstens monatlichem Rhythmus (T-119).

    Posten ohne Fälligkeitstag und Rhythmen länger als ein Monat (vierteljährlich, jährlich, Monatsliste) gelten nie als überfällig.
    """
    rh = item.get("rhythm") or {}
    if "days" in rh:
        return True
    if not item.get("due_day"):
        return False
    if "months" in rh:
        return len(set(rh["months"])) >= 12
    return int(rh.get("every", 1)) == 1


def _open_kind(item: dict[str, Any], ym: str, today: date) -> tuple[str, int]:
    """Art des offenen Rests eines Postens im Monat: ("expected" | "overdue" | "missed", Tage seit Fälligkeit)."""
    cur = today.strftime("%Y-%m")
    if ym > cur:
        return "expected", 0
    due = item_due_date(item, ym)
    if can_be_overdue(item) and due < today:
        return "overdue", (today - due).days
    return ("expected", 0) if ym == cur else ("missed", 0)


def month_status(summary: dict[str, Any], items: dict[str, dict[str, Any]], ym: str, today: date) -> dict[str, Any]:
    """Status je Posten und Aufteilung der Summen für die Monatsansicht (T-119). Reine Anzeige: das Ist selbst bleibt unverändert.

    Status je Zeile: booked (gebucht, Ist deckt den Plan), partial (Ist kleiner als Plan, Rest offen), expected (noch nicht fällig, kein Ist),
    overdue (Fälligkeitstag vorbei, kein Ist), auto (gilt ab Fälligkeit automatisch als Ist, keine Bankbuchung), missed (vergangener Monat, kein Ist,
    aber nicht überfällig-fähig). Künftige Monate: alles expected; vergangene Monate: nie expected.
    Summen je Richtung: booked (Ist von gebucht und teilweise), auto (Ist automatisch), expected/overdue/missed (offener Rest, Plan minus Ist).
    """
    rows: dict[str, dict[str, Any]] = {}
    totals: dict[str, dict[str, float]] = {}
    counts = {k: 0 for k in ("booked", "partial", "expected", "overdue", "auto", "missed")}
    for r in summary.get("items", []):
        item = items.get(r["id"]) or {}
        plan, actual = float(r["plan"] or 0.0), r.get("actual")
        t = totals.setdefault(r["direction"], {"booked": 0.0, "auto": 0.0, "expected": 0.0, "overdue": 0.0, "missed": 0.0})
        rest, kind, days = 0.0, None, 0
        if actual is not None and (r.get("actual_auto") or r.get("actual_source") == "auto"):
            status = "auto"
            t["auto"] += actual
        elif actual is not None and plan > 0 and actual < plan - 0.005:
            status, rest = "partial", round(plan - actual, 2)
            kind, days = _open_kind(item, ym, today)
            t["booked"] += actual
        elif actual is not None:
            status = "booked"
            t["booked"] += actual
        else:
            kind, days = _open_kind(item, ym, today)
            status, rest = kind, plan
        if kind:
            t[kind] += rest
        counts[status] += 1
        rows[r["id"]] = {"status": status, "rest": rest, "open_kind": kind, "days": days, "open": status in ("partial", "expected", "overdue", "missed")}
    return {"month": ym, "rows": rows, "counts": counts, "totals": {d: {k: round(v, 2) for k, v in t.items()} for d, t in totals.items()}}
