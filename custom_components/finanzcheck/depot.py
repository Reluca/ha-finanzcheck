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


SKIP_NOTES = ("anfangsbestand", "ausschüttung", "ausschuettung", "mit verkauf", "mit kauf", "umschicht")


def suggest_plans(transactions: list[dict[str, Any]], plans: dict[str, dict[str, Any]], today: date | None = None) -> list[dict[str, Any]]:
    """Wiederkehrende Käufe/Verkäufe erkennen (T-109): je Position und Richtung mindestens zwei Buchungen in gleichmäßigem Abstand
    (monatlich 25 bis 35 Tage, vierteljährlich 80 bis 100, jährlich 350 bis 380) mit ähnlichem Betrag (±5 %, mindestens ±0,50). Nicht gezählt werden
    Anfangsbestände, Ausschüttungen (Wiederanlage), Umschichtungen (Kauf mit Verkauf) und Buchungen, die ein Plan erzeugt hat; Positionen mit aktivem
    Plan derselben Richtung bekommen keinen Vorschlag. Schreibt nichts. Ergebnis je Vorschlag: position, kind, rhythm ({"every": n}), amount (Mittel),
    day (Tag im Monat der letzten Buchung), start (nächster erwarteter Termin), count, last, fehlend (Monate seit der letzten Buchung ohne neue)."""
    today = today or date.today()
    planned = {(p["position"], p["kind"]) for p in plans.values() if not p.get("archived") and p.get("rhythm") is not None}
    by: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for t in transactions:
        note = (t.get("note") or "").lower()
        if t.get("plan_id") or any(w in note for w in SKIP_NOTES):
            continue
        by.setdefault((t["position"], t["side"]), []).append(t)
    out: list[dict[str, Any]] = []
    for (pos, side), txs in by.items():
        if (pos, side) in planned or len(txs) < 2:
            continue
        txs.sort(key=lambda t: t["date"])
        for sub in (txs, txs[1:]):  # eine erste, deutlich größere Buchung (Übertrag, Depoteröffnung) darf den Rhythmus nicht verhindern
            if len(sub) < 2:
                continue
            days = [date.fromisoformat(t["date"]) for t in sub]
            gaps = [(b - a).days for a, b in zip(days, days[1:])]
            amounts = [round(t["units"] * t["price"], 2) for t in sub]
            mean = sum(amounts) / len(amounts)
            if not all(abs(a - mean) <= max(0.5, abs(mean) * 0.05) for a in amounts):
                continue
            every = next((e for e, lo, hi in ((1, 25, 35), (3, 80, 100), (12, 350, 380)) if all(lo <= g <= hi for g in gaps)), None)
            if every is None:
                continue
            last = days[-1]
            m = last.month - 1 + every
            nxt = date(last.year + m // 12, m % 12 + 1, min(last.day, 28))
            out.append({"position": pos, "kind": side, "rhythm": {"every": every}, "amount": round(mean, 2), "day": last.day, "start": nxt.isoformat(),
                        "count": len(sub), "last": last.isoformat(), "fehlend": max(0, (today.year - last.year) * 12 + today.month - last.month - every)})
            break
    out.sort(key=lambda v: (v["position"], v["kind"]))
    return out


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


def cost_methods(txs: list[dict[str, Any]], last_price: float | None = None) -> dict[str, Any]:
    """Vergleich der Kostenbasis-Verfahren FIFO, LIFO, HIFO und gewichteter Durchschnitt (T-008, nur zur Information).

    Gleiche Käufe und Verkäufe, nur die Zuordnung der verkauften Stücke zu den Käufen ändert sich: Realisiert + nicht realisiert ist bei allen
    Verfahren gleich (Gesamtgewinn), nur die Aufteilung unterscheidet sich. Für die deutsche Steuer gilt FIFO. Kosten je Stück inkl. Gebühren."""
    ordered = sorted(txs, key=lambda t: (t["date"], 0 if t["side"] == "buy" else 1))
    out: dict[str, Any] = {}
    for method in ("fifo", "lifo", "hifo", "avg"):
        lots: list[list[float]] = []  # [Stück, Kosten je Stück]
        realized = 0.0
        for t in ordered:
            if t["side"] == "buy":
                if not t["units"]:
                    continue
                lots.append([t["units"], (t["units"] * t["price"] + (t.get("fees") or 0.0)) / t["units"]])
                if method == "avg" and len(lots) > 1:
                    n = sum(l[0] for l in lots)
                    lots = [[n, sum(l[0] * l[1] for l in lots) / n]]
                continue
            need, cost = t["units"], 0.0
            while need > EPS and lots:
                idx = {"fifo": 0, "avg": 0, "lifo": len(lots) - 1, "hifo": max(range(len(lots)), key=lambda i: lots[i][1])}[method]
                take = min(need, lots[idx][0])
                cost += take * lots[idx][1]
                lots[idx][0] -= take
                need -= take
                if lots[idx][0] <= EPS:
                    lots.pop(idx)
            realized += t["units"] * t["price"] - (t.get("fees") or 0.0) - cost
        held = sum(l[0] for l in lots)
        basis = sum(l[0] * l[1] for l in lots)
        unreal = held * last_price - basis if last_price is not None else None
        out[method] = {"basis": _money(basis), "realized": _money(realized), "unrealized": _money(unreal) if unreal is not None else None,
                       "total": _money(realized + unreal) if unreal is not None else None}
    return out


def allocation(rows: list[dict[str, Any]], depots: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Aufteilung des Depotwerts (T-038) nach Anlageklasse (Feld `asset_class` der Position, leer = „Ohne Anlageklasse“), nach Depot und nach
    Anbieter (Feld `bank` des Depots, sonst Depotname). Nur Positionen mit Wert zählen; Anteile in Prozent des Gesamtwerts."""
    depots = depots or {}
    total = sum(r["value"] for r in rows if r.get("value"))
    out: dict[str, list[dict[str, Any]]] = {}
    for key, label_of in (("asset_class", lambda r: (r.get("asset_class") or "").strip() or "Ohne Anlageklasse"),
                          ("depot", lambda r: (depots.get(r.get("depot") or "") or {}).get("name") or "Ohne Depot"),
                          ("provider", lambda r: ((depots.get(r.get("depot") or "") or {}).get("bank") or (depots.get(r.get("depot") or "") or {}).get("name") or "Ohne Anbieter"))):
        acc: dict[str, float] = {}
        for r in rows:
            if r.get("value"):
                acc[label_of(r)] = acc.get(label_of(r), 0.0) + r["value"]
        out[key] = [{"label": k, "value": _money(v), "percent": round(v / total * 100, 1) if total > EPS else None} for k, v in sorted(acc.items(), key=lambda kv: -kv[1])]
    return {"total": _money(total), **out}


def benchmark(hist: dict[str, float], first: str | None, portfolio_irr: float | None, today: date | None = None) -> dict[str, Any]:
    """Vergleichswert (T-076): Kursentwicklung einer Position vom ersten Tag des Depots (`first`, erster Kurs am oder nach diesem Tag) bis zum letzten Kurs,
    als Gesamtwert und pro Jahr (365 Tage), gegenübergestellt dem geldgewichteten Zinsfuß des Depots. Ohne Kurse alles None."""
    out: dict[str, Any] = {"von": None, "bis": None, "start_kurs": None, "end_kurs": None, "prozent": None, "prozent_pa": None,
                           "depot_irr_prozent": portfolio_irr, "differenz_pa": None}
    if not hist:
        return out
    days = sorted(hist)
    start = next((d for d in days if not first or d >= first), None)
    if start is None or start >= days[-1] or hist[start] <= 0:
        return out
    end = days[-1]
    total = hist[end] / hist[start] - 1
    span = (date.fromisoformat(end) - date.fromisoformat(start)).days
    pa = ((1 + total) ** (365 / span) - 1) if span >= 30 else None  # unter einem Monat ist „pro Jahr“ nicht aussagekräftig
    out.update({"von": start, "bis": end, "start_kurs": hist[start], "end_kurs": hist[end], "prozent": round(total * 100, 2),
                "prozent_pa": round(pa * 100, 2) if pa is not None else None})
    if pa is not None and portfolio_irr is not None:
        out["differenz_pa"] = round(portfolio_irr - pa * 100, 2)
    return out


def price_alerts(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Kursalarme (T-038): Positionen, deren letzter Kurs die Untergrenze (`alert_low`) unterschreitet oder die Obergrenze (`alert_high`) erreicht."""
    out = []
    for r in rows:
        px = r.get("last_price")
        if px is None:
            continue
        lo, hi = r.get("alert_low"), r.get("alert_high")
        if lo is not None and px <= lo:
            out.append({"id": r["id"], "name": r["name"], "kind": "low", "price": px, "limit": lo, "date": r.get("last_price_date")})
        elif hi is not None and px >= hi:
            out.append({"id": r["id"], "name": r["name"], "kind": "high", "price": px, "limit": hi, "date": r.get("last_price_date")})
    return out


def xirr(flows: list[tuple[date, float]]) -> float | None:
    """Geldgewichtete Rendite (interner Zinsfuß, XIRR) in Prozent pro Jahr aus datierten Zahlungen (Einzahlung negativ, Rückfluss positiv).

    None (nicht verfügbar), wenn es keine Zahlung in beide Richtungen gibt, der Zeitraum kürzer als ein Tag ist oder kein Zinsfuß gefunden wird.
    Gelöst per Intervallhalbierung zwischen -99 % und +1000 % (Basis 365 Tage)."""
    flows = [(d, a) for d, a in flows if abs(a) > EPS]
    if len(flows) < 2 or not any(a < 0 for _, a in flows) or not any(a > 0 for _, a in flows):
        return None
    t0 = min(d for d, _ in flows)
    if (max(d for d, _ in flows) - t0).days < 1:
        return None

    def npv(r: float) -> float:
        return sum(a / (1.0 + r) ** ((d - t0).days / 365.0) for d, a in flows)

    lo, hi = -0.99, 10.0
    f_lo, f_hi = npv(lo), npv(hi)
    if f_lo * f_hi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        f_mid = npv(mid)
        if f_lo * f_mid <= 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return round((lo + hi) / 2 * 100, 2)


def twr(txs: list[dict[str, Any]], distributions: list[dict[str, Any]] | None, history: dict[str, float], last_price: float | None,
        last_day: str | None) -> dict[str, Any] | None:
    """Zeitgewichtete Rendite einer Position (Teilzeiträume zwischen den Zahlungen verkettet, Ein-/Auszahlungen ohne Einfluss).

    Bewertet wird mit dem Kurs des Tages (sonst mit dem Kurs der Buchung); fehlt für eine Ausschüttung oder das Ende ein Kurs, ist das Ergebnis
    None (nie 0). Ausschüttungen zählen als Ertrag im Teilzeitraum. Rückgabe: {"prozent": kumuliert, "tage": Dauer, "pa_prozent": p.a. oder None bei < 1 Jahr}."""
    if not txs or last_price is None or not last_day:
        return None
    rank = {"buy": 0, "sell": 1, "dividend": 2}
    ev = [(t["date"], rank[t["side"]], t) for t in txs] + [(d["date"], 2, {"side": "dividend", "amount": d["amount"], "date": d["date"]}) for d in distributions or []]
    ev.sort(key=lambda e: (e[0], e[1]))
    held = 0.0
    v_prev = 0.0
    growth = 1.0
    start = ev[0][0]
    for day, _, t in ev:
        hp = history.get(day)
        if t["side"] == "dividend":
            if hp is None:
                hp = price_for(history, date.fromisoformat(day), "current")
            if hp is None:
                return None
            if v_prev > EPS and held > EPS:
                growth *= (held * hp + t["amount"]) / v_prev
                v_prev = held * hp
            continue
        px = hp if hp is not None else t["price"]
        before = held * px
        if v_prev > EPS and held > EPS:
            growth *= before / v_prev
        held += t["units"] if t["side"] == "buy" else -t["units"]
        v_prev = held * px if held > EPS else 0.0
    if held > EPS:
        if v_prev > EPS:
            growth *= held * last_price / v_prev
        else:
            return None
    days = (date.fromisoformat(last_day) - date.fromisoformat(start)).days
    pct = (growth - 1.0) * 100
    pa = ((growth ** (365.0 / days)) - 1.0) * 100 if days >= 365 and growth > 0 else None
    return {"prozent": round(pct, 2), "tage": days, "pa_prozent": round(pa, 2) if pa is not None else None}


def yearly_history(positions: dict[str, dict[str, Any]], transactions: list[dict[str, Any]], prices: dict[str, dict[str, float]], today: date,
                   position: str | None = None) -> list[dict[str, Any]]:
    """Jahresübersicht der Depotentwicklung (T-011): je Jahr Einzahlungen (Käufe inkl. Gebühren, davon aus Sparplänen), Erlöse, Ausschüttungen,
    Wert zum Jahresende und Wertzuwachs = Wert Ende - Wert Anfang - Einzahlungen + Erlöse (reiner Kurseffekt, ohne Ausschüttungen).
    So sieht man, wie viel vom Depotwachstum aus eigenem Geld (Sparplan, Zukäufe) und wie viel aus Kursen stammt.
    Wert = Bestand zum Stichtag x letzter Kurs bis dahin; fehlt für eine gehaltene Position der Kurs, sind Wert und Wertzuwachs des Jahres None
    (nie 0). Das laufende Jahr endet heute. Mit `position` nur diese Position."""
    pids = [position] if position else list(positions)
    txs = [t for t in transactions if t["position"] in pids]
    dists = [(pid, d) for pid in pids for d in (positions.get(pid, {}).get("distributions") or [])]
    days = [t["date"] for t in txs] + [d["date"] for _, d in dists]
    if not days:
        return []
    first = int(min(days)[:4])
    out: list[dict[str, Any]] = []
    prev_value: float | None = 0.0
    for year in range(first, today.year + 1):
        end = date(year, 12, 31) if year < today.year else today
        iso_end, iso_start = end.isoformat(), f"{year}-01-01"
        buys = sum(t["units"] * t["price"] + (t.get("fees") or 0.0) for t in txs if t["side"] == "buy" and iso_start <= t["date"] <= iso_end)
        plan = sum(t["units"] * t["price"] + (t.get("fees") or 0.0) for t in txs if t["side"] == "buy" and t.get("plan_id") and iso_start <= t["date"] <= iso_end)
        sells = sum(t["units"] * t["price"] - (t.get("fees") or 0.0) for t in txs if t["side"] == "sell" and iso_start <= t["date"] <= iso_end)
        divs = sum(d["amount"] for _, d in dists if iso_start <= d["date"] <= iso_end)
        value: float | None = 0.0
        for pid in pids:
            held = sum(t["units"] if t["side"] == "buy" else -t["units"] for t in txs if t["position"] == pid and t["date"] <= iso_end)
            if held > EPS:
                px = price_for(prices.get(pid, {}), end, "current")
                if px is None:
                    value = None
                    break
                value += held * px
        gain = value - prev_value - buys + sells if value is not None and prev_value is not None else None
        out.append({"year": year, "eingezahlt": _money(buys), "davon_sparplan": _money(plan), "erloes": _money(sells), "ausschuettungen": _money(divs),
                    "wert_ende": _money(value) if value is not None else None, "wertzuwachs": _money(gain) if gain is not None else None,
                    "laufend": year == today.year})
        prev_value = value
    return out


def portfolio_return(positions: dict[str, dict[str, Any]], transactions: list[dict[str, Any]], prices: dict[str, dict[str, float]]) -> dict[str, Any]:
    """Renditen je Position (geldgewichtet p.a. und zeitgewichtet) und für alle Positionen zusammen (geldgewichtet; zeitgewichtet für das
    Gesamtdepot wäre eine Tagesreihe nötig und wird nicht gerechnet). Archivierte Positionen zählen mit, solange sie Buchungen haben."""
    rows = []
    all_flows: list[tuple[date, float]] = []
    total_value = 0.0
    last_day_all: str | None = None
    complete = True
    for pid, pos in positions.items():
        own = [t for t in transactions if t["position"] == pid]
        if not own:
            continue
        hist = prices.get(pid, {})
        last_day = max(hist) if hist else None
        last = hist[last_day] if last_day else None
        h = position_history(own, pos.get("distributions"), last)
        flows = [(date.fromisoformat(r["date"]), r["cash"]) for r in h["rows"]]
        held = h["summary"]["units"]
        irr = None
        if last is not None and last_day:
            fl = flows + ([(date.fromisoformat(last_day), held * last)] if held > EPS else [])
            irr = xirr(fl)
            if held > EPS:
                total_value += held * last
                last_day_all = max(last_day_all or last_day, last_day)
        elif held > EPS:
            complete = False
        all_flows += flows
        rows.append({"id": pid, "name": pos["name"], "irr_prozent": irr, "twr": twr(own, pos.get("distributions"), hist, last, last_day),
                     "wertentwicklung": h["summary"]["wertentwicklung"], "eingesetzt": h["summary"]["eingesetzt"]})
    total = None
    if complete and rows:
        end_day = date.fromisoformat(last_day_all) if last_day_all else max((d for d, _ in all_flows), default=None)
        if end_day:
            total = xirr(all_flows + ([(end_day, total_value)] if total_value > EPS else []))
    return {"positions": rows, "total_irr_prozent": total, "complete": complete}


def position_history(txs: list[dict[str, Any]], distributions: list[dict[str, Any]] | None, last_price: float | None = None) -> dict[str, Any]:
    """Vollständige Verlaufsliste einer Position (T-007): alle Buchungen und Ausschüttungen in zeitlicher Reihenfolge mit laufendem Bestand
    und laufend eingesetztem Geld, dazu eine Summe, die Einzahlungen, Erlöse, Erträge und Wertentwicklung offenlegt.

    Rechenweg (alle Beträge in Euro, gerundet erst bei der Ausgabe):
    - Kauf: Geldabfluss = Stück x Kurs + Gebühren; Verkauf: Geldzufluss = Stück x Kurs - Gebühren; Ausschüttung: Geldzufluss = Nettobetrag
      (Steuern stehen nur als Information dabei und werden nicht noch einmal abgezogen).
    - `eingesetzt` = Summe aller Käufe inkl. Gebühren, `erloes` = Summe der Verkaufserlöse, `ausschuettungen` = Summe der Nettoausschüttungen.
    - `wert` = aktueller Bestand x letzter Kurs (None ohne Kurs).
    - `kursgewinn` = wert + erloes - eingesetzt, `wertentwicklung` = kursgewinn + ausschuettungen (Gesamtertrag seit Erfassung, ohne die
      Gewinnrechnung ab einem Stichtag, die für „G/V gesamt“ gilt).
    Reihenfolge am selben Tag: Käufe, Verkäufe, Ausschüttungen."""
    rank = {"buy": 0, "sell": 1, "dividend": 2}
    events: list[dict[str, Any]] = []
    for t in txs:
        events.append({"kind": t["side"], "id": t.get("id"), "date": t["date"], "units": t["units"], "price": t["price"], "fees": t.get("fees") or 0.0,
                       "tax": t.get("tax"), "note": t.get("note") or "", "status": t.get("status")})
    for d in distributions or []:
        events.append({"kind": "dividend", "id": d.get("id"), "date": d["date"], "units": None, "price": None, "fees": 0.0, "tax": d.get("tax"),
                       "note": d.get("note") or "", "status": None, "amount_net": d["amount"]})
    events.sort(key=lambda e: (e["date"], rank[e["kind"]]))
    held = invested = proceeds = divs = fees = taxes = 0.0
    rows: list[dict[str, Any]] = []
    for e in events:
        if e["kind"] == "buy":
            gross = e["units"] * e["price"]
            cash = -(gross + e["fees"])
            held += e["units"]
            invested += gross + e["fees"]
        elif e["kind"] == "sell":
            gross = e["units"] * e["price"]
            cash = gross - e["fees"]
            held -= e["units"]
            proceeds += cash
        else:
            gross = cash = e["amount_net"]
            divs += cash
        fees += e["fees"]
        taxes += e["tax"] or 0.0
        rows.append({**{k: e[k] for k in ("kind", "id", "date", "units", "price", "fees", "tax", "note", "status")}, "gross": _money(gross), "cash": _money(cash),
                     "units_after": _units(held), "net_invested_after": _money(invested - proceeds - divs)})
    value = held * last_price if last_price is not None else None
    gain = value + proceeds - invested if value is not None else None
    return {
        "rows": rows,
        "summary": {
            "units": _units(held), "eingesetzt": _money(invested), "erloes": _money(proceeds), "ausschuettungen": _money(divs), "gebuehren": _money(fees),
            "steuern": _money(taxes), "wert": _money(value) if value is not None else None, "kursgewinn": _money(gain) if gain is not None else None,
            "wertentwicklung": _money(gain + divs) if gain is not None else None,
            "rendite_prozent": round((gain + divs) / invested * 100, 2) if gain is not None and invested > EPS else None,
            "oversold": held < -EPS,
        },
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


def _add(tot: dict[str, float], res: dict[str, Any], dist: float = 0.0) -> None:
    tot["cost_basis"] += res["cost_basis"]
    tot["realized"] += res["realized"]
    tot["distributions"] += dist
    if res["value"] is not None:
        tot["value"] += res["value"]
        tot["unrealized"] += res["unrealized"]


def _fmt(tot: dict[str, float]) -> dict[str, float]:
    return {k: _money(v) for k, v in tot.items()}


def _zero() -> dict[str, float]:
    return {"cost_basis": 0.0, "value": 0.0, "unrealized": 0.0, "realized": 0.0, "distributions": 0.0}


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
                     "ud": pos.get("ud"), "group": pos.get("group"), "asset_class": pos.get("asset_class"),
                     "alert_low": pos.get("alert_low"), "alert_high": pos.get("alert_high"),
                     "watch": bool(pos.get("watch")), "currency": pos.get("currency"),
                     "last_price": last, "last_price_date": last_date,
                     "hist_pnl": hp or None,
                     "distributions": _money(sum(float(d.get("amount") or 0.0) for d in pos.get("distributions") or [])),
                     "gain_total": _money(hp + res["realized"] + (res["unrealized"] or 0.0)),
                     **res})
        dist = rows[-1]["distributions"]
        _add(tot, res, dist)
        _add(by_depot.setdefault(did or "", _zero()), res, dist)
        _add(by_owner.setdefault(owner_label(depots, did), _zero()), res, dist)
    def _with_hist(t: dict[str, float], h: float) -> dict[str, float]:
        f = _fmt(t)
        return {**f, "hist_pnl": _money(h), "gain_total": _money(h + t["realized"] + t["unrealized"])}

    return {
        "positions": rows,
        "totals": _with_hist(tot, hist_tot[""]),
        "by_depot": {k: _with_hist(v, hist_depot.get(k, 0.0)) for k, v in by_depot.items()},
        "by_owner": {k: _with_hist(v, hist_owner.get(k, 0.0)) for k, v in by_owner.items()},
    }


def gain_as_of(
    positions: dict[str, dict[str, Any]],
    transactions: list[dict[str, Any]],
    prices: dict[str, dict[str, float]],
    start: str | None,
    as_of: date,
) -> float:
    """Gewinn/Verlust seit Kauf (offen + realisiert + historisch) zum Stichtag, gleiche Rechnung wie die Reihe `portfolio_gain_all` (T-153).

    Vor dem Startdatum der Gewinnrechnung gilt nur der manuell eingetragene historische Wert. Käufe und Verkäufe verändern den
    Wert nicht, weil Einstand und realisierter Gewinn mitlaufen.
    """
    iso = as_of.isoformat()
    hist = sum(float(p.get("hist_pnl") or 0.0) for p in positions.values())
    if start and iso < start:
        return _money(hist)
    total = hist
    for pid, pos in positions.items():
        if pos.get("archived"):
            continue
        held = [t for t in transactions if t["position"] == pid and t["date"] <= iso]
        if not held:
            continue
        ph = prices.get(pid, {})
        known = [d for d in ph if d <= iso]
        price = ph[max(known)] if known else None
        res = fifo_since(held, ph, start, price) if start else fifo(held, price)
        total += (res["unrealized"] or 0.0) + res["realized"]
    return _money(total)


def month_gain(
    positions: dict[str, dict[str, Any]],
    transactions: list[dict[str, Any]],
    prices: dict[str, dict[str, float]],
    start: str | None,
    today: date,
) -> float:
    """Ergebnis des laufenden Monats: Gewinn seit Kauf heute minus Gewinn am letzten Tag des Vormonats (T-153)."""
    prev_end = today.replace(day=1) - timedelta(days=1)
    return _money(gain_as_of(positions, transactions, prices, start, today) - gain_as_of(positions, transactions, prices, start, prev_end))
