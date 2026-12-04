"""FinanzCheck: privater Finanzcheck für Home Assistant (lokal, nur Admin)."""

from __future__ import annotations

import inspect
import json
import logging
import os
from datetime import date, timedelta
from types import SimpleNamespace

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import ConfigEntryError, HomeAssistantError, Unauthorized
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import (
    async_call_later,
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from . import accounts as acc
from . import depot, rhythm
from . import prices as pr
from . import bookings as bk
from . import dataexport, importer, onboarding, panel, pricecsv
from . import snapshot as snap
from . import stats
from .const import CONF_ALPHAVANTAGE_KEY, DOMAIN, PANEL_VERSION, currency, user_allowed
from .store import FinanzStore

_LOGGER = logging.getLogger(__name__)
PLATFORMS = ["sensor", "date"]

YM = vol.All(cv.string, vol.Match(r"^\d{4}-(0[1-9]|1[0-2])$"))
DAY = vol.All(cv.string, vol.Match(r"^\d{4}-\d{2}-\d{2}$"))
DUE_DAY = vol.Any(vol.All(int, vol.Range(min=1, max=31)), "end")  # Fälligkeitstag im Monat oder "end" = Monatsende
POS_NUM = vol.All(vol.Coerce(float), vol.Range(min=0, min_included=False))
SIZE = vol.All(
    {
        vol.Optional("units"): POS_NUM,
        vol.Optional("amount"): POS_NUM,
        vol.Optional("percent"): vol.All(vol.Coerce(float), vol.Range(min=0, max=100, min_included=False)),
    },
    vol.Length(min=1, max=1),
)
PLAN_FIELDS = {
    vol.Optional("to_position"): cv.string,
    vol.Optional("date"): DAY,
    vol.Optional("rhythm"): vol.Any(
        vol.Schema({vol.Required("every"): vol.All(int, vol.Range(min=1, max=120)), vol.Optional("from"): YM}),
        vol.Schema({vol.Required("months"): [vol.All(int, vol.Range(min=1, max=12))]}),
    ),
    vol.Optional("day"): vol.All(int, vol.Range(min=1, max=31)),
    vol.Optional("start"): DAY,
    vol.Optional("end"): DAY,
    vol.Optional("price_mode"): vol.In(depot.PRICE_MODES),
    vol.Optional("overrides"): {DAY: vol.Any(None, SIZE)},
    vol.Optional("fees"): vol.All(vol.Coerce(float), vol.Range(min=0)),
}
RHYTHM = vol.Any(
    vol.Schema(
        {vol.Required("every"): vol.All(int, vol.Range(min=1, max=120)), vol.Optional("from"): YM}
    ),
    vol.Schema({vol.Required("months"): [vol.All(int, vol.Range(min=1, max=12))]}),
)

SCHEMAS = {
    "add_category": vol.Schema(
        {
            vol.Required("name"): cv.string,
            vol.Required("direction"): cv.string,
            vol.Optional("group"): cv.string,
            vol.Optional("icon"): cv.string,
            vol.Optional("color"): cv.string,
            vol.Optional("extra_fields"): [cv.string],
            vol.Optional("auto_actual"): cv.boolean,
        }
    ),
    "update_category": vol.Schema(
        {
            vol.Required("id"): cv.string,
            vol.Optional("name"): cv.string,
            vol.Optional("group"): cv.string,
            vol.Optional("icon"): cv.string,
            vol.Optional("color"): cv.string,
            vol.Optional("extra_fields"): [cv.string],
            vol.Optional("auto_actual"): cv.boolean,
            vol.Optional("archived"): cv.boolean,
        }
    ),
    "add_item": vol.Schema(
        {
            vol.Required("name"): cv.string,
            vol.Required("category"): cv.string,
            vol.Required("amount"): vol.Coerce(float),
            vol.Required("amount_from"): YM,
            vol.Required("rhythm"): RHYTHM,
            vol.Optional("direction"): cv.string,
            vol.Optional("due_day"): DUE_DAY,
            vol.Optional("auto_actual"): vol.Any(None, cv.boolean),
            vol.Optional("start"): YM,
            vol.Optional("end"): YM,
            vol.Optional("extra"): dict,
            vol.Optional("note"): cv.string,
        }
    ),
    "update_item": vol.Schema(
        {
            vol.Required("id"): cv.string,
            vol.Optional("name"): cv.string,
            vol.Optional("category"): cv.string,
            vol.Optional("rhythm"): RHYTHM,
            vol.Optional("due_day"): DUE_DAY,
            vol.Optional("auto_actual"): vol.Any(None, cv.boolean),
            vol.Optional("start"): YM,
            vol.Optional("end"): vol.Any(None, YM),
            vol.Optional("extra"): dict,
            vol.Optional("note"): cv.string,
            vol.Optional("archived"): cv.boolean,
        }
    ),
    "set_amount": vol.Schema(
        {
            vol.Required("id"): cv.string,
            vol.Required("amount_from"): YM,
            vol.Required("amount"): vol.Coerce(float),
        }
    ),
    "set_actual": vol.Schema(
        {
            vol.Required("id"): cv.string,
            vol.Required("month"): YM,
            vol.Optional("amount"): vol.Any(None, vol.Coerce(float)),
        }
    ),
    "get_month": vol.Schema({vol.Required("month"): YM}),
    "list_data": vol.Schema({}),
    "add_depot": vol.Schema(
        {
            vol.Required("name"): cv.string,
            vol.Required("owners"): [cv.string],
            vol.Optional("number"): cv.string,
            vol.Optional("bank"): cv.string,
            vol.Optional("kind"): cv.string,
        }
    ),
    "update_depot": vol.Schema(
        {
            vol.Required("id"): cv.string,
            vol.Optional("name"): cv.string,
            vol.Optional("owners"): [cv.string],
            vol.Optional("number"): cv.string,
            vol.Optional("bank"): cv.string,
            vol.Optional("kind"): cv.string,
            vol.Optional("archived"): cv.boolean,
        }
    ),
    "add_position": vol.Schema(
        {
            vol.Required("name"): cv.string,
            vol.Optional("isin"): cv.string,
            vol.Optional("asset_class"): cv.string,
            vol.Optional("owner"): cv.string,
            vol.Optional("depot"): cv.string,
            vol.Optional("ud"): cv.string,
            vol.Optional("group"): cv.string,
            vol.Optional("hist_pnl"): vol.Any(None, vol.Coerce(float)),  # Gewinn/Verlust bis zum Startdatum (manuell)
        }
    ),
    "update_position": vol.Schema(
        {
            vol.Required("id"): cv.string,
            vol.Optional("name"): cv.string,
            vol.Optional("isin"): cv.string,
            vol.Optional("asset_class"): cv.string,
            vol.Optional("owner"): cv.string,
            vol.Optional("symbol"): cv.string,  # leer = neu auflösen
            vol.Optional("depot"): cv.string,
            vol.Optional("ud"): cv.string,
            vol.Optional("group"): cv.string,
            vol.Optional("hist_pnl"): vol.Any(None, vol.Coerce(float)),
            vol.Optional("archived"): cv.boolean,
        }
    ),
    "set_price": vol.Schema(
        {
            vol.Required("position"): cv.string,
            vol.Required("date"): DAY,
            vol.Required("price"): POS_NUM,
        }
    ),
    "add_transaction": vol.Schema(
        {
            vol.Required("position"): cv.string,
            vol.Required("date"): DAY,
            vol.Required("side"): vol.In(["buy", "sell"]),
            vol.Required("units"): POS_NUM,
            vol.Required("price"): POS_NUM,
            vol.Optional("fees", default=0.0): vol.All(vol.Coerce(float), vol.Range(min=0)),
            vol.Optional("tax"): vol.Coerce(float),  # abgerechnete Steuern, nur Information
            vol.Optional("note", default=""): cv.string,
        }
    ),
    "update_transaction": vol.Schema(
        {
            vol.Required("id"): cv.string,
            vol.Optional("date"): DAY,
            vol.Optional("units"): POS_NUM,
            vol.Optional("price"): POS_NUM,
            vol.Optional("fees"): vol.All(vol.Coerce(float), vol.Range(min=0)),
            vol.Optional("note"): cv.string,
            vol.Optional("recompute_pair", default=True): cv.boolean,
        }
    ),
    "delete_transaction": vol.Schema({vol.Required("id"): cv.string}),
    "add_plan": vol.Schema(
        {
            vol.Required("kind"): vol.In(["buy", "sell", "switch"]),
            vol.Required("position"): cv.string,
            vol.Required("size"): SIZE,
            **PLAN_FIELDS,
        }
    ),
    "update_plan": vol.Schema(
        {
            vol.Required("id"): cv.string,
            vol.Optional("size"): SIZE,
            vol.Optional("archived"): cv.boolean,
            **PLAN_FIELDS,
        }
    ),
    "run_plans": vol.Schema({vol.Optional("upto"): DAY}),
    "get_portfolio": vol.Schema({}),
    "refresh_prices": vol.Schema({vol.Optional("position"): cv.string}),
    "add_account": vol.Schema(
        {
            vol.Required("name"): cv.string,
            vol.Optional("bank"): cv.string,
            vol.Optional("number"): cv.string,
            vol.Optional("owner"): cv.string,
            vol.Optional("kind"): cv.string,
            vol.Optional("balance"): vol.Coerce(float),
            vol.Optional("date"): DAY,
        }
    ),
    "update_account": vol.Schema(
        {
            vol.Required("id"): cv.string,
            vol.Optional("name"): cv.string,
            vol.Optional("bank"): cv.string,
            vol.Optional("number"): cv.string,
            vol.Optional("owner"): cv.string,
            vol.Optional("kind"): cv.string,
            vol.Optional("archived"): cv.boolean,
        }
    ),
    "set_balance": vol.Schema(
        {
            vol.Required("account"): cv.string,
            vol.Required("balance"): vol.Coerce(float),
            vol.Optional("date"): DAY,
        }
    ),
    "delete_balance": vol.Schema({vol.Required("account"): cv.string, vol.Required("date"): DAY}),
    "get_accounts": vol.Schema({vol.Optional("upto"): DAY}),
    "rebuild_statistics": vol.Schema({}),
    "set_pnl_start": vol.Schema({vol.Required("date"): DAY}),
    "add_booking": vol.Schema(
        {
            vol.Required("description"): cv.string,
            vol.Required("amount"): POS_NUM,
            vol.Required("date"): DAY,
            vol.Optional("direction", default="expense"): vol.In(["expense", "income"]),
            vol.Optional("category"): cv.string,
            vol.Optional("note"): cv.string,
        }
    ),
    "update_booking": vol.Schema(
        {
            vol.Required("id"): cv.string,
            vol.Optional("description"): cv.string,
            vol.Optional("amount"): POS_NUM,
            vol.Optional("direction"): vol.In(["expense", "income"]),
            vol.Optional("date"): DAY,
            vol.Optional("category"): vol.Any(None, cv.string),
            vol.Optional("item"): vol.Any(None, cv.string),
            vol.Optional("kind"): vol.In(["normal", "transfer"]),
            vol.Optional("account"): vol.Any(None, cv.string),
            vol.Optional("note"): cv.string,
        }
    ),
    "delete_booking": vol.Schema({vol.Required("id"): cv.string}),
    "add_rule": vol.Schema(
        {
            vol.Required("pattern"): cv.string,
            vol.Optional("category"): cv.string,
            vol.Optional("item"): cv.string,
            vol.Optional("sign"): vol.In(["out", "in"]),
            vol.Optional("fallback"): cv.boolean,
        }
    ),
    "update_rule": vol.Schema(
        {
            vol.Required("id"): cv.string,
            vol.Optional("pattern"): cv.string,
            vol.Optional("category"): vol.Any(None, cv.string),
            vol.Optional("item"): vol.Any(None, cv.string),
            vol.Optional("sign"): vol.Any(None, vol.In(["out", "in"])),
            vol.Optional("archived"): cv.boolean,
            vol.Optional("fallback"): cv.boolean,
        }
    ),
    "delete_rule": vol.Schema({vol.Required("id"): cv.string}),
    "suggest_rule": vol.Schema({vol.Required("id"): cv.string}),
    "move_rule": vol.Schema({vol.Required("id"): cv.string, vol.Required("direction"): vol.In(["up", "down"])}),
    "rename_csv_profile": vol.Schema({vol.Required("id"): cv.string, vol.Required("name"): cv.string}),
    "delete_csv_profile": vol.Schema({vol.Required("id"): cv.string}),
    "apply_rules": vol.Schema({vol.Optional("dry_run", default=False): cv.boolean, vol.Optional("ids"): [cv.string],
                             vol.Optional("date_from"): vol.Match(r"^\d{4}-\d{2}-\d{2}$"), vol.Optional("date_to"): vol.Match(r"^\d{4}-\d{2}-\d{2}$")}),
    "import_prices": vol.Schema(
        {
            vol.Required("position"): cv.string,
            vol.Required("csv"): vol.All(cv.string, vol.Length(max=3_000_000)),
            vol.Optional("dry_run", default=True): cv.boolean,
            vol.Optional("date_col"): vol.All(int, vol.Range(min=0, max=50)),
            vol.Optional("price_col"): vol.All(int, vol.Range(min=0, max=50)),
            vol.Optional("date_order", default="dmy"): vol.In(["dmy", "mdy"]),
        }
    ),
    "set_default_rules": vol.Schema({vol.Required("enabled"): cv.boolean}),
    "set_online_prices": vol.Schema({vol.Required("enabled"): cv.boolean}),
    "export_data": vol.Schema({}),
    "apply_starter_pack": vol.Schema({vol.Optional("names"): [cv.string], vol.Optional("language"): cv.string}),
    "set_demo_data": vol.Schema({vol.Required("enabled"): cv.boolean, vol.Optional("language"): cv.string}),
    "dismiss_onboarding": vol.Schema({vol.Optional("dismissed", default=True): cv.boolean}),
    "undo_import": vol.Schema({vol.Required("id"): cv.string, vol.Optional("dry_run", default=True): cv.boolean}),
    "forget_deleted_bookings": vol.Schema({}),
    "import_bookings": vol.Schema(
        {
            vol.Optional("dry_run", default=True): cv.boolean,
            vol.Optional("delete_file", default=True): cv.boolean,
        }
    ),
    "post_transfers": vol.Schema({vol.Optional("dry_run", default=True): cv.boolean}),
    "import_plan": vol.Schema(
        {
            vol.Optional("dry_run", default=True): cv.boolean,
            vol.Optional("delete_file", default=True): cv.boolean,
        }
    ),
}


def _validate_plan(plan: dict) -> None:
    """Formale Plan-Prüfung (Typ-spezifische Pflichtfelder)."""
    if plan["kind"] == "switch" and not plan.get("to_position"):
        raise HomeAssistantError("Umschichtung braucht 'to_position'")
    if plan["kind"] == "buy" and "percent" in plan["size"]:
        raise HomeAssistantError("Kauf unterstützt 'percent' nicht")
    if "date" not in plan and not ("rhythm" in plan and "start" in plan):
        raise HomeAssistantError("Plan braucht 'date' (einmalig) oder 'rhythm' + 'start' (zyklisch)")
    if "date" in plan and "rhythm" in plan:
        raise HomeAssistantError("Plan ist entweder einmalig oder zyklisch")
    if plan.get("price_mode", depot.DEFAULT_PRICE_MODE) not in depot.PRICE_MODES:
        raise HomeAssistantError("Ungültiger price_mode")


async def _require_admin(hass: HomeAssistant, call: ServiceCall) -> None:
    """Nur Admins und freigegebene Benutzer (Automationen/Skripte ohne Benutzerkontext sind erlaubt)."""
    uid = call.context.user_id
    if uid is None:
        return
    user = await hass.auth.async_get_user(uid)
    if not user_allowed(hass, user):
        raise Unauthorized(context=call.context)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    store = FinanzStore(hass)
    await store.async_load()
    if store.blocked:
        raise ConfigEntryError(store.blocked)
    store.ensure_default_pnl_start(dt_util.now().date().isoformat())
    store.ensure_default_language(hass.config.language)
    coordinator: DataUpdateCoordinator = DataUpdateCoordinator(
        hass, _LOGGER, config_entry=entry, name=DOMAIN
    )
    coordinator.async_set_updated_data(snap.compute(store, dt_util.now().date()))
    entry.runtime_data = SimpleNamespace(store=store, coordinator=coordinator)

    def guard(handler):
        async def wrapper(call: ServiceCall):
            await _require_admin(hass, call)
            try:
                result = handler(call)
                if inspect.isawaitable(result):
                    result = await result
                return result
            except KeyError as err:
                raise HomeAssistantError(str(err)) from err

        return wrapper

    def add_category(call):
        d = dict(call.data)
        return {"id": store.add_category(**d)}

    def update_category(call):
        d = dict(call.data)
        store.update_category(d.pop("id"), **d)

    def add_item(call):
        d = dict(call.data)
        cat = store.categories.get(d["category"])
        if cat is None:
            raise KeyError(f"Kategorie {d['category']} unbekannt")
        d.setdefault("direction", cat["direction"])
        d.setdefault("start", d["amount_from"])
        amount, amount_from = d.pop("amount"), d.pop("amount_from")
        return {"id": store.add_item(amount, amount_from, **d)}

    def update_item(call):
        d = dict(call.data)
        store.update_item(d.pop("id"), **d)

    def set_amount(call):
        store.set_amount(call.data["id"], call.data["amount_from"], call.data["amount"])

    def set_actual(call):
        store.set_actual(call.data["id"], call.data["month"], call.data.get("amount"))

    def get_month(call):
        return rhythm.month_summary(store.items, store.actuals, call.data["month"])

    def list_data(call):
        return {
            "categories": store.categories,
            "items": store.items,
            "depots": store.depots,
            "positions": store.positions,
            "plans": store.plans,
            "transactions": store.transactions,
            "accounts": store.accounts,
            "balances": store.balances,
        }

    def add_account(call):
        d = dict(call.data)
        balance, day = d.pop("balance", None), d.pop("date", None)
        aid = store.add_account(**d)
        if balance is not None:
            store.set_balance(aid, day or dt_util.now().date().isoformat(), balance)
        return {"id": aid}

    def update_account(call):
        d = dict(call.data)
        store.update_account(d.pop("id"), **d)

    def set_balance(call):
        day = call.data.get("date") or dt_util.now().date().isoformat()
        store.set_balance(call.data["account"], day, call.data["balance"])

    def delete_balance(call):
        store.delete_balance(call.data["account"], call.data["date"])

    def get_accounts(call):
        return acc.summary(store.accounts, store.balances, call.data.get("upto"))

    async def _refresh(only: str | None = None) -> dict[str, str]:
        """Kurse aller (oder einer) Position(en) von Yahoo holen und speichern; ohne Treffer Alpha Vantage (wenn ein Schlüssel eingetragen ist)."""
        if not pr.online_enabled(store.settings):
            return {}  # Online-Kursabfrage ist ausgeschaltet: kein Netzwerkaufruf
        session = async_get_clientsession(hass)
        provider = pr.YahooProvider(session)
        av_key = (entry.options.get(CONF_ALPHAVANTAGE_KEY) or "").strip()
        av = pr.AlphaVantageProvider(session, av_key) if av_key else None
        av_blocked = False
        report: dict[str, str] = {}
        failed: dict[str, str] = {}  # Positionen ohne neuen Kurs in diesem Lauf (für den Hinweis im Panel)
        for pid, pos in list(store.positions.items()):
            if only and pid != only:
                continue
            if pos.get("archived") or not (pos.get("isin") or pos.get("symbol")):
                continue
            try:
                found = await provider.async_find(
                    pos.get("isin"), pos.get("symbol"), "1mo" if store.prices.get(pid) else "1y", currency(hass)
                )
                if not found and av and not av_blocked:
                    try:
                        alt = await av.async_find(
                            pos.get("isin"), pos.get("symbol"), pos.get("symbol_alt"), currency(hass), dt_util.now().date().isoformat()
                        )
                    except pr.RateLimited as err:
                        av_blocked = True  # Tageskontingent leer: für diesen Lauf nichts mehr bei Alpha Vantage versuchen
                        report[pid] = f"Yahoo ohne Treffer, Alpha Vantage: Abruflimit erreicht ({err})"
                        failed[pid] = "limit"
                        continue
                    if alt:
                        symbol2, hist2 = alt
                        if symbol2 != pos.get("symbol_alt"):
                            store.update_position(pid, symbol_alt=symbol2)
                        live_old = store.price_live.get(pid)
                        keep = live_old if live_old and live_old.get("day") not in hist2 else None
                        report[pid] = f"{store.set_prices(pid, hist2, keep)} neue/geänderte Kurse (Alpha Vantage {symbol2})"
                        continue
                if not found:
                    report[pid] = f"kein Kurs in {currency(hass)} gefunden (Kurs manuell mit set_price oder per CSV eintragen)"
                    failed[pid] = "none"
                    continue
                symbol, hist, live = found
                if symbol != pos.get("symbol"):
                    store.update_position(pid, symbol=symbol)
                note = f", Zwischenstand {live['time']}" if live else ""
                report[pid] = f"{store.set_prices(pid, hist, live)} neue/geänderte Kurse ({symbol}{note})"
            except Exception as err:  # noqa: BLE001 - eine Position darf die anderen nicht stoppen
                _LOGGER.warning("Kursabruf für Position %s fehlgeschlagen: %s", pid, type(err).__name__)
                report[pid] = f"Fehler: {type(err).__name__}"
                failed[pid] = "error"
        if not only:  # nur ein vollständiger Lauf beschreibt den Gesamtzustand
            store.price_status = {"time": dt_util.now().isoformat(timespec="minutes"), "failed": failed}
        return report

    async def import_plan(call):
        """Importplan aus <config>/finanzcheck_import/import_plan.json einspielen (Standard: Probelauf)."""
        path = hass.config.path("finanzcheck_import", "import_plan.json")

        def _read() -> dict:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)

        try:
            plan = await hass.async_add_executor_job(_read)
        except FileNotFoundError as err:
            raise HomeAssistantError("Es liegt kein Importplan bereit (Datei finanzcheck_import/import_plan.json fehlt). Dieser Knopf ist nur für fertige Importpläne. Kontoauszüge importierst du im Reiter „Import“ mit „Kontoauszug hochladen“.") from err
        except ValueError as err:
            raise HomeAssistantError("import_plan.json ist kein gültiges JSON") from err
        try:
            # Immer zuerst auf einer Kopie prüfen, damit bei Fehlern nichts halb geschrieben wird
            counts = importer.apply_plan(importer.DryStore(store), plan)
            dry_run = call.data["dry_run"]
            if not dry_run:
                counts = importer.apply_plan(store, plan)
        except (KeyError, ValueError) as err:
            raise HomeAssistantError(f"Import abgebrochen, nichts geschrieben: {err}") from err
        deleted = False
        if not dry_run and call.data["delete_file"]:
            await hass.async_add_executor_job(os.remove, path)
            deleted = True
        return {"dry_run": dry_run, "file_deleted": deleted, **counts}

    def add_booking(call):
        d = dict(call.data)
        sign = -1 if d.pop("direction") == "expense" else 1
        rec = {"counterparty": d.pop("description"), "purpose": "", "amount": round(sign * d.pop("amount"), 2), "date": d.pop("date")}
        rec["valuta"] = rec["date"]
        if d.get("category"):
            rec["category"], rec["locked"] = d.pop("category"), True
        else:
            d.pop("category", None)
            name = "Sonstige Ausgaben" if rec["amount"] < 0 else "Sonstige Einnahmen"
            rec["category"] = store.category_by_name(name)
        rec.update(d)
        bid = store.add_booking(**rec)
        if not rec.get("locked"):  # keine Kategorie gewählt: Regeln auf die Beschreibung anwenden (eigene und Standardregeln)
            bk.reclassify({bid: store.bookings[bid]}, store.items, store.accounts, store.rules, store.category_by_name)
            store.save()
        return {"id": bid}

    def update_booking(call):
        d = dict(call.data)
        bid = d.pop("id")
        b = store.bookings.get(bid)
        if b is None:
            raise KeyError(f"Umsatz {bid} unbekannt")
        fields: dict = {}
        if b.get("source") == "manual":
            if "description" in d:
                fields["counterparty"] = d.pop("description")
            if "date" in d:
                fields["date"] = fields["valuta"] = d.pop("date")
            if "amount" in d or "direction" in d:
                direction = d.pop("direction", "expense" if b["amount"] < 0 else "income")
                amount = d.pop("amount", abs(b["amount"]))
                fields["amount"] = round(-amount if direction == "expense" else amount, 2)
        elif any(k in d for k in ("description", "date", "amount", "direction")):
            raise HomeAssistantError("Bank-Umsätze: nur Kategorie, Posten, Art, Konto und Notiz sind änderbar")
        for k in ("category", "item", "kind", "account", "note"):
            if k in d:
                fields[k] = d.pop(k)
                if k != "note":
                    fields["locked"] = True
        store.update_booking(bid, **fields)

    def delete_booking(call):
        store.delete_booking(call.data["id"])

    def add_rule(call):
        d = dict(call.data)
        if not d.get("category") and not d.get("item"):
            raise HomeAssistantError("Regel braucht eine Kategorie oder einen Posten")
        if d.get("category") and d["category"] not in store.categories:
            d["category"] = store.category_by_name(d["category"])  # Kategorie-Name statt Kennung: vorhandene nutzen oder anlegen
        return {"id": store.add_rule(**d)}

    def update_rule(call):
        d = dict(call.data)
        store.update_rule(d.pop("id"), **d)

    def delete_rule(call):
        store.delete_rule(call.data["id"])

    def suggest_rule(call):
        if call.data["id"] not in store.bookings:
            raise HomeAssistantError(f"Umsatz {call.data['id']} unbekannt")
        return {"vorschlag": bk.suggest_rule(store.bookings, store.rules, call.data["id"])}

    def move_rule(call):
        try:
            return {"verschoben": store.move_rule(call.data["id"], call.data["direction"])}
        except (KeyError, ValueError) as err:
            raise HomeAssistantError(str(err.args[0])) from err

    def rename_csv_profile(call):
        try:
            store.rename_csv_profile(call.data["id"], call.data["name"])
        except KeyError as err:
            raise HomeAssistantError(str(err.args[0])) from err

    def delete_csv_profile(call):
        try:
            store.delete_csv_profile(call.data["id"])
        except KeyError as err:
            raise HomeAssistantError(str(err.args[0])) from err

    def apply_rules(call):
        if call.data.get("dry_run"):  # Probelauf: nur anzeigen, was sich ändern würde
            plan = bk.reclassify_plan(store.bookings, store.items, store.accounts, store.rules, store.find_category, call.data.get("date_from"), call.data.get("date_to"))
            return {"dry_run": True, "geprueft": len(store.bookings), "aenderungen": plan}
        ids = call.data.get("ids")
        res = bk.reclassify(store.bookings, store.items, store.accounts, store.rules, store.category_by_name, None if ids is None else set(ids), call.data.get("date_from"), call.data.get("date_to"))
        store.save()
        return res

    def import_prices(call):
        """Kurse einer Position aus CSV-Text übernehmen (Standard: Probelauf, schreibt nichts)."""
        d = call.data
        pid = d["position"]
        if pid not in store.positions:
            raise KeyError(f"Position {pid} unbekannt")
        res = pricecsv.parse(d["csv"], d.get("date_col"), d.get("price_col"), d["date_order"])
        if not res["ok"]:
            raise HomeAssistantError(" ".join(res["problems"]) or "CSV nicht lesbar")
        summary = pricecsv.summarize(res, store.prices.get(pid, {}))
        if d["dry_run"]:
            return {"dry_run": True, **summary}
        live = store.price_live.get(pid)
        store.set_prices(pid, res["prices"], None if (live and live.get("day") in res["prices"]) else live)
        return {"dry_run": False, **summary}

    def set_default_rules(call):
        store.settings["default_rules"] = bool(call.data["enabled"])
        store.save()

    async def export_data(call):
        """Alle Daten als ZIP (JSON + CSV) nach <config>/finanzcheck_export/ schreiben (z. B. für eine Automation zur Sicherung)."""
        now = dt_util.now()
        path = hass.config.path("finanzcheck_export", dataexport.file_name(now.date().isoformat()))
        body = await hass.async_add_executor_job(dataexport.build_zip, store.export_dict(), now.isoformat(timespec="seconds"), PANEL_VERSION)

        def _write() -> None:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(body)

        await hass.async_add_executor_job(_write)
        return {"file": path, "bytes": len(body)}

    def set_online_prices(call):
        store.settings["online_prices"] = bool(call.data["enabled"])
        store.save()
        if store.settings["online_prices"]:
            entry.async_create_background_task(hass, _periodic_prices(None), "finanzcheck_price_enable")

    def apply_starter_pack(call):
        try:
            return onboarding.apply_starter(store, call.data.get("names"), call.data.get("language"))
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err

    def set_demo_data(call):
        try:
            if call.data["enabled"]:
                return onboarding.apply_demo(store, dt_util.now().date(), call.data.get("language"))
            return onboarding.remove_demo(store)
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err

    def dismiss_onboarding(call):
        onboarding.dismiss(store, call.data["dismissed"])

    async def import_bookings(call):
        """Kontoumsätze aus <config>/finanzcheck_import/bookings.json einspielen (Standard: Probelauf)."""
        path = hass.config.path("finanzcheck_import", "bookings.json")

        def _read() -> dict:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)

        try:
            payload = await hass.async_add_executor_job(_read)
        except FileNotFoundError as err:
            raise HomeAssistantError("Datei finanzcheck_import/bookings.json nicht gefunden") from err
        except ValueError as err:
            raise HomeAssistantError("bookings.json ist kein gültiges JSON") from err
        dry_run = call.data["dry_run"]
        resolver = (lambda name: f"name:{name}") if dry_run else store.category_by_name
        plan = bk.plan_import(store.bookings, payload["bookings"], store.items, store.accounts, store.rules, resolver, store.deleted_bookings())
        result = {"dry_run": dry_run, **plan["stats"], "uebersprungen": plan["skipped"][:30], "moegliche": plan["possible"][:30]}
        names: dict[str, int] = {}
        for rec in plan["add"]:
            label = rec["category"][5:] if str(rec.get("category", "")).startswith("name:") else store.categories.get(rec.get("category"), {}).get("name", "Posten" if rec.get("item") else "?")
            if rec.get("item"):
                label = "Fixposten"
            names[label] = names.get(label, 0) + 1
        result["kategorien"] = dict(sorted(names.items(), key=lambda kv: -kv[1]))
        if not dry_run:
            files = bk.import_files(payload.get("statements"))
            store.apply_import(plan["add"], plan["remove"], plan["stats"], plan["skipped"], dt_util.now().isoformat(timespec="minutes"), files, plan["possible"])
            result["dateien"] = [f["name"] for f in files]
            result["protokoll_id"] = store.import_log()[-1]["id"]
            with_balance = [s for s in payload.get("statements", []) if s.get("endsaldo") is not None]
            if with_balance:  # CSV-Importe haben keinen Saldo und ändern die Lückenprüfung nicht
                newest = max(with_balance, key=lambda s: s["bis"])
                store.set_last_statement(newest["bis"], newest["endsaldo"])
            if call.data["delete_file"]:
                await hass.async_add_executor_job(os.remove, path)
                result["file_deleted"] = True
        return result

    def undo_import(call):
        """Import rückgängig machen (Standard: Probelauf, zeigt nur, was passieren würde)."""
        return {"dry_run": call.data["dry_run"], **store.undo_import(call.data["id"], call.data["dry_run"])}

    def forget_deleted_bookings(call):
        return {"vergessen": store.forget_deleted()}

    def post_transfers(call):
        """Umbuchungen auf eigene Konten im Kontostand verbuchen (nur Umbuchungen, die neuer als der letzte Stand sind)."""
        todo = bk.plan_transfer_posting(store.bookings, store.accounts, store.balances)
        counts: dict[str, int] = {}
        for t in todo:
            counts[t["action"]] = counts.get(t["action"], 0) + 1
        if not call.data["dry_run"]:
            for t in todo:
                if t["action"] == "verbuchen":
                    store.set_balance(t["account"], t["date"], t["balance"])
                if t["action"] in ("verbuchen", "enthalten"):
                    store.update_booking(t["booking"], posted=True)
        return {"dry_run": call.data["dry_run"], **counts,
                "details": [{k: t.get(k) for k in ("date", "amount", "action", "balance", "reason")} for t in todo[:25]]}

    def set_pnl_start(call):
        """Startdatum der Gewinnrechnung setzen; Sensoren, Panel und Statistik rechnen neu."""
        store.set_pnl_start(call.data["date"])

    async def rebuild_statistics(call):
        if onboarding.demo_active(store):
            raise HomeAssistantError("Demo-Daten sind aktiv: Die Langzeitstatistik wird erst nach dem Entfernen der Demo-Daten aufgebaut.")
        return {"points": await stats.async_rebuild(hass, store)}

    async def refresh_prices(call):
        if not pr.online_enabled(store.settings):
            raise HomeAssistantError(
                "Die Online-Kursabfrage ist ausgeschaltet. Einschalten: Reiter „Einstellungen“, oder Kurse von Hand/per CSV eintragen."
            )
        report = await _refresh(call.data.get("position"))
        return {"report": report, "booked": _run(dt_util.now().date())}

    def add_depot(call):
        return {"id": store.add_depot(**dict(call.data))}

    def update_depot(call):
        d = dict(call.data)
        store.update_depot(d.pop("id"), **d)

    def add_position(call):
        return {"id": store.add_position(**dict(call.data))}

    def update_position(call):
        d = dict(call.data)
        if d.get("depot") and d["depot"] not in store.depots:
            raise KeyError(f"Depot {d['depot']} unbekannt")
        store.update_position(d.pop("id"), **d)

    def set_price(call):
        store.set_price(call.data["position"], call.data["date"], call.data["price"])

    def add_transaction(call):
        return {"id": store.add_transaction(**dict(call.data))}

    def update_transaction(call):
        d = dict(call.data)
        tid = d.pop("id")
        recompute = d.pop("recompute_pair")
        if tid not in store.transactions:
            raise KeyError(f"Transaktion {tid} unbekannt")
        depot.apply_correction(store.transactions, tid, d, recompute)
        store.save()

    def delete_transaction(call):
        store.delete_transaction(call.data["id"])

    def add_plan(call):
        d = dict(call.data)
        _validate_plan(d)
        for key in (d["position"], d.get("to_position")):
            if key is not None and key not in store.positions:
                raise KeyError(f"Position {key} unbekannt")
        return {"id": store.add_plan(**d)}

    def update_plan(call):
        d = dict(call.data)
        pid = d.pop("id")
        if pid not in store.plans:
            raise KeyError(f"Plan {pid} unbekannt")
        _validate_plan({**store.plans[pid], **d})
        store.update_plan(pid, **d)

    def run_plans(call):
        upto = date.fromisoformat(call.data["upto"]) if "upto" in call.data else dt_util.now().date()
        return {"booked": _run(upto)}

    def get_portfolio(call):
        res = depot.portfolio(
            store.positions, list(store.transactions.values()), store.prices, store.depots
        )
        # Depotnummern nur gekürzt ausgeben
        res["depots"] = {
            did: {
                "name": d["name"],
                "owners": d.get("owners", []),
                "number": acc.mask(d.get("number")),
                **res["by_depot"].get(did, {}),
            }
            for did, d in store.depots.items()
            if not d.get("archived")
        }
        return res

    def _run(upto: date) -> int:
        new = depot.generate(store.plans, list(store.transactions.values()), store.prices, upto)
        return store.add_generated(new)

    handlers = {
        "add_category": (add_category, SupportsResponse.OPTIONAL),
        "update_category": (update_category, SupportsResponse.NONE),
        "add_item": (add_item, SupportsResponse.OPTIONAL),
        "update_item": (update_item, SupportsResponse.NONE),
        "set_amount": (set_amount, SupportsResponse.NONE),
        "set_actual": (set_actual, SupportsResponse.NONE),
        "get_month": (get_month, SupportsResponse.ONLY),
        "list_data": (list_data, SupportsResponse.ONLY),
        "add_depot": (add_depot, SupportsResponse.OPTIONAL),
        "update_depot": (update_depot, SupportsResponse.NONE),
        "add_position": (add_position, SupportsResponse.OPTIONAL),
        "update_position": (update_position, SupportsResponse.NONE),
        "set_price": (set_price, SupportsResponse.NONE),
        "add_transaction": (add_transaction, SupportsResponse.OPTIONAL),
        "update_transaction": (update_transaction, SupportsResponse.NONE),
        "delete_transaction": (delete_transaction, SupportsResponse.NONE),
        "add_plan": (add_plan, SupportsResponse.OPTIONAL),
        "update_plan": (update_plan, SupportsResponse.NONE),
        "run_plans": (run_plans, SupportsResponse.OPTIONAL),
        "get_portfolio": (get_portfolio, SupportsResponse.ONLY),
        "refresh_prices": (refresh_prices, SupportsResponse.OPTIONAL),
        "add_account": (add_account, SupportsResponse.OPTIONAL),
        "update_account": (update_account, SupportsResponse.NONE),
        "set_balance": (set_balance, SupportsResponse.NONE),
        "delete_balance": (delete_balance, SupportsResponse.NONE),
        "get_accounts": (get_accounts, SupportsResponse.ONLY),
        "rebuild_statistics": (rebuild_statistics, SupportsResponse.OPTIONAL),
        "set_pnl_start": (set_pnl_start, SupportsResponse.NONE),
        "add_booking": (add_booking, SupportsResponse.OPTIONAL),
        "update_booking": (update_booking, SupportsResponse.NONE),
        "delete_booking": (delete_booking, SupportsResponse.NONE),
        "undo_import": (undo_import, SupportsResponse.ONLY),
        "forget_deleted_bookings": (forget_deleted_bookings, SupportsResponse.ONLY),
        "add_rule": (add_rule, SupportsResponse.OPTIONAL),
        "update_rule": (update_rule, SupportsResponse.NONE),
        "delete_rule": (delete_rule, SupportsResponse.NONE),
        "suggest_rule": (suggest_rule, SupportsResponse.ONLY),
        "move_rule": (move_rule, SupportsResponse.OPTIONAL),
        "rename_csv_profile": (rename_csv_profile, SupportsResponse.NONE),
        "delete_csv_profile": (delete_csv_profile, SupportsResponse.NONE),
        "apply_rules": (apply_rules, SupportsResponse.OPTIONAL),
        "import_prices": (import_prices, SupportsResponse.OPTIONAL),
        "set_default_rules": (set_default_rules, SupportsResponse.NONE),
        "set_online_prices": (set_online_prices, SupportsResponse.NONE),
        "export_data": (export_data, SupportsResponse.ONLY),
        "apply_starter_pack": (apply_starter_pack, SupportsResponse.OPTIONAL),
        "set_demo_data": (set_demo_data, SupportsResponse.OPTIONAL),
        "dismiss_onboarding": (dismiss_onboarding, SupportsResponse.NONE),
        "import_bookings": (import_bookings, SupportsResponse.ONLY),
        "post_transfers": (post_transfers, SupportsResponse.ONLY),
        "import_plan": (import_plan, SupportsResponse.ONLY),
    }
    entry.runtime_data.handlers = {name: h for name, (h, _resp) in handlers.items()}
    entry.runtime_data.schemas = SCHEMAS
    for name, (handler, resp) in handlers.items():
        hass.services.async_register(
            DOMAIN, name, guard(handler), schema=SCHEMAS[name], supports_response=resp
        )

    async def _periodic(_now) -> None:
        _run(dt_util.now().date())

    async def _periodic_prices(_now) -> None:
        if pr.online_enabled(store.settings):
            await _refresh()
        _run(dt_util.now().date())

    async def _startup() -> None:
        await _periodic_prices(None)

    # Online-Kursabfrage: neue (leere) Installation startet ausgeschaltet; bestehende Installationen behalten ihr bisheriges Verhalten (an)
    if "online_prices" not in store.settings:
        store.settings["online_prices"] = not onboarding.is_empty(store)
        store.save()

    _run(dt_util.now().date())  # Verpasstes nach Neustart nachholen
    entry.async_on_unload(async_track_time_interval(hass, _periodic, timedelta(hours=1)))
    entry.async_on_unload(async_track_time_interval(hass, _periodic_prices, timedelta(hours=3)))
    entry.async_create_background_task(hass, _startup(), "finanzcheck_price_startup")

    # Sensoren aktuell halten und Statistik nach Änderungen (entprellt) neu aufbauen
    stats_timer: dict = {"cancel": None}

    async def _rebuild_stats(_now=None) -> None:
        stats_timer["cancel"] = None
        if onboarding.demo_active(store):  # erfundene Demo-Daten gehören nicht in die Langzeitstatistik
            return
        try:
            await stats.async_rebuild(hass, store)
        except Exception as err:  # noqa: BLE001 - Statistik darf die Integration nicht stören
            _LOGGER.warning("Statistik-Neuaufbau fehlgeschlagen: %s", type(err).__name__)

    def _schedule_rebuild() -> None:
        if stats_timer["cancel"]:
            stats_timer["cancel"]()
        stats_timer["cancel"] = async_call_later(hass, 60, _rebuild_stats)

    def _sync_generic() -> None:
        bk.set_extra_generic(bk.generic_from_data(store.depots, store.accounts, store.settings))
        bk.set_default_rules_enabled(store.settings.get("default_rules", True))

    def _on_change() -> None:
        _sync_generic()
        coordinator.async_set_updated_data(snap.compute(store, dt_util.now().date()))
        _schedule_rebuild()

    async def _new_day(_now) -> None:
        _on_change()  # Monatswechsel: Sensoren und Statistik neu

    def _cancel_timer() -> None:
        if stats_timer["cancel"]:
            stats_timer["cancel"]()

    _sync_generic()
    entry.async_on_unload(store.add_listener(_on_change))
    entry.async_on_unload(async_track_time_change(hass, _new_day, hour=0, minute=5, second=0))
    entry.async_on_unload(_cancel_timer)
    _schedule_rebuild()
    await panel.async_register(hass)
    entry.async_on_unload(lambda: panel.unregister(hass))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        for name in SCHEMAS:
            hass.services.async_remove(DOMAIN, name)
    return ok
