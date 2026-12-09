"""Momentaufnahme aller Sensorwerte (ohne Home-Assistant-Abhängigkeit).

Es werden nur aggregierte Summen geliefert, keine Namen, Nummern oder Einzelposten.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from . import accounts, bookings, budget, depot, outlook, recurring, rhythm


def _next_month(today: date) -> str:
    y, m = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
    return f"{y:04d}-{m:02d}"


def compute(store: Any, today: date) -> dict[str, Any]:
    """store braucht die Attribute items, actuals, positions, transactions, prices, accounts, balances."""
    ym = today.strftime("%Y-%m")
    cats = getattr(store, "categories", {})
    bks = getattr(store, "bookings", {})
    bank = bookings.bank_actuals(bks, store.items)
    cur = rhythm.month_summary(store.items, store.actuals, ym, today, cats, bank)
    nxt = rhythm.month_summary(store.items, store.actuals, _next_month(today))

    def total(summary: dict[str, Any], direction: str, key: str) -> float:
        return summary["totals"].get(direction, {}).get(key, 0.0)

    def actual(direction: str) -> float | None:
        # Nur melden, wenn für die Richtung Ist-Werte erfasst sind oder automatische Posten existieren
        # (dann ist "0 bisher" korrekt, solange noch nichts fällig war).
        if any(r["direction"] == direction and (r["actual"] is not None or r.get("auto_enabled")) for r in cur["items"]):
            return round(total(cur, direction, "actual"), 2)
        return None

    start = getattr(store, "pnl_start", None)
    pf = depot.portfolio(store.positions, list(store.transactions.values()), store.prices, None, start)["totals"]
    acc_sum = accounts.summary(store.accounts, store.balances)
    acc_total = acc_sum["total"]
    dates = [d for hist in store.prices.values() for d in hist]
    live = {
        pid: v for pid, v in getattr(store, "price_live", {}).items()
        if pid in store.positions and not store.positions[pid].get("archived")
        and v.get("day") in store.prices.get(pid, {})
    }
    cal = outlook.calendar_month(store.items, cats, bks, ym, today)
    fc = outlook.forecast(store.items, cats, bks, ym, today)
    stat = budget.status(cats, bookings.spending_by_category_month(bks, cats), ym, months=1)
    dist = round(sum(float(d.get("amount") or 0.0) for p in store.positions.values() if not p.get("archived") for d in p.get("distributions") or []), 2)
    return {
        "upcoming_expense_open": cal["expense_open"],
        "forecast_expense": fc["forecast"],
        "budget_over_count": sum(1 for b in stat if b["level"] == "over"),
        "budget_warn_count": sum(1 for b in stat if b["level"] == "warn"),
        "item_alert_count": len(recurring.alerts(store.items, {k: v for k, v in bks.items()}, today)),
        "portfolio_distributions": dist,
        "price_alert_count": len(depot.price_alerts(depot.portfolio(store.positions, list(store.transactions.values()), store.prices, None, start)["positions"])),
        "plan_expense": round(total(cur, "expense", "plan"), 2),
        "actual_expense": actual("expense"),
        "plan_income": round(total(cur, "income", "plan"), 2),
        "actual_income": actual("income"),
        "plan_balance": round(total(cur, "income", "plan") - total(cur, "expense", "plan"), 2),
        "plan_provision": round(total(cur, "saving", "plan") + total(cur, "provision", "plan"), 2),
        "plan_expense_next": round(total(nxt, "expense", "plan"), 2),
        "portfolio_value": pf["value"],
        "portfolio_cost": pf["cost_basis"],
        "portfolio_unrealized": pf["unrealized"],
        "portfolio_realized": pf["realized"],
        "portfolio_hist": pf["hist_pnl"],
        "portfolio_gain_all": pf["gain_total"],
        "accounts_total": acc_total,
        "accounts_assets": acc_sum["assets"],
        "accounts_liabilities": acc_sum["liabilities"],
        "net_worth": round(pf["value"] + acc_total, 2),
        "pending_confirm": sum(1 for t in store.transactions.values() if t.get("status") == "auto"),
        "price_date": date.fromisoformat(max(dates)) if dates else None,
        "price_live_count": len(live),
        "price_live_time": max((v["time"] for v in live.values()), default=None),
        "pnl_start": start,
        "variable_expense": bookings.month_overview(bks, ym)["variable_expense"],
        # T-153: Ist von Sparen und Vorsorge (gleiche Grundlage wie der Plan-Sensor) und Depot-Ergebnis des laufenden Monats
        "actual_provision": round(total(cur, "saving", "actual") + total(cur, "provision", "actual"), 2),
        "portfolio_month_gain": depot.month_gain(store.positions, list(store.transactions.values()), store.prices, start, today),
    }
