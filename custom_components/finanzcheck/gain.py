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


def merge_series(name: str, members: list[dict[str, Any]]) -> dict[str, Any]:
    """Reihen mehrerer Anlagen zu einer zusammenfassen (T-228): Gewinn und Veränderung je Zeitraum addiert.

    Alle Reihen enden heute; vor ihrem ersten Kauf hat eine Anlage keine Zeile und zählt damit 0.
    Kursdatum ist das älteste der letzten Kurse (so alt ist der Gruppenwert höchstens).
    """
    out: dict[str, Any] = {"name": name, "isin": "", "kinds": {}}
    for kind in KINDS:
        by_start: dict[str, dict[str, Any]] = {}
        for member in members:
            for r in member["kinds"][kind]:
                row = by_start.setdefault(r["start"], {"start": r["start"], "end": r["end"], "gain": 0.0, "delta": 0.0, "partial": r["partial"]})
                row["gain"] = round(row["gain"] + r["gain"], 2)
                row["delta"] = round(row["delta"] + r["delta"], 2)
        out["kinds"][kind] = [by_start[s] for s in sorted(by_start)][-MAX_PERIODS[kind]:]
    out["total"] = out["kinds"]["month"][-1]["gain"] if out["kinds"]["month"] else 0.0
    dates = [m["last_price_date"] for m in members if m["last_price_date"]]
    out["last_price_date"] = min(dates) if dates else None
    return out


def build(store: Any, today: date, fifo: Callable[..., dict[str, Any]] = depot.fifo) -> list[dict[str, Any]]:
    """Alle nicht archivierten Anlagen mit Buchungen, nach Name sortiert.

    Anlagen derselben Gruppe (Depot, Unterdepot, Gruppe wie im Panel) erscheinen als ein Eintrag mit dem Gruppennamen (T-228).
    """
    by_pos: dict[str, list[dict[str, Any]]] = {}
    for t in store.transactions.values():
        by_pos.setdefault(t["position"], []).append(t)
    res = []
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for pid, pos in store.positions.items():
        if pos.get("archived"):
            continue
        s = position_series(pos, by_pos.get(pid, []), store.prices.get(pid, {}), today, fifo)
        if not s:
            continue
        if pos.get("group"):
            key = (str(pos.get("depot") or ""), str(pos.get("ud") or ""), str(pos["group"]))
            groups.setdefault(key, []).append(s)
        else:
            res.append({"id": pid, **s})
    names = [key[2] for key in groups]
    depots = getattr(store, "depots", None) or {}
    for (did, ud, group), members in groups.items():
        name = group
        if names.count(group) > 1:  # gleicher Gruppenname in mehreren Depots: Depot bzw. Unterdepot dazuschreiben
            depot_name = (depots.get(did) or {}).get("name") or did
            name = f"{group} ({' '.join(x for x in (depot_name, ud if ud != '-' else '') if x)})"
        res.append({"id": "group:" + "|".join((did, ud, group)), **merge_series(name, members)})
    return sorted(res, key=lambda r: r["name"].lower())
