"""Verlaufsreihen für die Langzeitstatistik (ohne Home-Assistant-Abhängigkeit).

Tägliche Reihen (Wert am Tagesende):
  accounts_total   Summe der Kontostände (letzter bekannter Stand <= Tag); Verbindlichkeiten (Schulden) zählen negativ, wie beim Sensor
  accounts_assets  Summe der Guthaben (Konten ohne Verbindlichkeit)
  accounts_liabilities  Summe der Schulden (Konten mit Verbindlichkeit, als positiver Betrag)
  portfolio_value  Depotwert (Bestand am Tag x letzter bekannter Kurs <= Tag)
  portfolio_distributions  erhaltene Ausschüttungen (netto) kumuliert bis zum Tag, aktive Positionen (T-155)
  net_worth        Summe aus beiden
  class_<anlageklasse>  Depotwert je Anlageklasse (Feld asset_class der Position, leer = "Ohne Anlageklasse"), T-134
Monatliche Reihen (Wert am Monatsersten):
  budget_<kategorie>_month verfügbares Budget (inkl. Übertrag) je Monat, T-133; die Ausgaben stehen in cat_<kategorie>_month
  plan_<richtung>_month    geplanter Betrag je Richtung
  actual_<richtung>_month  erfasster Ist-Betrag (nur Monate mit mindestens einem Ist-Wert)

Archivierte Konten, Positionen und Posten zählen nicht mit.
"""

from __future__ import annotations

import re
import unicodedata
from bisect import bisect_right
from datetime import date, timedelta
from typing import Any

from . import depot, rhythm

DIRECTIONS = ("expense", "income", "saving", "provision")
DIRECTION_NAMES = {
    "expense": "Ausgaben",
    "income": "Einnahmen",
    "saving": "Sparen",
    "provision": "Vorsorge",
}
STAT_NAMES = {
    "accounts_total": "FinanzCheck Kontostände gesamt",
    "accounts_assets": "FinanzCheck Guthaben auf Konten",
    "accounts_liabilities": "FinanzCheck Schulden",
    "portfolio_value": "FinanzCheck Depotwert",
    "portfolio_cost": "FinanzCheck Depot Einstand",
    "portfolio_unrealized": "FinanzCheck Depot Gewinn/Verlust (offen)",
    "portfolio_realized": "FinanzCheck Depot Gewinn (realisiert)",
    "portfolio_gain_total": "FinanzCheck Depot Gewinn/Verlust gesamt",
    "portfolio_gain_all": "FinanzCheck Depot Gewinn/Verlust seit Kauf (inkl. historisch)",
    "portfolio_distributions": "FinanzCheck Depot Ausschüttungen (netto, kumuliert)",
    "net_worth": "FinanzCheck Vermögen gesamt",
    **{f"plan_{d}_month": f"FinanzCheck Plan {n} (Monat)" for d, n in DIRECTION_NAMES.items()},
    **{f"actual_{d}_month": f"FinanzCheck Ist {n} (Monat)" for d, n in DIRECTION_NAMES.items()},
    "variable_expense_month": "FinanzCheck Laufende Ausgaben (Monat)",
}


def owner_slug(label: str) -> str:
    """"Anna+Ben" -> "anna_ben" (nur a-z, 0-9, _ für die Statistik-ID)."""
    ascii_ = unicodedata.normalize("NFKD", label).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", ascii_.lower()).strip("_") or "ohne_inhaber"


def class_label(position: dict[str, Any]) -> str:
    return (position.get("asset_class") or "").strip() or "Ohne Anlageklasse"


def class_slugs(positions: dict[str, dict[str, Any]]) -> dict[str, str]:
    """Anlageklassen der aktiven Positionen: Slug (Teil der Statistik-ID) -> Name (T-134). Namen mit gleichem Slug fallen zusammen."""
    out: dict[str, str] = {}
    for p in positions.values():
        if not p.get("archived"):
            out.setdefault(owner_slug(class_label(p)), class_label(p))
    return out


def stat_names(depots: dict[str, dict[str, Any]], accounts: dict[str, dict[str, Any]], positions: dict[str, dict[str, Any]] | None = None) -> dict[str, str]:
    """Anzeigenamen aller Statistik-Schlüssel (feste und dynamische je Depot/Inhaber/Konto/Anlageklasse)."""
    names = dict(STAT_NAMES)
    for did, d in depots.items():
        names[f"depot_{did}"] = f"FinanzCheck Depot {d.get('name', did)}"
        names[f"depotgain_{did}"] = f"FinanzCheck Gewinn/Verlust {d.get('name', did)}"
        names[f"depotgainall_{did}"] = f"FinanzCheck Gewinn/Verlust seit Kauf {d.get('name', did)}"
    for label in {depot.owner_label(depots, did) for did in list(depots) + [None]}:
        names[f"owner_{owner_slug(label)}"] = f"FinanzCheck Inhaber {label}"
    for slug, label in class_slugs(positions or {}).items():
        names[f"class_{slug}"] = f"FinanzCheck Anlageklasse {label}"
    for aid, a in accounts.items():
        names[f"account_{aid}"] = f"FinanzCheck Konto {a.get('name', aid)}"
    return names


