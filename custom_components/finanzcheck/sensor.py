"""Aggregierte Sensoren (nur Summen, keine Namen/Nummern/Einzelposten)."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .const import DEFAULT_CURRENCY, DOMAIN, currency


def _eur(key: str, name: str, icon: str) -> SensorEntityDescription:
    """`name` ist nur eine Gedächtnisstütze im Code; angezeigt wird die Übersetzung (strings.json, translation_key = key)."""
    return SensorEntityDescription(
        key=key,
        translation_key=key,
        icon=icon,
        native_unit_of_measurement=DEFAULT_CURRENCY,  # wird je Installation durch die HA-Währung ersetzt (FinanzSensor)
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
    )


DESCRIPTIONS: tuple[SensorEntityDescription, ...] = (
    _eur("plan_expense", "Ausgaben Plan (Monat)", "mdi:cash-minus"),
    _eur("actual_expense", "Ausgaben Ist (Monat)", "mdi:cash-check"),
    _eur("plan_income", "Einnahmen Plan (Monat)", "mdi:cash-plus"),
    _eur("actual_income", "Einnahmen Ist (Monat)", "mdi:cash-check"),
    _eur("plan_balance", "Saldo Plan (Monat)", "mdi:scale-balance"),
    _eur("plan_provision", "Sparen und Vorsorge Plan (Monat)", "mdi:piggy-bank"),
    _eur("plan_expense_next", "Ausgaben Plan (nächster Monat)", "mdi:calendar-arrow-right"),
    _eur("variable_expense", "Laufende Ausgaben (Monat)", "mdi:cart"),
    _eur("portfolio_value", "Depotwert", "mdi:chart-line"),
    _eur("portfolio_cost", "Depot Einstandswert", "mdi:cash-register"),
    _eur("portfolio_unrealized", "Depot Gewinn/Verlust (offen)", "mdi:trending-up"),
    _eur("portfolio_realized", "Depot Gewinn (realisiert)", "mdi:cash-lock"),
    _eur("portfolio_hist", "Depot Gewinn/Verlust (historisch, bis Startdatum)", "mdi:history"),
    _eur("portfolio_gain_all", "Depot Gewinn/Verlust seit Kauf", "mdi:sigma"),
    _eur("accounts_total", "Kontostände gesamt", "mdi:bank"),
    _eur("accounts_assets", "Guthaben auf Konten", "mdi:bank-plus"),
    _eur("accounts_liabilities", "Schulden", "mdi:bank-minus"),
    _eur("net_worth", "Vermögen gesamt", "mdi:wallet"),
    _eur("upcoming_expense_open", "Noch offene fällige Ausgaben (Monat)", "mdi:calendar-clock"),
    _eur("forecast_expense", "Prognose Ausgaben (Monat)", "mdi:chart-timeline-variant"),
    _eur("portfolio_distributions", "Depot Ausschüttungen (netto)", "mdi:cash-plus"),
    _eur("actual_provision", "Sparen und Vorsorge Ist (Monat)", "mdi:piggy-bank-outline"),
    _eur("portfolio_month_gain", "Depot Gewinn/Verlust (aktueller Monat)", "mdi:calendar-month"),
    SensorEntityDescription(key="budget_over_count", translation_key="budget_over_count", icon="mdi:alert-circle", state_class=SensorStateClass.MEASUREMENT),
    SensorEntityDescription(key="budget_warn_count", translation_key="budget_warn_count", icon="mdi:alert", state_class=SensorStateClass.MEASUREMENT),
    SensorEntityDescription(key="price_alert_count", translation_key="price_alert_count", icon="mdi:bell-ring", state_class=SensorStateClass.MEASUREMENT),
    SensorEntityDescription(key="item_alert_count", translation_key="item_alert_count", icon="mdi:bell-alert", state_class=SensorStateClass.MEASUREMENT),
    SensorEntityDescription(
        key="pending_confirm",
        translation_key="pending_confirm",
        icon="mdi:check-decagram",
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="price_date",
        translation_key="price_date",
        icon="mdi:calendar-check",
        device_class=SensorDeviceClass.DATE,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data.coordinator
    async_add_entities(FinanzSensor(coordinator, entry, d) for d in DESCRIPTIONS)


class FinanzSensor(CoordinatorEntity[DataUpdateCoordinator], SensorEntity):
    _attr_has_entity_name = True

    def __init__(
        self, coordinator: DataUpdateCoordinator, entry: ConfigEntry, description: SensorEntityDescription
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        if description.native_unit_of_measurement == DEFAULT_CURRENCY:
            self._attr_native_unit_of_measurement = currency(coordinator.hass)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="FinanzCheck",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get(self.entity_description.key)

    @property
    def extra_state_attributes(self):
        """Beim Sensor „Letzter Kurs“: wie viele Kurse von heute noch Zwischenstände sind und von wann."""
        if self.entity_description.key != "price_date":
            return None
        data = self.coordinator.data or {}
        return {"zwischenstaende": data.get("price_live_count", 0), "stand_uhrzeit": data.get("price_live_time")}
