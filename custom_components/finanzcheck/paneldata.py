"""Datenaufbereitung für das Admin-Panel (ohne Home-Assistant-Abhängigkeit).

Das Panel ist nur für Admins erreichbar (Seitenleiste require_admin + Websocket require_admin).
Deshalb enthält die Antwort auch die vollständigen Depot- und Kontonummern.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from . import accounts, bookings, contracts, depot, onboarding, recurring, rhythm, series, snapshot, taxyear

HISTORY_DAYS = 400


def _overview_by_account(bks: dict, month: str, account_ids: Any = ()) -> dict:
    """Monatsübersicht je Konto (T-081): Schlüssel = Konto-ID, "-" = Umsätze ohne Konto (immer vorhanden, damit die Ansicht nie leer läuft)."""
    keys = {"-", *account_ids, *(b.get("own_account") for b in bks.values() if b.get("own_account"))}
    return {k: bookings.month_overview(bks, month, k) for k in keys}


def _history(store: Any, today: date) -> dict[str, list[list[Any]]]:
    daily = series.compute_daily(
        store.accounts, store.balances, store.positions, store.transactions, store.prices, today, store.depots,
        getattr(store, "pnl_start", None),
    )
    cutoff = (today - timedelta(days=HISTORY_DAYS)).isoformat()
    keep = ("net_worth", "accounts_total", "portfolio_value")
    return {k: [[d.isoformat(), v] for d, v in pts if d.isoformat() >= cutoff] for k, pts in daily.items() if k in keep}


def _contract_fields(b: dict, items: dict) -> dict:
    """Abgeleitete Felder je Umsatz (T-142): `contracts` (erkannte Vertragsnummern) und `collective` (Sammelabbuchung: Anzahl Verträge, passt die Summe)."""
    out: dict[str, Any] = {}
    nrs = contracts.numbers(b, items)
    if nrs:
        out["contracts"] = nrs
    d = contracts.detect(b)
    if d:
        out["collective"] = {"n": d["n"], "ok": d["ok"], "sum": d["sum"]}
    return out


def build_data(store: Any, month: str, today: date, currency: str = "EUR") -> dict[str, Any]:
    snap = snapshot.compute(store, today)
    snap["price_date"] = snap["price_date"].isoformat() if snap["price_date"] else None
    last_prices = {
        pid: {"date": max(h), "price": h[max(h)]} for pid, h in store.prices.items() if h
    }
    actuals = {k.split("|")[0]: v for k, v in store.actuals.items() if k.endswith("|" + month)}
    portfolio = depot.portfolio(
        store.positions, list(store.transactions.values()), store.prices, store.depots,
        getattr(store, "pnl_start", None),
    )
    live = getattr(store, "price_live", {})
    for row in portfolio["positions"]:  # Kurs von heute nur ein Zwischenstand?
        v = live.get(row["id"])
        row["price_live"] = v["time"] if v and v.get("day") == row["last_price_date"] else None
    settings = getattr(store, "settings", None) or {}
    import_log = [  # neueste zuerst; die aufbewahrten manuellen Einträge ("merged") gehören nicht ins Panel, nur ihre Anzahl
        {**{k: e.get(k) for k in ("id", "time", "added", "stats", "skipped", "undone", "files", "possible")}, "kind": e.get("kind"), "merged": len(e.get("merged") or {}), "balances": len(e.get("balances") or [])}
        for e in reversed(settings.get("import_log", []))
    ]
    import hashlib

    csv_profiles = [  # gemerkte CSV-Zuordnungen (Kennung wie store.csv_profile_id)
        {"id": hashlib.sha1("|".join(p.get("header", [])).encode("utf-8")).hexdigest()[:8], "name": p.get("name", ""), "columns": p.get("columns") or [],
         "used": p.get("used")}
        for p in settings.get("csv_profiles", [])
    ]
    tax, lang = settings.get("tax"), getattr(store, "language", "de")
    month_summary = rhythm.month_summary(
        store.items, store.actuals, month, today, store.categories,
        bookings.bank_actuals(getattr(store, "bookings", {}), store.items),
    )
    health = depot.price_health(portfolio["positions"], today)
    health["last_run"] = getattr(store, "price_status", None)
    return {
        "today": today.isoformat(),
        "currency": currency,
        "month": month,
        "categories": store.categories,
        "items": store.items,
        "items_active": bookings.item_activity(store.items, store.categories, getattr(store, "bookings", {}), today),
        "actuals": actuals,
        "month_summary": month_summary,
        "month_status": rhythm.month_status(month_summary, store.items, month, today),
        "bookings": {
            bid: {**{k: v for k, v in b.items() if k not in ("iban", "valuta", "key")}, "purpose": (b.get("purpose") or "")[:180],
                  **({"tax_eff": eff} if (eff := taxyear.booking_effective(b, tax, lang)) else {}), **_contract_fields(b, store.items)}
            for bid, b in getattr(store, "bookings", {}).items()
        },
        "tax": taxyear.setup(tax, store.categories, store.items, lang),
        "rules": getattr(store, "rules", {}),
        "booking_overview": bookings.month_overview(getattr(store, "bookings", {}), month),
        "partials_month": store.partials(month) if hasattr(store, "partials") else {},
        "booking_overview_accounts": _overview_by_account(getattr(store, "bookings", {}), month, list(store.accounts)),
        "default_account": (settings.get("default_account") if settings.get("default_account") in store.accounts else None),
        "depots": store.depots,
        "positions": store.positions,
        "last_prices": last_prices,
        "transactions": store.transactions,
        "plans": store.plans,
        "accounts": store.accounts,
        "account_summary": accounts.summary(store.accounts, store.balances),
        "pnl_start": getattr(store, "pnl_start", None),
        "onboarding": onboarding.status(store),
        "default_rules": bool((getattr(store, "settings", None) or {}).get("default_rules", True)),
        "contract_end_auto": bool((getattr(store, "settings", None) or {}).get("contract_end_auto", False)),
        "contract_expired": recurring.expired_contracts(store.items, today),
        "online_prices": bool((getattr(store, "settings", None) or {}).get("online_prices", False)),
        "portfolio": portfolio,
        "price_health": health,
        "import_log": import_log,
        "csv_profiles": csv_profiles,
        "deleted_count": len(settings.get("deleted_bookings", [])),
        "snapshot": snap,
        "history": _history(store, today),
    }
