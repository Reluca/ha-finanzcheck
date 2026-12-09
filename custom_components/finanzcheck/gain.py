"""Gewinn/Verlust je Anlage nach Zeitraum (Woche, Monat, Quartal, Jahr), Datenquelle der Dashboard-Karte `finanzcheck-gain-card` (T-157).

Reine Rechnung ohne Home-Assistant-Abhängigkeit.

Gewinn einer Anlage zum Stichtag = Wert (Bestand x letzter Kurs bis dahin) - Einstand (FIFO) + realisierter Gewinn, auf Basis aller
Buchungen der Anlage (ohne Startdatum der Gewinnrechnung). Zukäufe ändern den Gewinn nicht (Wert und Einstand steigen gleich), nur Gebühren.
Der Gewinn eines Zeitraums ist die Differenz des Gewinns am Zeitraumende zum Gewinn am Ende des Vorzeitraums.
"""

from __future__ import annotations

from bisect import bisect_right
from datetime import date, timedelta
from typing import Any, Callable

from . import depot

KINDS = ("week", "month", "quarter", "year")
MAX_PERIODS = {"week": 156, "month": 120, "quarter": 40, "year": 20}


def period_start(d: date, kind: str) -> date:
    if kind == "week":
        return d - timedelta(days=d.weekday())
    if kind == "month":
        return d.replace(day=1)
    if kind == "quarter":
        return date(d.year, 3 * ((d.month - 1) // 3) + 1, 1)
    return date(d.year, 1, 1)


def next_start(s: date, kind: str) -> date:
    if kind == "week":
        return s + timedelta(days=7)
    months = {"month": 1, "quarter": 3, "year": 12}[kind]
    m = s.month - 1 + months
    return date(s.year + m // 12, m % 12 + 1, 1)


def periods(first: date, today: date, kind: str) -> list[tuple[date, date]]:
    """[(Start, Ende)] vom Zeitraum des ersten Datums bis zum Zeitraum von heute (Ende des letzten = heute, wenn noch offen)."""
    out: list[tuple[date, date]] = []
    s = period_start(first, kind)
    while s <= today:
        end = next_start(s, kind) - timedelta(days=1)
        out.append((s, min(end, today)))
        s = next_start(s, kind)
    return out


def gain_at(txs: list[dict[str, Any]], prices: dict[str, float], day: date, fifo: Callable[..., dict[str, Any]]) -> float:
    held = [t for t in txs if t["date"] <= day.isoformat()]
    if not held:
        return 0.0
    keys = sorted(prices)
    k = bisect_right(keys, day.isoformat())
    price = prices[keys[k - 1]] if k else None
    res = fifo(held, price)
    return round((res["value"] - res["cost_basis"] if res["value"] is not None else 0.0) + res["realized"], 2)


def position_series(
    pos: dict[str, Any], txs: list[dict[str, Any]], prices: dict[str, float], today: date, fifo: Callable[..., dict[str, Any]]
) -> dict[str, Any] | None:
    """Reihen aller vier Zeiträume einer Anlage; None, wenn es keine Buchung gibt."""
    if not txs:
        return None
    first = date.fromisoformat(min(t["date"] for t in txs))
    out: dict[str, Any] = {"name": pos.get("name", ""), "isin": pos.get("isin", ""), "kinds": {}}
    for kind in KINDS:
        rows: list[dict[str, Any]] = []
        prev = 0.0
        for s, e in periods(first, today, kind):
            g = gain_at(txs, prices, e, fifo)
            rows.append({"start": s.isoformat(), "end": e.isoformat(), "gain": g, "delta": round(g - prev, 2),
                         "partial": e == today and next_start(s, kind) - timedelta(days=1) > today})
            prev = g
        out["kinds"][kind] = rows[-MAX_PERIODS[kind]:]
    out["total"] = out["kinds"]["month"][-1]["gain"] if out["kinds"]["month"] else 0.0
    last_prices = sorted(prices)
    out["last_price_date"] = last_prices[-1] if last_prices else None
    return out


def build(store: Any, today: date, fifo: Callable[..., dict[str, Any]] = depot.fifo) -> list[dict[str, Any]]:
    """Alle nicht archivierten Anlagen mit Buchungen, nach Name sortiert."""
    by_pos: dict[str, list[dict[str, Any]]] = {}
    for t in store.transactions.values():
        by_pos.setdefault(t["position"], []).append(t)
    res = []
    for pid, pos in store.positions.items():
        if pos.get("archived"):
            continue
        s = position_series(pos, by_pos.get(pid, []), store.prices.get(pid, {}), today, fifo)
        if s:
            res.append({"id": pid, **s})
    return sorted(res, key=lambda r: r["name"].lower())
