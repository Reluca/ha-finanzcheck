"""Wiederkehrende Zahlungen erkennen (T-017) und Hinweise zu Fixposten (T-018). Reine Logik, lokal, ohne Home-Assistant-Abhängigkeit.

Nichts davon ändert Daten: die Erkennung liefert nur Vorschläge „als Fixposten anlegen“, die Hinweise nur Meldungen.
"""

from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import date, timedelta
from typing import Any

from . import rhythm
from .bookings import fold, item_view, match_item, text_of

AMOUNT_TOLERANCE = 0.075  # Betrag darf um 7,5 % vom mittleren Betrag abweichen
# Rhythmus -> (Monate, erlaubte Abstände in Tagen, mindestens Vorkommen, höchstens Tage seit dem letzten)
RHYTHMS = {
    "monthly": (1, (25, 36), 3, 45),
    "quarterly": (3, (82, 100), 3, 120),
    "yearly": (12, (350, 380), 2, 400),
}


def _day(iso: str) -> date:
    return date.fromisoformat(iso)


def _has_item(b: dict[str, Any], pat: str, neg: bool, items: dict[str, dict[str, Any]]) -> bool:
    """Gibt es schon einen aktiven Fixposten (gleiche Richtung), dem dieser Umsatz künftig zugeordnet wird (T-088)?"""
    if match_item(b, items):
        return True
    for it in items.values():
        name = fold(it.get("name") or "")
        if it.get("archived") or (it.get("direction") == "income") == neg or len(name) < 3:
            continue
        if name in pat or pat in name:
            return True
    return False


