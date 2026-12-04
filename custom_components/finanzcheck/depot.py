"""Depotlogik ohne Home-Assistant-Abhängigkeit: FIFO, Planung, Auto-Buchung, Korrektur.

Datenformen (alle JSON-fähig):
  position:    {"name", "isin", "asset_class", "owner", "archived"}
  prices:      {position_id: {"YYYY-MM-DD": kurs}}
  transaction: {"position", "date", "side": "buy"|"sell", "units", "price", "fees",
                "status": "auto"|"confirmed", "plan_id", "slot", "note"}
  plan:        {"kind": "buy"|"sell"|"switch", "position", "to_position" (nur switch),
                "size": {"units"|"amount"|"percent": x},
                einmalig: "date": "YYYY-MM-DD"
                zyklisch: "rhythm": {...wie rhythm.py}, "day": 1..31, "start": "YYYY-MM-DD", "end": optional,
                "price_mode": "close_same_day"|"close_prev_day"|"current",
                "overrides": {"<Solltermin>": size | None (None = Termin überspringen)},
                "fees": 0, "archived": False}

Buchungen sind nur Einträge in der Integration, es werden keine echten Orders ausgelöst.
"""

from __future__ import annotations

import calendar
from collections import deque
from datetime import date, timedelta
from typing import Any

from . import rhythm

PRICE_MODES = ("close_same_day", "close_prev_day", "current")
DEFAULT_PRICE_MODE = "close_same_day"
EPS = 1e-9


def _units(x: float) -> float:
    return round(x, 6)


def _money(x: float) -> float:
    return round(x, 2)


def effective_date(d: date) -> date:
    """Wochenende -> nächster Werktag (Feiertage sind nicht berücksichtigt)."""
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def scheduled_dates(plan: dict[str, Any], upto: date) -> list[date]:
    """Solltermine des Plans bis einschließlich upto (vor Wochenend-Verschiebung)."""
    if plan.get("archived"):
        return []
    if "date" in plan:
        d = date.fromisoformat(plan["date"])
        return [d] if d <= upto else []
    start = date.fromisoformat(plan["start"])
    end = date.fromisoformat(plan["end"]) if plan.get("end") else None
    out: list[date] = []
    y, m = start.year, start.month
    while (y, m) <= (upto.year, upto.month):
        ym = f"{y:04d}-{m:02d}"
        if rhythm.is_due(plan["rhythm"], ym):
            day = min(int(plan.get("day", 1)), calendar.monthrange(y, m)[1])
            d = date(y, m, day)
            if start <= d <= upto and (end is None or d <= end):
                out.append(d)
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def price_for(history: dict[str, float], eff: date, mode: str) -> float | None:
    iso = eff.isoformat()
    if mode == "close_same_day":
        return history.get(iso)
    keys = sorted(k for k in history if (k < iso if mode == "close_prev_day" else k <= iso))
    return history[keys[-1]] if keys else None


def units_held(transactions: list[dict[str, Any]], position: str, upto: date) -> float:
    total = 0.0
    for t in transactions:
        if t["position"] == position and date.fromisoformat(t["date"]) <= upto:
            total += t["units"] if t["side"] == "buy" else -t["units"]
    return total


def _size_for(plan: dict[str, Any], sched: date) -> dict[str, float] | None:
    ov = plan.get("overrides", {})
    key = sched.isoformat()
    if key in ov:
        return ov[key]  # None = überspringen
    return plan["size"]


def _tx(plan_id: str, slot: str, pos: str, eff: date, side: str, units: float, price: float, fees: float):
    return {
        "position": pos,
        "date": eff.isoformat(),
        "side": side,
        "units": _units(units),
        "price": price,
        "fees": fees,
        "status": "auto",
        "plan_id": plan_id,
        "slot": slot,
        "note": "",
    }