def compute_daily(
    accounts: dict[str, dict[str, Any]],
    balances: dict[str, dict[str, float]],
    positions: dict[str, dict[str, Any]],
    transactions: dict[str, dict[str, Any]],
    prices: dict[str, dict[str, float]],
    last: date,
    depots: dict[str, dict[str, Any]] | None = None,
    pnl_start: str | None = None,
) -> dict[str, list[tuple[date, float]]]:
    depots = depots or {}
    tx = [t for t in transactions.values() if date.fromisoformat(t["date"]) <= last]
    acc_hist = {
        aid: sorted(h.items())
        for aid, h in balances.items()
        if aid in accounts and not accounts[aid].get("archived") and h
    }
    acc_keys = {aid: [d for d, _ in lst] for aid, lst in acc_hist.items()}
    active_pos = [pid for pid, p in positions.items() if not p.get("archived")]
    price_keys = {pid: sorted(prices.get(pid, {})) for pid in active_pos}
    classes = class_slugs(positions)
    pos_class = {pid: owner_slug(class_label(positions[pid])) for pid in active_pos}
    tx_by_pos: dict[str, list[dict[str, Any]]] = {pid: [] for pid in active_pos}
    for t in tx:
        if t["position"] in tx_by_pos:
            tx_by_pos[t["position"]].append(t)

    starts = [d for lst in acc_hist.values() for d, _ in lst] + [t["date"] for t in tx]
    if not starts:
        return {}
    day = date.fromisoformat(min(starts))
    out: dict[str, list[tuple[date, float]]] = {
        "accounts_total": [], "accounts_assets": [], "accounts_liabilities": [], "portfolio_value": [], "portfolio_cost": [],
        "portfolio_unrealized": [], "portfolio_realized": [], "portfolio_gain_total": [], "net_worth": [],
    }

    def add(key: str, d: date, v: float) -> None:
        out.setdefault(key, []).append((d, round(v, 2)))

    dists = sorted((d["date"], float(d.get("amount") or 0.0)) for pid in active_pos for d in positions[pid].get("distributions") or [] if d.get("date"))
    dist_keys = [d for d, _ in dists]
    dist_cum = [0.0]
    for _, a in dists:
        dist_cum.append(dist_cum[-1] + a)
    hist_total = sum(float(p.get("hist_pnl") or 0.0) for p in positions.values())
    hist_by_depot: dict[str, float] = {}
    for p_ in positions.values():
        if p_.get("hist_pnl"):
            hist_by_depot[p_.get("depot") or ""] = hist_by_depot.get(p_.get("depot") or "", 0.0) + float(p_["hist_pnl"])
    while day <= last:
        iso = day.isoformat()
        total = assets = liabilities = 0.0
        for aid, lst in acc_hist.items():
            i = bisect_right(acc_keys[aid], iso)
            bal = lst[i - 1][1] if i else 0.0
            if accounts[aid].get("liability"):  # Schuld: Stand ist der Schuldbetrag, in der Summe negativ (wie accounts.summary und der Sensor)
                total -= bal
                liabilities += bal
            else:
                total += bal
                assets += bal
            add(f"account_{aid}", day, bal)
        value = cost = realized = 0.0
        by_depot: dict[str, float] = {}
        by_depot_cost: dict[str, float] = {}
        by_owner: dict[str, float] = {}
        by_class: dict[str, float] = {}
        by_depot_real: dict[str, float] = {}
        for pid in active_pos:
            held = [t for t in tx_by_pos[pid] if t["date"] <= iso]
            if not held:
                continue
            keys = price_keys[pid]
            k = bisect_right(keys, iso)
            price = prices[pid][keys[k - 1]] if k else None
            if pnl_start and iso >= pnl_start:
                res = depot.fifo_since(held, prices.get(pid, {}), pnl_start, price)
            else:
                res = depot.fifo(held, price)
                if pnl_start:  # vor dem Startdatum gibt es keine Gewinnrechnung: Einstand = Wert
                    res = {**res, "cost_basis": res["value"] or 0.0}
            cost += res["cost_basis"]
            if not pnl_start or iso >= pnl_start:  # realisierte Gewinne zählen erst ab dem Startdatum
                realized += res["realized"]
                by_depot_real[positions[pid].get("depot") or ""] = by_depot_real.get(positions[pid].get("depot") or "", 0.0) + res["realized"]
            v = res["value"] or 0.0
            value += v
            did = positions[pid].get("depot")
            by_depot_cost[did or ""] = by_depot_cost.get(did or "", 0.0) + res["cost_basis"]
            by_depot[did or ""] = by_depot.get(did or "", 0.0) + v
            label = depot.owner_label(depots, did)
            by_owner[label] = by_owner.get(label, 0.0) + v
            by_class[pos_class[pid]] = by_class.get(pos_class[pid], 0.0) + v
        add("accounts_total", day, total)
        add("accounts_assets", day, assets)
        add("accounts_liabilities", day, liabilities)
        add("portfolio_value", day, value)
        add("portfolio_cost", day, cost)
        add("portfolio_unrealized", day, value - cost)
        add("portfolio_realized", day, realized)
        add("portfolio_gain_total", day, value - cost + realized)
        if dists:
            add("portfolio_distributions", day, dist_cum[bisect_right(dist_keys, iso)])
        if hist_total and pnl_start and iso >= pnl_start:  # historischer Wert gilt bis zum Startdatum, danach rechnet FinanzCheck selbst
            add("portfolio_gain_all", day, hist_total + value - cost + realized)
        add("net_worth", day, total + value)
        for did in {d or "" for d in [positions[p].get("depot") for p in active_pos]}:
            if did:
                add(f"depot_{did}", day, by_depot.get(did, 0.0))
                add(f"depotgain_{did}", day, by_depot.get(did, 0.0) - by_depot_cost.get(did, 0.0))
                if pnl_start and iso >= pnl_start and (hist_by_depot or by_depot_real):  # offen + realisiert + historisch (manuell)
                    add(f"depotgainall_{did}", day, by_depot.get(did, 0.0) - by_depot_cost.get(did, 0.0) + by_depot_real.get(did, 0.0) + hist_by_depot.get(did, 0.0))
        for label in {depot.owner_label(depots, did) for did in list(depots) + [None]}:
            add(f"owner_{owner_slug(label)}", day, by_owner.get(label, 0.0))
        for slug in classes:
            add(f"class_{slug}", day, by_class.get(slug, 0.0))
        day += timedelta(days=1)
    return out