def detect(bookings: dict[str, dict[str, Any]], rules: dict[str, dict[str, Any]], today: date, min_monthly: int = 3,
           posten: dict[str, dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Vorschläge für neue Fixposten aus der Buchungshistorie.

    Betrachtet werden Umsätze ohne Fixposten (keine Umbuchungen, keine aufgeteilten), gruppiert nach Gegenseite und Richtung. Innerhalb einer
    Gruppe zählen Umsätze mit ähnlichem Betrag (±7,5 %). Monatlich/vierteljährlich braucht es mindestens 3 Vorkommen mit regelmäßigem Abstand,
    jährlich mindestens 2; das letzte darf nicht länger her sein als 45/120/400 Tage (sonst gilt die Zahlung als beendet). Gruppen, für die eine
    aktive Regel auf einen Fixposten verweist oder für die es schon einen aktiven Fixposten gibt (`posten`, Name passt
    zur Gegenseite, T-088), werden übergangen."""
    covered = {fold(p) for r in rules.values() if not r.get("archived") and r.get("item") for p in (r.get("pattern") or "").split("|") if fold(p)}
    groups: dict[tuple[str, bool], list[dict[str, Any]]] = defaultdict(list)
    for b in bookings.values():
        if b.get("kind") == "transfer" or b.get("splits") or b.get("item") or not b.get("counterparty"):
            continue
        pat = fold(b["counterparty"])[:30].strip()
        if len(pat) < 3 or any(c and c in pat for c in covered):
            continue
        groups[(pat, b["amount"] < 0)].append(b)
    out: list[dict[str, Any]] = []
    for (pat, neg), items in groups.items():
        items.sort(key=lambda b: b["date"])
        best = None
        for name, (months, gap, need, maxage) in RHYTHMS.items():
            need = max(need, min_monthly) if name == "monthly" else need
            # Betragscluster um den Median
            amounts = [abs(b["amount"]) for b in items]
            med = statistics.median(amounts)
            cluster = [b for b in items if abs(abs(b["amount"]) - med) <= med * AMOUNT_TOLERANCE]
            if len(cluster) < need:
                continue
            days = [_day(b["date"]) for b in cluster]
            gaps = [(d2 - d1).days for d1, d2 in zip(days, days[1:])]
            ok_gaps = [g for g in gaps if gap[0] <= g <= gap[1]]
            if len(ok_gaps) < need - 1 or len(ok_gaps) < len(gaps) * 0.8:
                continue
            if (today - days[-1]).days > maxage:
                continue
            cand = {"rhythm": name, "every": months, "cluster": cluster}
            if best is None or len(cluster) > len(best["cluster"]):
                best = cand
        if not best:
            continue
        if posten and _has_item(best["cluster"][-1], pat, neg, posten):
            continue
        cl = best["cluster"]
        cats = [b.get("category") for b in cl if b.get("category")]
        out.append({
            "pattern": pat, "name": cl[-1]["counterparty"][:60], "sign": "out" if neg else "in", "amount": round(abs(cl[-1]["amount"]), 2),
            "amount_median": round(statistics.median(abs(b["amount"]) for b in cl), 2), "rhythm": best["rhythm"], "every": best["every"],
            "day": int(statistics.median(_day(b["date"]).day for b in cl)), "count": len(cl), "first": cl[0]["date"], "last": cl[-1]["date"],
            "category": max(set(cats), key=cats.count) if cats else None, "dates": [b["date"] for b in cl[-4:]],
        })
    out.sort(key=lambda v: (-v["count"], v["pattern"]))
    return out


def contract_end_of(item: dict[str, Any]) -> date | None:
    """Vertragsende des Postens (Feld `contract_end` im Zusatz) als Datum; Formate JJJJ-MM-TT und TT.MM.JJJJ, sonst None (T-140)."""
    return rhythm.parse_day((item.get("extra") or {}).get("contract_end"))


def expired_contract(item: dict[str, Any], today: date) -> date | None:
    """Vertragsende, wenn der Vertrag abgelaufen ist und der Posten noch weiterplant (T-140): Vertragsende liegt vor heute, der Posten ist nicht
    archiviert, hat einen Rhythmus, kein Ende (`end`), das Ende läge nicht vor dem Start und der Hinweis wurde für dieses Vertragsende nicht
    ignoriert (`extra.contract_end_ignored`). Sonst None."""
    end = contract_end_of(item)
    if end is None or end >= today or item.get("archived") or item.get("end") or not item.get("rhythm"):
        return None
    if item.get("start") and end.strftime("%Y-%m") < item["start"]:
        return None
    if (item.get("extra") or {}).get("contract_end_ignored") == end.isoformat():
        return None
    return end


def expired_contracts(items: dict[str, dict[str, Any]], today: date) -> list[dict[str, Any]]:
    """Hinweise "Vertrag abgelaufen" für alle Posten (T-140): item, name, contract_end (JJJJ-MM-TT), end_month (JJJJ-MM, wird zum Ende des Postens)."""
    out = []
    for iid, it in items.items():
        end = expired_contract(it, today)
        if end is not None:
            out.append({"kind": "contract_expired", "item": iid, "name": it.get("name"), "contract_end": end.isoformat(), "end_month": end.strftime("%Y-%m")})
    out.sort(key=lambda a: (a["contract_end"], str(a.get("name"))))
    return out


def alerts(items: dict[str, dict[str, Any]], bookings: dict[str, dict[str, Any]], today: date, change_pct: float = 5.0, grace_days: int = 7) -> list[dict[str, Any]]:
    """Hinweise zu Fixposten (T-018): `amount_changed` (letzter gebuchter Betrag weicht um mehr als `change_pct` % vom Plan ab) und `missing`
    (im Vormonat fällig, aber nichts gebucht, und die Frist plus `grace_days` ist verstrichen), `notice` (Kündigungsfrist des Vertrags endet in höchstens
    30 Tagen; Felder `contract_end`, `notice_days` im `extra` des Postens) und `unexpected` (Umsatz mit dem Posten in einem Monat, in dem er nicht fällig
    ist) und `contract_expired` (Vertragsende liegt in der Vergangenheit, der Posten hat kein Ende, T-140). Nur aktive Posten, nur Bank-Umsätze."""
    by_item: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for b in item_view(bookings):  # auch Teile einer Sammelabbuchung mit Posten (T-142)
        if b.get("kind") != "transfer" and b.get("source") == "bank":
            by_item[b["item"]].append(b)
    out: list[dict[str, Any]] = []
    this_ym = today.strftime("%Y-%m")
    prev_ym = f"{today.year - 1}-12" if today.month == 1 else f"{today.year}-{today.month - 1:02d}"
    for iid, it in items.items():
        if it.get("archived") or not it.get("rhythm"):
            continue
        mine = sorted(by_item.get(iid, []), key=lambda b: b["date"])
        # Betragsänderung: letzter Umsatz gegen den Plan des Monats
        if mine:
            last = mine[-1]
            plan = rhythm.amount_for(it, last["date"][:7])
            if plan and plan > 0:
                paid = abs(last["amount"])
                diff = (paid - plan) / plan * 100
                if abs(diff) > change_pct:
                    out.append({"kind": "amount_changed", "item": iid, "name": it.get("name"), "date": last["date"], "planned": round(plan, 2), "paid": round(paid, 2),
                                "diff_percent": round(diff, 1)})
        # Ausgeblieben: im Vormonat fällig, kein Umsatz im Vormonat (und im laufenden Monat auch nicht davor gebucht)
        try:
            due = rhythm.is_active(it, prev_ym) and rhythm.is_due(it["rhythm"], prev_ym) and (rhythm.amount_for(it, prev_ym) or 0) > 0
        except (ValueError, KeyError):
            due = False
        if due and mine:  # ohne jede Buchung zum Posten kennen wir die Zuordnung nicht: kein Alarm
            deadline = rhythm.due_date(prev_ym, it.get("due_day"))
            near = [b for b in mine if prev_ym <= b["date"][:7] <= this_ym and b["date"] >= (deadline.replace(day=1)).isoformat()]
            if not near and (today - deadline).days > grace_days:
                out.append({"kind": "missing", "item": iid, "name": it.get("name"), "month": prev_ym, "due": deadline.isoformat(), "planned": round(rhythm.amount_for(it, prev_ym) or 0, 2)})
        # Vertragsende und Kündigungsfrist (T-035): Hinweis, wenn die Kündigungsfrist in 30 Tagen endet oder gerade verstrichen ist
        ex = it.get("extra") or {}
        end = contract_end_of(it)
        try:
            notice = int(ex.get("notice_days") or 0)
        except (TypeError, ValueError):
            notice = 0
        if end and end >= today:
            deadline = end - timedelta(days=notice)
            left = (deadline - today).days
            if left <= 30:
                out.append({"kind": "notice", "item": iid, "name": it.get("name"), "contract_end": end.isoformat(), "deadline": deadline.isoformat(), "days_left": left})
    out.extend(expired_contracts({k: v for k, v in items.items() if v.get("rhythm")}, today))  # Vertrag abgelaufen, Posten plant weiter (T-140)
    # Unerwartete Zahlung (T-018): Umsatz mit Fixposten in einem Monat, in dem der Posten laut Rhythmus nicht fällig ist (letzte 45 Tage)
    for iid, bl in by_item.items():
        it = items.get(iid)
        if not it or it.get("archived") or not it.get("rhythm"):
            continue
        for b in bl:
            if (today - date.fromisoformat(b["date"])).days > 45 or b["date"] > today.isoformat():
                continue
            try:
                off = not rhythm.is_due(it["rhythm"], b["date"][:7]) and rhythm.is_active(it, b["date"][:7])
            except (ValueError, KeyError):
                off = False
            if off:
                out.append({"kind": "unexpected", "item": iid, "name": it.get("name"), "date": b["date"], "paid": round(abs(b["amount"]), 2)})
    out.sort(key=lambda a: (a["kind"], str(a.get("name"))))
    return out