def generate(
    plans: dict[str, dict[str, Any]],
    transactions: list[dict[str, Any]],
    prices: dict[str, dict[str, float]],
    upto: date,
) -> list[dict[str, Any]]:
    """Bucht alle fälligen, noch nicht gebuchten Termine (idempotent, holt Verpasstes nach).

    Ein Termin wird nur gebucht, wenn der benötigte Kurs vorliegt, sonst bleibt er offen.
    """
    booked = {t["slot"] for t in transactions if t.get("slot")}
    pending: list[tuple[date, date, str, dict[str, Any]]] = []
    for pid, plan in plans.items():
        for sched in scheduled_dates(plan, upto):
            eff = effective_date(sched)
            if eff <= upto and f"{pid}|{sched.isoformat()}" not in booked:
                pending.append((eff, sched, pid, plan))
    pending.sort(key=lambda p: (p[0], p[2]))

    work = list(transactions)
    created: list[dict[str, Any]] = []
    for eff, sched, pid, plan in pending:
        size = _size_for(plan, sched)
        if size is None:
            continue
        mode = plan.get("price_mode", DEFAULT_PRICE_MODE)
        fees = float(plan.get("fees", 0))
        slot = f"{pid}|{sched.isoformat()}"
        p1 = price_for(prices.get(plan["position"], {}), eff, mode)
        if p1 is None:
            continue
        legs: list[dict[str, Any]] = []
        kind = plan["kind"]
        if kind == "buy":
            units = size["units"] if "units" in size else size["amount"] / p1
            legs.append(_tx(pid, slot, plan["position"], eff, "buy", units, p1, fees))
        else:
            held = units_held(work, plan["position"], eff)
            if "units" in size:
                units = size["units"]
            elif "amount" in size:
                units = size["amount"] / p1
            else:
                units = held * size["percent"] / 100
            units = min(units, held)
            if units <= EPS:
                continue
            legs.append(_tx(pid, slot, plan["position"], eff, "sell", units, p1, fees))
            if kind == "switch":
                p2 = price_for(prices.get(plan["to_position"], {}), eff, mode)
                if p2 is None:
                    continue
                proceeds = _units(units) * p1 - fees
                legs.append(_tx(pid, slot, plan["to_position"], eff, "buy", proceeds / p2, p2, fees))
        work.extend(legs)
        created.extend(legs)
    return created


def apply_correction(
    transactions: dict[str, dict[str, Any]],
    tid: str,
    changes: dict[str, Any],
    recompute_pair: bool = True,
) -> None:
    """Kurs, Stückzahl, Gebühren, Datum, Notiz korrigieren -> Status 'confirmed'.

    Bei einem Verkauf einer Umschichtung wird der noch nicht bestätigte Kaufteil
    neu aus dem geänderten Erlös berechnet.
    """
    t = transactions[tid]
    for k in ("date", "units", "price", "fees", "note"):
        if k in changes:
            t[k] = changes[k]
    t["units"] = _units(t["units"])
    t["status"] = "confirmed"
    if recompute_pair and t["side"] == "sell" and t.get("slot"):
        for other in transactions.values():
            if (
                other is not t
                and other.get("slot") == t["slot"]
                and other["side"] == "buy"
                and other["status"] != "confirmed"
            ):
                proceeds = t["units"] * t["price"] - t["fees"]
                other["units"] = _units(proceeds / other["price"])


def fifo(txs: list[dict[str, Any]], last_price: float | None = None) -> dict[str, Any]:
    """FIFO-Auswertung einer Position."""
    ordered = sorted(txs, key=lambda t: (t["date"], 0 if t["side"] == "buy" else 1))
    lots: deque[list[float]] = deque()  # [Stück, Kosten je Stück]
    realized = 0.0
    oversold = 0.0
    for t in ordered:
        if t["side"] == "buy":
            cpu = (t["units"] * t["price"] + t["fees"]) / t["units"] if t["units"] else 0.0
            lots.append([t["units"], cpu])
        else:
            need = t["units"]
            cost = 0.0
            while need > EPS and lots:
                take = min(need, lots[0][0])
                cost += take * lots[0][1]
                lots[0][0] -= take
                need -= take
                if lots[0][0] <= EPS:
                    lots.popleft()
            oversold += max(need, 0.0)
            realized += t["units"] * t["price"] - t["fees"] - cost
    held = sum(l[0] for l in lots)
    basis = sum(l[0] * l[1] for l in lots)
    value = held * last_price if last_price is not None else None
    return {
        "units": _units(held),
        "cost_basis": _money(basis),
        "value": _money(value) if value is not None else None,
        "unrealized": _money(value - basis) if value is not None else None,
        "realized": _money(realized),
        "oversold": _units(oversold),
    }


STALE_DAYS = 5  # älter als so viele Tage gilt der letzte Kurs einer gehaltenen Position als veraltet (Wochenende + Feiertage sind kein Alarm)


def price_health(rows: list[dict[str, Any]], today: date, stale_days: int = STALE_DAYS) -> dict[str, list[dict[str, Any]]]:
    """Gehaltene Positionen ohne Kurs ("missing": fehlen in Depotwert und Vermögen) und mit veraltetem Kurs ("stale"). `rows` wie `portfolio()["positions"]`."""
    missing: list[dict[str, Any]] = []
    stale: list[dict[str, Any]] = []
    for r in rows:
        if not r.get("units") or r["units"] <= 0:
            continue
        if r.get("last_price") is None:
            missing.append({"id": r["id"], "name": r["name"]})
            continue
        try:
            days = (today - date.fromisoformat(r["last_price_date"])).days
        except (TypeError, ValueError):
            continue
        if days > stale_days:
            stale.append({"id": r["id"], "name": r["name"], "date": r["last_price_date"], "days": days})
    return {"missing": missing, "stale": stale}


