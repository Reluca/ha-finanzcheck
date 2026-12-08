"""Import der Verlaufsreihen als externe Langzeitstatistik (Quelle für Grafana/Verlaufsdiagramme).

Statistik-IDs: finanzcheck:<schlüssel> (siehe series.STAT_NAMES), Einheit = Währung von Home Assistant (Standard EUR), Mittelwert/Min/Max = Wert.
Erneutes Importieren überschreibt dieselben Zeitpunkte, daher ist ein vollständiger Neuaufbau unkritisch.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from . import bookings, budget, series
from .const import DOMAIN, currency


async def async_rebuild(hass: HomeAssistant, store: Any) -> dict[str, int]:
    """Alle Reihen neu berechnen und importieren. Gibt Anzahl der Punkte je Statistik zurück."""
    from homeassistant.components.recorder.models import (
        StatisticData,
        StatisticMeanType,
        StatisticMetaData,
    )
    from homeassistant.components.recorder.statistics import async_add_external_statistics

    today = dt_util.now().date()
    cur = currency(hass)
    cat_month = bookings.spending_by_category_month(store.bookings, store.categories)
    budget_month = budget.month_series(store.categories, cat_month, today)
    all_series = {
        **series.compute_daily(
            store.accounts, store.balances, store.positions, store.transactions, store.prices, today, store.depots,
            getattr(store, "pnl_start", None),
        ),
        **series.compute_monthly(
            store.items, store.actuals, today, store.categories,
            bookings.bank_actuals(store.bookings, store.items), bookings.variable_expense_by_month(store.bookings), cat_month,
            budget_month,
        ),
    }
    names = series.stat_names(store.depots, store.accounts, store.positions)
    names.update(bookings.category_month_names(cat_month))
    names.update(budget.month_series_names(budget_month))
    counts: dict[str, int] = {}
    for key, points in all_series.items():
        if not points:
            continue
        metadata = StatisticMetaData(
            mean_type=StatisticMeanType.ARITHMETIC,
            has_sum=False,
            name=names.get(key, f"FinanzCheck {key}"),
            source=DOMAIN,
            statistic_id=f"{DOMAIN}:{key}",
            unit_class=None,
            unit_of_measurement=cur,
        )
        data = [
            StatisticData(start=dt_util.start_of_local_day(day), mean=value, min=value, max=value)
            for day, value in points
        ]
        async_add_external_statistics(hass, metadata, data)
        counts[key] = len(data)
    return counts
