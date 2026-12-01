"""Datums-Entität: Startdatum der Gewinn-/Verlustrechnung (vom Nutzer setzbar)."""

from __future__ import annotations

from datetime import date as date_type

from homeassistant.components.date import DateEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    runtime = entry.runtime_data
    async_add_entities([PnlStartDate(runtime.coordinator, entry, runtime.store)])


class PnlStartDate(CoordinatorEntity[DataUpdateCoordinator], DateEntity):
    """Ab diesem Tag zählt die Gewinnrechnung: Bestand zum Kurs dieses Tages ist der Einstand."""

    _attr_has_entity_name = True
    _attr_translation_key = "pnl_start"
    _attr_icon = "mdi:calendar-start"

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry, store) -> None:
        super().__init__(coordinator)
        self._store = store
        self._attr_unique_id = f"{entry.entry_id}_pnl_start"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="FinanzCheck", entry_type=DeviceEntryType.SERVICE
        )

    @property
    def native_value(self) -> date_type | None:
        iso = (self.coordinator.data or {}).get("pnl_start")
        return date_type.fromisoformat(iso) if iso else None

    async def async_set_value(self, value: date_type) -> None:
        self._store.set_pnl_start(value.isoformat())
