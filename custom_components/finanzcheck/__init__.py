"""FinanzCheck: privater Finanzcheck für Home Assistant (lokal, nur Admin)."""

from __future__ import annotations

import base64
import copy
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

from . import accounts as acc, addon
from . import depot, rhythm
from . import prices as pr
from . import bookings as bk
from .bookings import RULE_SCOPES
from . import amazon as amz
from . import budget, contracts, dataexport, depotpdf, importer, onboarding, outlook, panel, pricecsv, recurring, taxpdf, taxyear, yearreport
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
    vol.Schema({vol.Required("days"): vol.In([7, 14, 28]), vol.Required("first"): DAY}),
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
    "delete_category": vol.Schema({vol.Required("id"): cv.string}),
    "merge_categories": vol.Schema(
        {
            vol.Required("source"): cv.string,
            vol.Required("target"): cv.string,
            vol.Optional("dry_run", default=True): cv.boolean,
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
    "add_partial_payment": vol.Schema({vol.Required("id"): cv.string, vol.Required("month"): YM, vol.Required("amount"): POS_NUM, vol.Optional("date"): DAY}),
    "undo_partial_payment": vol.Schema({vol.Required("id"): cv.string, vol.Required("month"): YM}),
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
            vol.Optional("symbol"): cv.string,
            vol.Optional("currency"): vol.All(cv.string, vol.Match(r"^[A-Za-z]{3}$")),
            vol.Optional("watch"): cv.boolean,
            vol.Optional("owner"): cv.string,
            vol.Optional("depot"): cv.string,
            vol.Optional("ud"): cv.string,
            vol.Optional("group"): cv.string,
            vol.Optional("hist_pnl"): vol.Any(None, vol.Coerce(float)),  # Gewinn/Verlust bis zum Startdatum (manuell)
            vol.Optional("units"): POS_NUM,  # Anfangsbestand: legt zusammen mit buy_price eine erste Kaufbuchung an
            vol.Optional("buy_price"): POS_NUM,
            vol.Optional("buy_date"): DAY,
        }
    ),
    "update_position": vol.Schema(
        {
            vol.Required("id"): cv.string,
            vol.Optional("name"): cv.string,
            vol.Optional("isin"): cv.string,
            vol.Optional("asset_class"): cv.string,
            vol.Optional("currency"): vol.Any("", vol.All(cv.string, vol.Match(r"^[A-Za-z]{3}$"))),
            vol.Optional("watch"): cv.boolean,
            vol.Optional("owner"): cv.string,
            vol.Optional("symbol"): cv.string,  # leer = neu auflösen
            vol.Optional("depot"): cv.string,
            vol.Optional("ud"): cv.string,
            vol.Optional("group"): cv.string,
            vol.Optional("hist_pnl"): vol.Any(None, vol.Coerce(float)),
            vol.Optional("alert_low"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0))),
            vol.Optional("alert_high"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0))),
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
    "add_distribution": vol.Schema(
        {
            vol.Required("position"): cv.string,
            vol.Required("date"): DAY,
            vol.Required("amount"): POS_NUM,  # Nettobetrag, der auf dem Konto ankam
            vol.Optional("tax"): vol.All(vol.Coerce(float), vol.Range(min=0)),  # abgeführte Steuern, nur Information
            vol.Optional("note", default=""): cv.string,
        }
    ),
    "delete_distribution": vol.Schema({vol.Required("position"): cv.string, vol.Required("id"): cv.string}),
    "get_position_history": vol.Schema({vol.Required("position"): cv.string}),
    "get_benchmark": vol.Schema({vol.Required("position"): cv.string, vol.Optional("from"): DAY}),
    "get_returns": vol.Schema({}),
    "get_allocation": vol.Schema({}),
    "get_year_analysis": vol.Schema({vol.Optional("year"): vol.All(vol.Coerce(int), vol.Range(min=2000, max=2100))}),
    "set_tax_relevant": vol.Schema({vol.Required("id"): cv.string, vol.Required("value"): cv.boolean}),
    "export_tax_year": vol.Schema({vol.Required("year"): vol.All(vol.Coerce(int), vol.Range(min=2000, max=2100)), vol.Optional("format", default="csv"): vol.In(["csv", "pdf"])}),
    "get_tax_report": vol.Schema({vol.Required("year"): vol.All(vol.Coerce(int), vol.Range(min=2000, max=2100))}),
    "save_tax_type": vol.Schema({vol.Optional("id"): cv.string, vol.Required("name"): cv.string}),
    "delete_tax_type": vol.Schema({vol.Required("id"): cv.string}),
    "set_tax_link": vol.Schema(
        {
            vol.Required("kind"): vol.In(["item", "category"]),
            vol.Required("target"): cv.string,
            vol.Optional("type"): vol.Any(None, cv.string),  # leer = Zuordnung entfernen
            vol.Optional("share", default=100.0): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
        }
    ),
    "set_booking_tax": vol.Schema(
        {
            vol.Required("id"): cv.string,
            vol.Optional("mode"): vol.In(["auto", "type", "off"]),
            vol.Optional("type"): cv.string,
            vol.Optional("share"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=100))),  # leer = Anteil der Zuordnung
            vol.Optional("note"): cv.string,
        }
    ),
    "get_outlook": vol.Schema({vol.Optional("month"): YM}),
    "set_budget": vol.Schema(
        {
            vol.Required("category"): cv.string,
            vol.Required("amount"): vol.All(vol.Coerce(float), vol.Range(min=0, max=1_000_000)),  # 0 entfernt das Budget
            vol.Optional("carry"): cv.boolean,
            vol.Optional("from"): YM,
        }
    ),
    "get_budgets": vol.Schema({vol.Optional("month"): YM}),
    "suggest_fixed_items": vol.Schema({}),
    "get_item_alerts": vol.Schema({}),
    "get_depot_history": vol.Schema({vol.Optional("position"): cv.string}),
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
            vol.Optional("liability"): cv.boolean,
            vol.Optional("rate"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0))),
            vol.Optional("cap"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0))),
            vol.Optional("interest"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=100))),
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
            vol.Optional("liability"): cv.boolean,
            vol.Optional("rate"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0))),
            vol.Optional("cap"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0))),
            vol.Optional("interest"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=100))),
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
            vol.Optional("item"): cv.string,
            vol.Optional("note"): cv.string,
            vol.Optional("own_account"): vol.Any(None, cv.string),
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
            vol.Optional("own_account"): vol.Any(None, cv.string),
            vol.Optional("note"): cv.string,
        }
    ),
    "split_booking": vol.Schema(
        {
            vol.Required("id"): cv.string,
            vol.Required("parts"): vol.All(
                [
                    vol.Schema(
                        {
                            vol.Required("category"): cv.string,
                            vol.Required("amount"): vol.Coerce(float),
                            vol.Optional("note", default=""): cv.string,
                            vol.Optional("item"): vol.Any(None, cv.string),
                            vol.Optional("contract"): cv.string,
                        }
                    )
                ],
                vol.Length(min=2, max=20),
            ),
            vol.Optional("collective", default=False): cv.boolean,
        }
    ),
    "get_collective_split": vol.Schema({vol.Required("id"): cv.string}),
    "unsplit_booking": vol.Schema({vol.Required("id"): cv.string}),
    "delete_booking": vol.Schema({vol.Required("id"): cv.string}),
    "add_rule": vol.Schema(
        {
            vol.Required("pattern"): cv.string,
            vol.Optional("category"): cv.string,
            vol.Optional("item"): cv.string,
            vol.Optional("sign"): vol.In(["out", "in"]),
            vol.Optional("fallback"): cv.boolean,
            vol.Optional("pattern_in"): vol.In(RULE_SCOPES),
            vol.Optional("and_pattern"): cv.string,
            vol.Optional("and_in"): vol.In(RULE_SCOPES),
            vol.Optional("not_pattern"): cv.string,
            vol.Optional("not_in"): vol.In(RULE_SCOPES),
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
            vol.Optional("pattern_in"): vol.Any(None, vol.In(RULE_SCOPES)),
            vol.Optional("and_pattern"): vol.Any(None, cv.string),
            vol.Optional("and_in"): vol.Any(None, vol.In(RULE_SCOPES)),
            vol.Optional("not_pattern"): vol.Any(None, cv.string),
            vol.Optional("not_in"): vol.Any(None, vol.In(RULE_SCOPES)),
        }
    ),
    "delete_rule": vol.Schema({vol.Required("id"): cv.string}),
    "suggest_rule": vol.Schema({vol.Required("id"): cv.string}),
    "preview_rule": vol.Schema(
        {
            vol.Optional("id"): vol.Any(None, cv.string),
            vol.Required("pattern"): cv.string,
            vol.Optional("pattern_in"): vol.Any(None, vol.In(RULE_SCOPES)),
            vol.Optional("and_pattern"): vol.Any(None, cv.string),
            vol.Optional("and_in"): vol.Any(None, vol.In(RULE_SCOPES)),
            vol.Optional("not_pattern"): vol.Any(None, cv.string),
            vol.Optional("not_in"): vol.Any(None, vol.In(RULE_SCOPES)),
            vol.Optional("sign"): vol.Any(None, "", vol.In(["out", "in"])),
            vol.Optional("category"): vol.Any(None, cv.string),
            vol.Optional("item"): vol.Any(None, cv.string),
            vol.Optional("limit", default=8): vol.All(vol.Coerce(int), vol.Range(min=1, max=25)),
        }
    ),
    "get_rule_overview": vol.Schema({}),
    "explain_booking": vol.Schema({vol.Required("id"): cv.string}),
    "suggest_categories": vol.Schema({}),
    "suggest_transfers": vol.Schema({}),
    "suggest_plans": vol.Schema({}),
    "set_learn_threshold": vol.Schema({vol.Required("threshold"): vol.All(vol.Coerce(int), vol.Range(min=0, max=50))}),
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
    "end_item_at_contract_end": vol.Schema({vol.Required("id"): cv.string}),
    "ignore_contract_end": vol.Schema({vol.Required("id"): cv.string}),
    "set_contract_end_auto": vol.Schema({vol.Required("enabled"): cv.boolean}),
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
            vol.Optional("account"): vol.Any(None, cv.string),
            vol.Optional("file_accounts"): vol.Schema({cv.string: cv.string}),
            vol.Optional("without_account", default=False): cv.boolean,
            vol.Optional("set_balances", default=False): cv.boolean,
        }
    ),
    "import_transactions": vol.Schema(
        {
            vol.Required("version"): vol.Coerce(int),
            vol.Required("source"): cv.string,
            vol.Required("accounts"): list,
            vol.Optional("dry_run", default=True): cv.boolean,
            vol.Optional("set_balances", default=False): cv.boolean,
        }
    ),
    "import_amazon": vol.Schema(
        {
            vol.Optional("dry_run", default=True): cv.boolean,
            vol.Optional("orders_csv"): cv.string,
            vol.Optional("refunds_csv"): cv.string,
            vol.Optional("page_text"): cv.string,
        }
    ),
    "amazon_groups": vol.Schema({}),
    "set_amazon_groups": vol.Schema({vol.Required("groups"): vol.Schema({cv.string: vol.Any(None, cv.string)})}),
    "amazon_learn": vol.Schema({vol.Optional("threshold", default=3): vol.All(vol.Coerce(int), vol.Range(min=1, max=50))}),
    "add_amazon_rules": vol.Schema({vol.Required("rules"): [vol.Schema({vol.Required("pattern"): cv.string, vol.Required("category"): cv.string})]}),
    "clear_amazon": vol.Schema({vol.Optional("dry_run", default=True): cv.boolean}),
    "import_depot_statements": vol.Schema(
        {
            vol.Optional("dry_run", default=True): cv.boolean,
            vol.Optional("delete_file", default=True): cv.boolean,
            vol.Optional("create_positions", default=True): cv.boolean,
        }
    ),
    "set_default_account": vol.Schema({vol.Optional("account"): vol.Any(None, cv.string)}),
    "assign_bookings": vol.Schema({vol.Required("ids"): [cv.string], vol.Optional("category"): vol.Any(None, cv.string)}),
    "assign_booking_account": vol.Schema(
        {
            vol.Optional("account"): vol.Any(None, cv.string),
            vol.Optional("ids"): [cv.string],
            vol.Optional("import_id"): cv.string,
            vol.Optional("only_unassigned", default=True): cv.boolean,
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

    def delete_category(call):
        try:
            store.delete_category(call.data["id"])
        except (KeyError, ValueError) as err:
            raise HomeAssistantError(str(err.args[0])) from err

    def merge_categories(call):
        try:
            return store.merge_categories(call.data["source"], call.data["target"], call.data["dry_run"])
        except (KeyError, ValueError) as err:
            raise HomeAssistantError(str(err.args[0])) from err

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

    def add_partial_payment(call):
        """Teilzahlung zu einem Posten im Monat (T-075): das Ist wird die Summe der Teilzahlungen; „Rückgängig“ nimmt die letzte zurück."""
        try:
            actual = store.add_partial(call.data["id"], call.data["month"], call.data["amount"], call.data.get("date"))
        except KeyError as err:
            raise HomeAssistantError(str(err.args[0])) from None
        plan = rhythm.planned(store.items[call.data["id"]], call.data["month"])
        return {"ist": actual, "plan": plan, "rest": round(max(plan - actual, 0.0), 2)}

    def undo_partial_payment(call):
        try:
            actual = store.undo_partial(call.data["id"], call.data["month"])
        except KeyError as err:
            raise HomeAssistantError(str(err.args[0])) from None
        return {"ist": actual}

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
        if "rate" in d or "interest" in d:
            d["rate_applied"] = None  # neue Rate: nicht rückwirkend buchen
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
        demo_pids = onboarding.demo_position_ids(store)  # erfundene Demo-Positionen haben Beispiel-ISINs und werden nie online abgefragt
        for pid, pos in list(store.positions.items()):
            if only and pid != only:
                continue
            if pos.get("archived") or pid in demo_pids or not (pos.get("isin") or pos.get("symbol")):
                continue
            try:
                base = currency(hass)
                pcur = (pos.get("currency") or base).upper()  # Währung der Kursquelle (T-076); Kurse werden in die Heimatwährung umgerechnet
                found = await provider.async_find(
                    pos.get("isin"), pos.get("symbol"), "1mo" if store.prices.get(pid) else "1y", pcur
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
                        if pcur != base.upper():
                            fx2 = await provider.async_fx(pcur, base, "1mo" if store.prices.get(pid) else "1y")
                            hist2 = pr.convert_series(hist2, fx2) if fx2 else {}
                            if not hist2:
                                report[pid] = f"kein Wechselkurs {pcur}/{base} gefunden (Kurs in {base} manuell eintragen)"
                                failed[pid] = "none"
                                continue
                        if symbol2 != pos.get("symbol_alt"):
                            store.update_position(pid, symbol_alt=symbol2)
                        live_old = store.price_live.get(pid)
                        keep = live_old if live_old and live_old.get("day") not in hist2 else None
                        report[pid] = f"{store.set_prices(pid, hist2, keep)} neue/geänderte Kurse (Alpha Vantage {symbol2})"
                        continue
                if not found:
                    report[pid] = f"kein Kurs in {pcur} gefunden (Kurs manuell mit set_price oder per CSV eintragen)"
                    failed[pid] = "none"
                    continue
                symbol, hist, live = found
                if pcur != base.upper():
                    fx = await provider.async_fx(pcur, base, "1mo" if store.prices.get(pid) else "1y")
                    hist = pr.convert_series(hist, fx) if fx else {}
                    if not hist:
                        report[pid] = f"kein Wechselkurs {pcur}/{base} gefunden (Kurs in {base} manuell eintragen)"
                        failed[pid] = "none"
                        continue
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
        if d.get("own_account"):
            if d["own_account"] not in store.accounts:
                raise HomeAssistantError("Konto unbekannt")
            rec["own_account"] = d["own_account"]
        d.pop("own_account", None)
        item = d.pop("item", None)
        if item:  # Fixposten (z. B. Gehalt): Umsatz gehört zum Posten und übernimmt dessen Kategorie
            if item not in store.items:
                raise HomeAssistantError(f"Posten {item} unbekannt")
            rec["item"], rec["category"], rec["locked"] = item, store.items[item].get("category"), True
            d.pop("category", None)
        elif d.get("category"):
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
        if b.get("splits"):  # aufgeteilter Umsatz (T-065): Betrag, Zuordnung und Art erst nach „Aufteilung aufheben“ änderbar
            if "amount" in fields and abs(fields["amount"] - b["amount"]) > 0.004:
                raise HomeAssistantError("Der Betrag eines aufgeteilten Umsatzes ist nicht änderbar (zuerst die Aufteilung aufheben)")
            if (d.get("category") or None) or (d.get("item") or None) or d.get("kind", b.get("kind")) != b.get("kind") or (d.get("account") or None) != (b.get("account") or None):
                raise HomeAssistantError("Ein aufgeteilter Umsatz hat keine einzelne Kategorie (zuerst die Aufteilung aufheben)")
            for k in ("category", "item", "kind", "account"):  # unverändert mitgeschickt: nicht anfassen
                d.pop(k, None)
            fields.pop("amount", None)
        if "own_account" in d:  # Konto des Umsatzes (T-081): ändert weder Betrag noch Kontostand, sperrt die Regeln nicht
            oa = d.pop("own_account") or None
            if oa and oa not in store.accounts:
                raise HomeAssistantError("Konto unbekannt")
            if oa:
                fields["own_account"] = oa
            else:
                store.bookings[bid].pop("own_account", None)
                fields["own_account"] = None
        for k in ("category", "item", "kind", "account", "note"):
            if k in d:
                fields[k] = d.pop(k)
                if k != "note":
                    fields["locked"] = True
        store.update_booking(bid, **fields)

    def split_booking(call):
        b = store.bookings.get(call.data["id"])
        if b is None:
            raise KeyError(f"Umsatz {call.data['id']} unbekannt")
        try:
            parts = bk.plan_split(b, call.data["parts"], store.categories, store.items, bool(call.data.get("collective")))
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err
        store.update_booking(call.data["id"], splits=parts, category=None, item=None, locked=True, rule="aufgeteilt")
        return {"teile": len(parts)}

    def get_collective_split(call):
        """Vorschlag zum Aufteilen einer Sammelabbuchung (T-142): nur Vorschau, ändert nichts."""
        b = store.bookings.get(call.data["id"])
        if b is None:
            raise KeyError(f"Umsatz {call.data['id']} unbekannt")
        try:
            return contracts.proposal(b, store.items, store.categories)
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err

    def unsplit_booking(call):
        bid = call.data["id"]
        b = store.bookings.get(bid)
        if b is None:
            raise KeyError(f"Umsatz {bid} unbekannt")
        if not b.get("splits"):
            raise HomeAssistantError("Dieser Umsatz ist nicht aufgeteilt")
        rec = {k: v for k, v in b.items() if k != "splits"}
        rec.update(category=None, locked=False, rule=None)
        tmp = {bid: rec}
        bk.reclassify(tmp, store.items, store.accounts, store.rules, store.category_by_name)  # Zuordnung wie bei einem neuen Umsatz
        store.bookings[bid] = tmp[bid]
        store.save()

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

    def preview_rule(call):
        """Trefferliste einer Regel vor dem Speichern (T-125); ändert nichts."""
        d = dict(call.data)
        rid, limit = d.pop("id", None), d.pop("limit", 8)
        draft = {k: v for k, v in d.items() if v not in (None, "")}
        draft["pattern_in"] = bk.rule_scope(draft.get("pattern_in"))
        for text_key, scope_key in bk.RULE_TEXT_FIELDS:  # wie store._tidy_rule: leerer Zusatz entfällt samt Bereich
            if bk._parts(draft.get(text_key)):
                draft[scope_key] = bk.rule_scope(draft.get(scope_key))
            else:
                draft.pop(text_key, None)
                draft.pop(scope_key, None)
        return bk.rule_preview(store.bookings, store.items, store.accounts, store.rules, draft, rid if rid in store.rules else None, limit, store.find_category)

    def get_rule_overview(call):
        return {"rules": bk.rules_overview(store.bookings, store.items, store.rules)}

    def explain_booking(call):
        b = store.bookings.get(call.data["id"])
        if b is None:
            raise HomeAssistantError(f"Umsatz {call.data['id']} unbekannt")
        return bk.explain_booking(b, store.items, store.accounts, store.rules)

    def suggest_plans(call):
        return {"vorschlaege": depot.suggest_plans(list(store.transactions.values()), store.plans, dt_util.now().date())}

    def suggest_transfers(call):
        return {"paare": bk.suggest_transfers(store.bookings, store.accounts)[:50]}

    def suggest_categories(call):
        n = store.learn_threshold
        return {"aktiv": n > 0, "schwelle": n, "vorschlaege": bk.learn_suggestions(store.bookings, store.rules, n)}

    def set_default_account(call):
        try:
            store.set_default_account(call.data.get("account") or None)
        except KeyError as err:
            raise HomeAssistantError(str(err.args[0])) from None

    def assign_bookings(call):
        """Mehreren Umsätzen auf einmal eine Kategorie zuordnen (T-108): wie die Handzuordnung, die Umsätze sind danach gesperrt."""
        cat = call.data.get("category") or None
        if cat and cat not in store.categories:
            raise HomeAssistantError("Kategorie unbekannt")
        n = 0
        for bid in call.data["ids"]:
            b = store.bookings.get(bid)
            if b is None or b.get("splits"):
                continue
            b.update(category=cat, item=None, locked=True)
            n += 1
        if n:
            store.save()
        return {"geaendert": n}

    def assign_booking_account(call):
        """Konto nachträglich zuordnen (T-081): Auswahl von Umsätzen, alle eines Imports oder alle ohne Konto. Ändert keine Beträge und keinen Kontostand."""
        try:
            return {"zugeordnet": store.assign_account(call.data.get("account") or None, call.data.get("ids"), call.data.get("import_id"),
                                                      call.data["only_unassigned"])}
        except KeyError as err:
            raise HomeAssistantError(str(err.args[0])) from None

    def set_learn_threshold(call):
        try:
            store.set_learn_threshold(call.data["threshold"])
        except ValueError as err:
            raise HomeAssistantError(str(err)) from None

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

    def end_item_at_contract_end(call):
        """Posten zum Vertragsende beenden (T-140): setzt `end` auf den Monat des Vertragsendes; rückgängig durch Leeren von „Gültig bis“ im Posten."""
        try:
            return {"end": store.end_item_at_contract_end(call.data["id"])}
        except (KeyError, ValueError) as err:
            raise HomeAssistantError(str(err.args[0])) from None

    def ignore_contract_end(call):
        try:
            store.ignore_contract_end(call.data["id"])
        except (KeyError, ValueError) as err:
            raise HomeAssistantError(str(err.args[0])) from None

    def set_contract_end_auto(call):
        store.settings["contract_end_auto"] = bool(call.data["enabled"])
        store.save()
        if store.settings["contract_end_auto"]:
            store.apply_contract_end_auto(dt_util.now().date())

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
        try:
            acc = bk.assign_accounts(payload["bookings"], payload.get("statements"), store.accounts, call.data.get("file_accounts"), call.data.get("account"))
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err
        if acc["missing"] and not dry_run and not call.data["without_account"]:
            raise HomeAssistantError("Für diese Dateien ist kein Konto gewählt: " + ", ".join(acc["missing"][:5])
                                     + ". Konto wählen (Feld account oder file_accounts) oder bewusst ohne Konto importieren (without_account).")
        resolver = (lambda name: f"name:{name}") if dry_run else store.category_by_name
        plan = bk.plan_import(store.bookings, payload["bookings"], store.items, store.accounts, store.rules, resolver, store.deleted_bookings())
        result = {"dry_run": dry_run, **plan["stats"], "uebersprungen": plan["skipped"][:30], "moegliche": plan["possible"][:30],
                  "konten": acc["files"], "ohne_konto": acc["missing"], "luecken": [x for x in (payload.get("luecken") or []) if isinstance(x, dict)][:20]}
        names: dict[str, int] = {}
        for rec in plan["add"]:
            label = rec["category"][5:] if str(rec.get("category", "")).startswith("name:") else store.categories.get(rec.get("category"), {}).get("name", "Posten" if rec.get("item") else "?")
            if rec.get("item"):
                label = "Fixposten"
            names[label] = names.get(label, 0) + 1
        result["kategorien"] = dict(sorted(names.items(), key=lambda kv: -kv[1]))
        result["vorschlaege"] = bk.import_suggestions(store.bookings, plan["add"], store.rules, store.items)
        stands = bk.plan_balances(payload.get("statements"), acc["files"], store.accounts, store.balances)
        result["staende"] = [{**s, "konto": store.accounts[s["account"]].get("name", "")} for s in stands][:40]
        result["staende_setzen"] = bool(call.data["set_balances"])
        result["staende_zu_setzen"] = len(bk.changed_balances(stands))  # neue oder abweichende Stände (T-127), auch ohne neue Umsätze importierbar
        if not dry_run:
            files = bk.import_files(payload.get("statements"))
            store.apply_import(plan["add"], plan["remove"], plan["stats"], plan["skipped"], dt_util.now().isoformat(timespec="minutes"), files, plan["possible"],
                               plan.get("assign"), stands if call.data["set_balances"] else None)
            result["dateien"] = [f["name"] for f in files]
            if payload.get("skipped_files"):
                result["dateien_uebersprungen"] = payload["skipped_files"][:20]
            result["protokoll_id"] = store.import_log()[-1]["id"]
            with_balance = [s for s in payload.get("statements", []) if s.get("endsaldo") is not None]
            if with_balance:  # CSV-Importe haben keinen Saldo und ändern die Lückenprüfung nicht
                newest = max(with_balance, key=lambda s: s["bis"])
                store.set_last_statement(newest["bis"], newest["endsaldo"])
            if call.data["delete_file"]:
                await hass.async_add_executor_job(os.remove, path)
                result["file_deleted"] = True
        return result

    def import_transactions(call):
        """Umsätze und Salden von einem Add-on übernehmen (T-262, Standard: Probelauf)."""
        try:
            return addon.run(store, dict(call.data), call.data["dry_run"], call.data["set_balances"], currency(hass),
                             dt_util.now().isoformat(timespec="minutes"))
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err

    def _amazon_resolver(dry_run):
        return (lambda name: store.find_category(name) or f"name:{name}") if dry_run else store.category_by_name  # Probelauf: vorhandene Kategorie wiederverwenden, sonst Platzhalter (legt nichts an)

    async def import_amazon(call):
        """Amazon-Bestellungen (Export-CSV oder eingefügter Seitentext) einlesen und Umsätzen mit Bestellnummer zuordnen (T-159, Standard: Probelauf)."""
        d = call.data
        new: dict = {}
        refunds: dict = {}
        try:
            if d.get("orders_csv"):
                new.update(amz.parse_orders_csv(d["orders_csv"]))
            if d.get("refunds_csv"):
                refunds = amz.parse_refunds_csv(d["refunds_csv"])
            if d.get("page_text"):
                for oid, o in amz.parse_page_text(d["page_text"]).items():
                    new.setdefault(oid, o)
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err
        if not new and not refunds and not store.amazon:
            raise HomeAssistantError("Keine Bestellungen erkannt. Bitte die Datei „Order History.csv“ aus dem Amazon-Export oder den kopierten Text der Seite „Ihre Bestellungen“ verwenden.")
        dry_run = d["dry_run"]
        orders = copy.deepcopy(store.amazon) if dry_run else store.amazon
        merged = amz.merge_orders(orders, new, refunds)
        bookings = copy.deepcopy(store.bookings) if dry_run else store.bookings
        plan = amz.plan_match(bookings, orders)
        applied = amz.apply_match(bookings, plan["assign"], store.items, store.accounts, store.rules, _amazon_resolver(dry_run))
        names = {cid: c.get("name", "") for cid, c in store.categories.items()}
        examples = []
        for bid, a in sorted(plan["assign"].items(), key=lambda kv: bookings[kv[0]].get("date") or "", reverse=True)[:12]:
            b = bookings[bid]
            cat = names.get(b.get("category")) or ("aufgeteilt" if b.get("splits") else str(b.get("category") or "").removeprefix("name:"))
            examples.append({"datum": b.get("date"), "betrag": b.get("amount"), "bestellung": a["order"], "sicher": a["sure"], "kategorie": cat,
                             "artikel": [p["title"][:60] for p in a["parts"]][:3], "weitere": max(0, len(a["parts"]) - 3)})
        open_titles: dict[str, int] = {}
        for a in plan["assign"].values():
            for p in a["parts"]:
                if not bk.amazon_part_category(store.rules, p["title"], p["amount"] if p["amount"] is not None else -1.0):
                    open_titles[p["title"][:70]] = open_titles.get(p["title"][:70], 0) + 1
        result = {"dry_run": dry_run, "bestellungen_neu": merged["neu"], "bestellungen_ersetzt": merged["ersetzt"], "bestellungen_unveraendert": merged["unveraendert"],
                  "rueckerstattungen": merged["rueckerstattungen"], "bestellungen_gesamt": len(orders), **plan["stats"], **applied, "beispiele": examples,
                  "artikel_ohne_regel": sorted(open_titles.items(), key=lambda kv: -kv[1])[:25], "artikel_ohne_regel_anzahl": len(open_titles)}
        if not dry_run:
            store.save()
        return result

    def amazon_groups(call):
        """Warengruppen der gespeicherten Amazon-Bestellungen mit Anzahl, gewählter Kategorie und Vorschlag (T-162)."""
        return {"gruppen": amz.group_overview(store.amazon, store.bookings, store.settings.get("amazon_groups") or {}, store.categories)}

    def set_amazon_groups(call):
        """Kategorie je Amazon-Warengruppe speichern (leer = keine Zuordnung). Wirkt auf neue Zuordnungen und "Regeln neu anwenden"."""
        mapping = dict(store.settings.get("amazon_groups") or {})  # zusammenführen: nicht übergebene Gruppen bleiben, leer = Zuordnung entfernen
        for group, cat in call.data["groups"].items():
            if cat and cat not in store.categories:
                raise HomeAssistantError(f"Kategorie für „{group}“ unbekannt")
            if cat:
                mapping[group] = cat
            else:
                mapping.pop(group, None)
        store.settings["amazon_groups"] = mapping
        store.sync_amazon_groups()
        store.save()
        return {"gespeichert": len(mapping)}

    def amazon_learn(call):
        """Regelvorschläge für Amazon-Artikel aus den bisherigen Zuordnungen (T-162, nur Vorschau)."""
        return {"vorschlaege": amz.learn_suggestions(store.bookings, store.rules, call.data["threshold"], 0.8), "schwelle": call.data["threshold"]}

    def add_amazon_rules(call):
        """Mehrere Amazon-Artikelregeln anlegen (T-162): Suchtext im Artikelnamen, Kategorie, Ausgaben."""
        made = 0
        for r in call.data["rules"]:
            if r["category"] not in store.categories:
                raise HomeAssistantError("Kategorie unbekannt")
            store.add_rule(pattern=r["pattern"], pattern_in="amazon", category=r["category"], sign="out")
            made += 1
        return {"angelegt": made}

    async def clear_amazon(call):
        """Amazon-Zuordnungen und gespeicherte Bestellungen entfernen (Standard: Probelauf); automatische Aufteilungen werden aufgehoben."""
        dry_run = call.data["dry_run"]
        touched = [bid for bid, b in store.bookings.items() if b.get("amazon")]
        auto = [bid for bid in touched if store.bookings[bid].get("splits") and all(p.get("auto") == "amazon" for p in store.bookings[bid]["splits"])]
        result = {"dry_run": dry_run, "umsaetze": len(touched), "aufteilungen": len(auto), "bestellungen": len(store.amazon)}
        if not dry_run:
            for bid in touched:
                b = store.bookings[bid]
                b.pop("amazon", None)
                if bid in auto:
                    b.pop("splits", None)
                    b.update(category=None, locked=False, rule=None)
                    bk.reclassify({bid: b}, store.items, store.accounts, store.rules, store.category_by_name)
            store.amazon.clear()
            store.save()
        return result

    async def import_depot_statements(call):
        """Käufe, Wiederanlagen und Verkäufe aus Wertpapierabrechnungen (PDF) übernehmen (T-136, Standard: Probelauf).

        Die Datei <config>/finanzcheck_import/depot_statements.json entsteht beim Upload im Panel (Reiter Depot)."""
        path = hass.config.path("finanzcheck_import", "depot_statements.json")

        def _read() -> dict:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)

        try:
            payload = await hass.async_add_executor_job(_read)
        except FileNotFoundError as err:
            raise HomeAssistantError("Keine Wertpapierabrechnung hochgeladen (Datei finanzcheck_import/depot_statements.json nicht gefunden)") from err
        except ValueError as err:
            raise HomeAssistantError("depot_statements.json ist kein gültiges JSON") from err
        dry_run = call.data["dry_run"]
        plan = depotpdf.plan_import(store.depots, store.positions, store.transactions, payload, call.data["create_positions"])
        files = [{"name": d.get("datei", ""), "format": "pdf", "layout": "depot", "anzahl": len(d.get("rows", []))} for d in payload.get("documents", [])]
        result = {"dry_run": dry_run, **plan["stats"], "tabelle": plan["rows"][:400], "tabelle_gekuerzt": len(plan["rows"]) > 400, "abgleich": plan["abgleich"],
                  "hinweise": plan["hinweise"], "dateien": [f["name"] for f in files]}
        if not dry_run:
            if not plan["add"] and not plan["new_positions"]:
                result["protokoll_id"] = None
            else:
                try:
                    result["protokoll_id"] = store.apply_depot_import(plan["add"], plan["new_positions"], plan["stats"], dt_util.now().isoformat(timespec="minutes"), files)
                except KeyError as err:
                    raise HomeAssistantError(str(err.args[0])) from err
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
        d = dict(call.data)
        units, price, when = d.pop("units", None), d.pop("buy_price", None), d.pop("buy_date", None)
        if units is not None and price is None:
            raise HomeAssistantError("Für den Bestand wird der Kaufkurs gebraucht (buy_price)")
        if units is None and (price is not None or when is not None):
            raise HomeAssistantError("Kaufkurs und Kaufdatum gehören zu einem Bestand (units)")
        if d.get("depot") and d["depot"] not in store.depots:
            raise KeyError(f"Depot {d['depot']} unbekannt")
        pid = store.add_position(**d)
        if units is not None:  # erste Kaufbuchung für den vorhandenen Bestand
            store.add_transaction(position=pid, date=when or dt_util.now().date().isoformat(), side="buy", units=units, price=price,
                                  fees=0.0, note="Anfangsbestand bei Anlage der Position")
        return {"id": pid}

    def update_position(call):
        d = dict(call.data)
        if d.get("depot") and d["depot"] not in store.depots:
            raise KeyError(f"Depot {d['depot']} unbekannt")
        store.update_position(d.pop("id"), **d)

    def set_price(call):
        store.set_price(call.data["position"], call.data["date"], call.data["price"])

    def add_transaction(call):
        return {"id": store.add_transaction(**dict(call.data))}

    def add_distribution(call):
        d = dict(call.data)
        try:
            return {"id": store.add_distribution(d["position"], d["date"], round(d["amount"], 2), d.get("tax"), d.get("note", ""))}
        except KeyError as err:
            raise HomeAssistantError(str(err.args[0])) from None

    def delete_distribution(call):
        try:
            store.delete_distribution(call.data["position"], call.data["id"])
        except KeyError as err:
            raise HomeAssistantError(str(err.args[0])) from None

    def get_position_history(call):
        pid = call.data["position"]
        if pid not in store.positions:
            raise HomeAssistantError(f"Position {pid} unbekannt")
        txs = [{**t, "id": tid} for tid, t in store.transactions.items() if t.get("position") == pid]
        prices = store.prices.get(pid) or {}
        last = prices[max(prices)] if prices else None
        ret = depot.portfolio_return({pid: store.positions[pid]}, txs, {pid: prices})["positions"]
        return {"position": pid, "name": store.positions[pid].get("name"), "last_price": last, "last_price_date": max(prices) if prices else None,
                "rendite": ret[0] if ret else None, "verfahren": depot.cost_methods(txs, last), **depot.position_history(txs, store.positions[pid].get("distributions"), last)}

    def get_depot_history(call):
        pid = call.data.get("position")
        if pid and pid not in store.positions:
            raise HomeAssistantError(f"Position {pid} unbekannt")
        return {"years": depot.yearly_history(store.positions, list(store.transactions.values()), store.prices, dt_util.now().date(), pid)}

    def suggest_fixed_items(call):
        return {"vorschlaege": recurring.detect(store.bookings, store.rules, dt_util.now().date(), posten=store.items)}

    def get_item_alerts(call):
        return {"hinweise": recurring.alerts(store.items, store.bookings, dt_util.now().date())}

    def set_budget(call):
        cid = call.data["category"]
        cat = store.categories.get(cid)
        if cat is None:
            raise HomeAssistantError(f"Kategorie {cid} unbekannt")
        amount = round(call.data["amount"], 2)
        if amount == 0:
            store.update_category(cid, budget=None, budget_carry=False, budget_from=None)
            return
        if cat.get("direction") == "income":
            raise HomeAssistantError("Für Einnahme-Kategorien gibt es kein Budget")
        start = call.data.get("from") or cat.get("budget_from") or dt_util.now().strftime("%Y-%m")
        store.update_category(cid, budget=amount, budget_carry=bool(call.data.get("carry", cat.get("budget_carry", False))), budget_from=start)

    def get_budgets(call):
        ym = call.data.get("month") or dt_util.now().strftime("%Y-%m")
        spend = bk.spending_by_category_month(store.bookings, store.categories)
        return {"month": ym, "budgets": budget.status(store.categories, spend, ym)}

    def get_outlook(call):
        today = dt_util.now().date()
        ym = call.data.get("month") or today.strftime("%Y-%m")
        spend = bk.spending_by_category_month(store.bookings, store.categories)
        return {"calendar": outlook.calendar_month(store.items, store.categories, store.bookings, ym, today),
                "forecast": outlook.forecast(store.items, store.categories, store.bookings, ym, today),
                "outliers": outlook.outliers(store.categories, spend, ym)}

    def get_year_analysis(call):
        today = dt_util.now().date()
        year = call.data.get("year") or today.year
        return yearreport.analysis(store.bookings, store.categories, year, today, taxyear.summary(store.bookings, store.tax, year, store.language))

    def set_tax_relevant(call):
        """Alter Dienst (T-039), bleibt als Abkürzung: ein = Steuerart "Sonstiges" von Hand, aus = Markierung entfernen (bei Zuordnung "keine Steuerart")."""
        bid = call.data["id"]
        b = store.bookings.get(bid)
        if b is None:
            raise HomeAssistantError(f"Umsatz {bid} unbekannt")
        if call.data["value"]:
            if taxyear.OTHER not in taxyear.types_of(store.tax, store.language):
                raise HomeAssistantError("Die Steuerart „Sonstiges“ gibt es nicht mehr; bitte set_booking_tax mit einer vorhandenen Steuerart nutzen")
            store.set_booking_tax(bid, "type", taxyear.OTHER)
        else:
            store.set_booking_tax(bid, "auto")
            if taxyear.booking_effective(store.bookings[bid], store.tax, store.language):
                store.set_booking_tax(bid, "off")

    def _tax_report(year):
        return taxyear.report(store.bookings, store.categories, store.items, store.accounts, store.tax, year, store.language)

    def get_tax_report(call):
        return {**_tax_report(call.data["year"]), "setup": taxyear.setup(store.tax, store.categories, store.items, store.language)}

    def export_tax_year(call):
        rep = _tax_report(call.data["year"])
        year = call.data["year"]
        if call.data.get("format") == "pdf":
            pdf = taxpdf.build_pdf(rep, store.language, currency(hass))
            return {"year": year, "format": "pdf", "filename": f"finanzcheck_steuerjahr_{year}.pdf", "pdf": base64.b64encode(pdf).decode("ascii"), "rows": rep["count"]}
        return {"year": year, "format": "csv", "filename": f"finanzcheck_steuerjahr_{year}.csv", "csv": taxyear.tax_csv(rep, store.language), "rows": rep["count"]}

    def save_tax_type(call):
        try:
            return {"id": store.tax_save_type(call.data.get("id"), call.data["name"])}
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err

    def delete_tax_type(call):
        try:
            store.tax_delete_type(call.data["id"])
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err

    def set_tax_link(call):
        try:
            store.tax_set_link(call.data["kind"], call.data["target"], call.data.get("type") or None, call.data.get("share", 100.0))
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err

    def set_booking_tax(call):
        try:
            store.set_booking_tax(call.data["id"], call.data.get("mode"), call.data.get("type"), call.data["share"] if "share" in call.data else "keep", call.data.get("note"))
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err

    def get_allocation(call):
        pf = depot.portfolio(store.positions, list(store.transactions.values()), store.prices, store.depots)
        rows = pf["positions"]
        return {**depot.allocation(rows, store.depots), "alerts": depot.price_alerts(rows)}

    def get_benchmark(call):
        """Vergleich der Rendite des Depots mit einem Vergleichswert (T-076): irgendeine Position mit Kursen, z. B. ein Welt-ETF auf der Watchlist."""
        pid = call.data["position"]
        if pid not in store.positions:
            raise HomeAssistantError(f"Position {pid} unbekannt")
        txs = list(store.transactions.values())
        first = call.data.get("from") or min((t["date"] for t in txs), default=None)
        res = depot.portfolio_return(store.positions, txs, store.prices)
        return {"position": store.positions[pid]["name"], **depot.benchmark(store.prices.get(pid, {}), first, res.get("total_irr_prozent")),
                "complete": res.get("complete")}

    def get_returns(call):
        res = depot.portfolio_return(store.positions, list(store.transactions.values()), store.prices)
        return {"stand": dt_util.now().date().isoformat(), **res}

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
        store.apply_account_rates(upto)
        store.apply_contract_end_auto(upto)  # nur bei eingeschalteter Einstellung (Standard aus, T-140)
        return store.add_generated(new)

    handlers = {
        "add_category": (add_category, SupportsResponse.OPTIONAL),
        "update_category": (update_category, SupportsResponse.NONE),
        "delete_category": (delete_category, SupportsResponse.NONE),
        "merge_categories": (merge_categories, SupportsResponse.OPTIONAL),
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
        "add_distribution": (add_distribution, SupportsResponse.OPTIONAL),
        "delete_distribution": (delete_distribution, SupportsResponse.NONE),
        "get_position_history": (get_position_history, SupportsResponse.ONLY),
        "get_benchmark": (get_benchmark, SupportsResponse.ONLY),
        "get_returns": (get_returns, SupportsResponse.ONLY),
        "get_allocation": (get_allocation, SupportsResponse.ONLY),
        "get_year_analysis": (get_year_analysis, SupportsResponse.ONLY),
        "set_tax_relevant": (set_tax_relevant, SupportsResponse.NONE),
        "export_tax_year": (export_tax_year, SupportsResponse.ONLY),
        "get_tax_report": (get_tax_report, SupportsResponse.ONLY),
        "save_tax_type": (save_tax_type, SupportsResponse.OPTIONAL),
        "delete_tax_type": (delete_tax_type, SupportsResponse.NONE),
        "set_tax_link": (set_tax_link, SupportsResponse.NONE),
        "set_booking_tax": (set_booking_tax, SupportsResponse.NONE),
        "get_outlook": (get_outlook, SupportsResponse.ONLY),
        "set_budget": (set_budget, SupportsResponse.NONE),
        "get_budgets": (get_budgets, SupportsResponse.ONLY),
        "suggest_fixed_items": (suggest_fixed_items, SupportsResponse.ONLY),
        "get_item_alerts": (get_item_alerts, SupportsResponse.ONLY),
        "get_depot_history": (get_depot_history, SupportsResponse.ONLY),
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
        "split_booking": (split_booking, SupportsResponse.OPTIONAL),
        "get_collective_split": (get_collective_split, SupportsResponse.ONLY),
        "unsplit_booking": (unsplit_booking, SupportsResponse.NONE),
        "add_rule": (add_rule, SupportsResponse.OPTIONAL),
        "update_rule": (update_rule, SupportsResponse.NONE),
        "delete_rule": (delete_rule, SupportsResponse.NONE),
        "suggest_rule": (suggest_rule, SupportsResponse.ONLY),
        "preview_rule": (preview_rule, SupportsResponse.ONLY),
        "get_rule_overview": (get_rule_overview, SupportsResponse.ONLY),
        "explain_booking": (explain_booking, SupportsResponse.ONLY),
        "suggest_categories": (suggest_categories, SupportsResponse.ONLY),
        "suggest_transfers": (suggest_transfers, SupportsResponse.ONLY),
        "suggest_plans": (suggest_plans, SupportsResponse.ONLY),
        "set_learn_threshold": (set_learn_threshold, SupportsResponse.NONE),
        "set_default_account": (set_default_account, SupportsResponse.NONE),
        "add_partial_payment": (add_partial_payment, SupportsResponse.OPTIONAL),
        "undo_partial_payment": (undo_partial_payment, SupportsResponse.OPTIONAL),
        "assign_bookings": (assign_bookings, SupportsResponse.OPTIONAL),
        "assign_booking_account": (assign_booking_account, SupportsResponse.OPTIONAL),
        "move_rule": (move_rule, SupportsResponse.OPTIONAL),
        "rename_csv_profile": (rename_csv_profile, SupportsResponse.NONE),
        "delete_csv_profile": (delete_csv_profile, SupportsResponse.NONE),
        "apply_rules": (apply_rules, SupportsResponse.OPTIONAL),
        "import_prices": (import_prices, SupportsResponse.OPTIONAL),
        "set_default_rules": (set_default_rules, SupportsResponse.NONE),
        "end_item_at_contract_end": (end_item_at_contract_end, SupportsResponse.OPTIONAL),
        "ignore_contract_end": (ignore_contract_end, SupportsResponse.NONE),
        "set_contract_end_auto": (set_contract_end_auto, SupportsResponse.NONE),
        "set_online_prices": (set_online_prices, SupportsResponse.NONE),
        "export_data": (export_data, SupportsResponse.ONLY),
        "apply_starter_pack": (apply_starter_pack, SupportsResponse.OPTIONAL),
        "set_demo_data": (set_demo_data, SupportsResponse.OPTIONAL),
        "dismiss_onboarding": (dismiss_onboarding, SupportsResponse.NONE),
        "import_bookings": (import_bookings, SupportsResponse.ONLY),
        "import_transactions": (import_transactions, SupportsResponse.ONLY),
        "import_depot_statements": (import_depot_statements, SupportsResponse.ONLY),
        "import_amazon": (import_amazon, SupportsResponse.ONLY),
        "clear_amazon": (clear_amazon, SupportsResponse.ONLY),
        "amazon_groups": (amazon_groups, SupportsResponse.ONLY),
        "set_amazon_groups": (set_amazon_groups, SupportsResponse.OPTIONAL),
        "amazon_learn": (amazon_learn, SupportsResponse.ONLY),
        "add_amazon_rules": (add_amazon_rules, SupportsResponse.OPTIONAL),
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