def _add(tot: dict[str, float], res: dict[str, Any]) -> None:
    tot["cost_basis"] += res["cost_basis"]
    tot["realized"] += res["realized"]
    if res["value"] is not None:
        tot["value"] += res["value"]
        tot["unrealized"] += res["unrealized"]


def _fmt(tot: dict[str, float]) -> dict[str, float]:
    return {k: _money(v) for k, v in tot.items()}


def _zero() -> dict[str, float]:
    return {"cost_basis": 0.0, "value": 0.0, "unrealized": 0.0, "realized": 0.0}


def owner_label(depots: dict[str, dict[str, Any]], depot_id: str | None) -> str:
    d = depots.get(depot_id or "")
    if not d or not d.get("owners"):
        return "ohne Inhaber"
    return "+".join(d["owners"])


def fifo_since(
    txs: list[dict[str, Any]],
    history: dict[str, float],
    start: str,
    last_price: float | None = None,
) -> dict[str, Any]:
    """FIFO-Auswertung ab einem Startdatum (YYYY-MM-DD).

    Der Bestand zum Startdatum gilt als gekauft zum Kurs dieses Tages (neutral, Gewinn startet bei 0).
    Vorherige Käufe und Verkäufe zählen nicht. Danach gelten die echten Buchungen.
    Gibt es bis zum Startdatum keinen Kurs, werden die echten Kosten verwendet.
    """
    before = [t for t in txs if t["date"] <= start]
    after = [t for t in txs if t["date"] > start]
    net = sum(t["units"] if t["side"] == "buy" else -t["units"] for t in before)
    if net > EPS:
        ref = price_for(history, date.fromisoformat(start), "current")
        if ref is None:
            return fifo(txs, last_price)
        base = {"position": txs[0].get("position"), "date": start, "side": "buy", "units": net, "price": ref, "fees": 0.0}
        return fifo([base] + after, last_price)
    return fifo(after, last_price)


def portfolio(
    positions: dict[str, dict[str, Any]],
    transactions: list[dict[str, Any]],
    prices: dict[str, dict[str, float]],
    depots: dict[str, dict[str, Any]] | None = None,
    start: str | None = None,
) -> dict[str, Any]:
    """Positionen mit FIFO-Auswertung (mit start: Gewinnrechnung ab diesem Datum), Summen gesamt, je Depot und je Inhaber (Gemeinschaft = "Anna+Ben")."""
    depots = depots or {}
    rows = []
    tot = _zero()
    by_depot: dict[str, dict[str, float]] = {}
    by_owner: dict[str, dict[str, float]] = {}
    hist_tot: dict[str, float] = {"": 0.0}
    hist_depot: dict[str, float] = {}
    hist_owner: dict[str, float] = {}
    for pid, pos in positions.items():
        hp = float(pos.get("hist_pnl") or 0.0)  # manueller Gewinn/Verlust bis zum Startdatum (zählt auch archiviert)
        if hp:
            hist_tot[""] += hp
            hist_depot[pos.get("depot") or ""] = hist_depot.get(pos.get("depot") or "", 0.0) + hp
            lbl = owner_label(depots, pos.get("depot"))
            hist_owner[lbl] = hist_owner.get(lbl, 0.0) + hp
        if pos.get("archived"):
            continue
        hist = prices.get(pid, {})
        last_date = max(hist) if hist else None
        last = hist[last_date] if last_date else None
        own = [t for t in transactions if t["position"] == pid]
        res = fifo_since(own, hist, start, last) if start and own else fifo(own, last)
        did = pos.get("depot")
        rows.append({"id": pid, "name": pos["name"], "isin": pos.get("isin"), "depot": did,
                     "ud": pos.get("ud"), "group": pos.get("group"),
                     "last_price": last, "last_price_date": last_date,
                     "hist_pnl": hp or None,
                     "gain_total": _money(hp + res["realized"] + (res["unrealized"] or 0.0)),
                     **res})
        _add(tot, res)
        _add(by_depot.setdefault(did or "", _zero()), res)
        _add(by_owner.setdefault(owner_label(depots, did), _zero()), res)
    def _with_hist(t: dict[str, float], h: float) -> dict[str, float]:
        f = _fmt(t)
        return {**f, "hist_pnl": _money(h), "gain_total": _money(h + t["realized"] + t["unrealized"])}

    return {
        "positions": rows,
        "totals": _with_hist(tot, hist_tot[""]),
        "by_depot": {k: _with_hist(v, hist_depot.get(k, 0.0)) for k, v in by_depot.items()},
        "by_owner": {k: _with_hist(v, hist_owner.get(k, 0.0)) for k, v in by_owner.items()},
    }