def compute_monthly(
    items: dict[str, dict[str, Any]],
    actuals: dict[str, float],
    today: date,
    categories: dict[str, dict[str, Any]] | None = None,
    bank_actuals: dict[str, float] | None = None,
    variable_by_month: dict[str, float] | None = None,
    category_month: dict[str, dict[str, Any]] | None = None,
    budget_month: dict[str, dict[str, Any]] | None = None,
) -> dict[str, list[tuple[date, float]]]:
    out: dict[str, list[tuple[date, float]]] = {}
    for ym, value in (variable_by_month or {}).items():
        y_, m_ = rhythm.parse_ym(ym)
        if (y_, m_) <= (today.year, today.month):
            out.setdefault("variable_expense_month", []).append((date(y_, m_, 1), value))
    for slug, entry in (category_month or {}).items():
        for ym, value in sorted(entry["months"].items()):
            y_, m_ = rhythm.parse_ym(ym)
            if (y_, m_) <= (today.year, today.month):
                out.setdefault(f"cat_{slug}_month", []).append((date(y_, m_, 1), value))
    for slug, entry in (budget_month or {}).items():  # T-133: verfügbares Budget je Monat
        for ym, value in sorted(entry["months"].items()):
            y_, m_ = rhythm.parse_ym(ym)
            if (y_, m_) <= (today.year, today.month):
                out.setdefault(f"budget_{slug}_month", []).append((date(y_, m_, 1), value))
    starts = [
        i.get("start") or i["amounts"][0]["from"]
        for i in items.values()
        if i.get("amounts") and not i.get("archived")
    ]
    if not starts:
        return out
    y, m = rhythm.parse_ym(min(starts))
    while (y, m) <= (today.year, today.month):
        ym = f"{y:04d}-{m:02d}"
        summary = rhythm.month_summary(items, actuals, ym, today, categories, bank_actuals)
        for d in DIRECTIONS:
            plan = summary["totals"].get(d, {}).get("plan", 0.0)
            out.setdefault(f"plan_{d}_month", []).append((date(y, m, 1), plan))
            if any(r["direction"] == d and r["actual"] is not None for r in summary["items"]):
                out.setdefault(f"actual_{d}_month", []).append(
                    (date(y, m, 1), summary["totals"][d]["actual"])
                )
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out
