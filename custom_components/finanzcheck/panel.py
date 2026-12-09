"""Panel: Seitenleisten-Eintrag und Websocket-API (nur für Admins und freigegebene Benutzer)."""

from __future__ import annotations

import functools
import importlib
import inspect
import json
import os
from http import HTTPStatus
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import voluptuous as vol

from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers.http import KEY_HASS, HomeAssistantView
from homeassistant.requirements import async_process_requirements
from homeassistant.util import dt as dt_util

from . import bankstatement, bookings, cryptobak, csvimport, dataexport, depot, depotpdf, gain, paneldata, restore, structured
from .const import DOMAIN, PANEL_VERSION, currency, user_allowed

PANEL_PATH = "finanzcheck"
STATIC_URL = "/finanzcheck_static"
_FLAG = f"{DOMAIN}_panel_static_and_ws"
# Wird erst beim ersten Kontoauszug-Upload nachinstalliert (nicht beim Start), damit ein Fehlschlag die Integration nicht stört.
# `cryptography` (für die AES-verschlüsselten PDFs der Bank) gehört zu Home Assistant selbst.
PYPDF_REQUIREMENT = "pypdf==7.1.1"


def _runtime(hass: HomeAssistant) -> Any:
    for entry in hass.config_entries.async_entries(DOMAIN):
        runtime = getattr(entry, "runtime_data", None)
        if runtime is not None:
            return runtime
    raise HomeAssistantError("FinanzCheck ist nicht geladen")


def _require_allowed(func):
    """Websocket-Befehl nur für Admins und freigegebene Benutzer (Ersatz für require_admin)."""

    @functools.wraps(func)
    def wrapper(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> Any:
        if not user_allowed(hass, connection.user):
            raise Unauthorized()
        return func(hass, connection, msg)

    return wrapper


@websocket_api.websocket_command(
    {vol.Required("type"): "finanzcheck/data", vol.Optional("month"): vol.Match(r"^\d{4}-(0[1-9]|1[0-2])$")}
)
@_require_allowed
@websocket_api.async_response
async def ws_data(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    runtime = _runtime(hass)
    today = dt_util.now().date()
    month = msg.get("month") or today.strftime("%Y-%m")
    connection.send_result(msg["id"], paneldata.build_data(runtime.store, month, today, currency(hass)))


@websocket_api.websocket_command(
    {vol.Required("type"): "finanzcheck/month_categories", vol.Optional("month"): vol.Match(r"^\d{4}-(0[1-9]|1[0-2])$")}
)
@_require_allowed
@websocket_api.async_response
async def ws_month_categories(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """Ausgaben je Kategorie für einen Monat (Datenquelle der Monatskarte); ohne Monat der letzte mit Daten."""
    store = _runtime(hass).store
    cm = bookings.spending_by_category_month(store.bookings, store.categories)
    months = bookings.months_with_spending(cm)
    month = msg.get("month") or (months[-1] if months else dt_util.now().strftime("%Y-%m"))
    connection.send_result(
        msg["id"], {"month": month, "months": months, "currency": currency(hass), "categories": bookings.category_values_for_month(cm, month)}
    )


@websocket_api.websocket_command({vol.Required("type"): "finanzcheck/gain"})
@_require_allowed
@websocket_api.async_response
async def ws_gain(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """Gewinn/Verlust je Anlage nach Woche, Monat, Quartal und Jahr (Datenquelle der Karte finanzcheck-gain-card, T-157); nur lesend."""
    store = _runtime(hass).store
    today = dt_util.now().date()
    connection.send_result(msg["id"], {"currency": currency(hass), "today": today.isoformat(), "positions": gain.build(store, today, depot.fifo)})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "finanzcheck/call",
        vol.Required("service"): str,
        vol.Optional("data", default={}): dict,
    }
)
@_require_allowed
@websocket_api.async_response
async def ws_call(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """Ruft denselben (validierten) Handler auf wie der gleichnamige Service."""
    runtime = _runtime(hass)
    name = msg["service"]
    if name not in runtime.handlers:
        connection.send_error(msg["id"], "not_found", f"Unbekannter Dienst {name}")
        return
    try:
        data = runtime.schemas[name](msg["data"])
    except vol.Invalid as err:
        connection.send_error(msg["id"], "invalid_format", str(err))
        return
    call = SimpleNamespace(data=data, context=connection.context(msg))
    try:
        result = runtime.handlers[name](call)
        if inspect.isawaitable(result):
            result = await result
    except KeyError as err:
        connection.send_error(msg["id"], "not_found", str(err))
        return
    except HomeAssistantError as err:
        connection.send_error(msg["id"], "home_assistant_error", str(err))
        return
    connection.send_result(msg["id"], result or {})


async def _ensure_pypdf(hass: HomeAssistant) -> str | None:
    """Stellt sicher, dass pypdf importierbar ist. Gibt eine Fehlermeldung zurück oder None."""
    try:
        await hass.async_add_executor_job(importlib.import_module, "pypdf")
        return None
    except ImportError:
        pass
    try:
        await async_process_requirements(hass, DOMAIN, [PYPDF_REQUIREMENT], is_built_in=False)
        importlib.invalidate_caches()
        await hass.async_add_executor_job(importlib.import_module, "pypdf")
    except Exception as err:  # noqa: BLE001 - jeder Fehler wird dem Nutzer verständlich gemeldet
        return (
            f"Das Zusatzpaket pypdf konnte nicht installiert werden ({type(err).__name__}). "
            "Ohne dieses Paket ist kein Upload möglich; der Import über die Datei finanzcheck_import/bookings.json funktioniert weiter."
        )
    return None


def _discard_pending(path: str) -> bool:
    """Wartende Importdatei verwerfen (T-114): abgebrochene Uploads dürfen nicht in einen späteren Import einfließen. True, wenn eine Datei da war."""
    try:
        os.remove(path)
        return True
    except FileNotFoundError:
        return False


def _process_upload(files: list[tuple[str, bytes]], path: str, last: dict | None) -> dict:
    """Läuft im Executor: PDFs lesen, streng prüfen, Importdatei schreiben (ergänzt eine vorhandene)."""
    texts = [(name, bankstatement.pdf_text(data)) for name, data in files]
    existing = None
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as fh:
                existing = json.load(fh)
        except ValueError:
            existing = None
    result = bankstatement.build_import(texts, existing, last)
    payload = result.pop("payload")
    if payload is not None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)
    result["written"] = payload is not None
    return result


def _process_structured(files: list[tuple[str, bytes]], path: str) -> dict:
    """Läuft im Executor: CAMT.053-/MT940-Dateien lesen, streng prüfen, Importdatei schreiben (ergänzt eine vorhandene)."""
    existing = None
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as fh:
                existing = json.load(fh)
        except ValueError:
            existing = None
    result = structured.build_import(files, existing)
    payload = result.pop("payload")
    if payload is not None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)
    result["written"] = payload is not None
    result["structured"] = True
    return result


def _process_csv(files: list[tuple[str, bytes]], path: str, mapping: dict | None, preview: bool, profiles: list) -> dict:
    """Läuft im Executor: CSV-Dateien lesen und prüfen; ohne Vorschau die Importdatei schreiben (ergänzt eine vorhandene)."""
    existing = None
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as fh:
                existing = json.load(fh)
        except ValueError:
            existing = None
    result = csvimport.build_import(files, mapping, existing, profiles)
    payload = result.pop("payload")
    written = False
    if payload is not None and not preview:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)
        written = True
    result["written"] = written
    result["preview"] = preview
    result["can_import"] = payload is not None
    result["field_labels"] = csvimport.FIELD_LABELS
    result["field_order"] = list(csvimport.FIELDS)
    return result


class UploadView(HomeAssistantView):
    """Kontoauszug-PDFs hochladen (nur Admin). Schreibt finanzcheck_import/bookings.json, importiert wird danach im Panel."""

    url = "/api/finanzcheck/upload"
    name = "api:finanzcheck:upload"
    requires_auth = True
    max_body_size = 40 * 1024 * 1024

    async def post(self, request: Any) -> Any:
        hass: HomeAssistant = request.app[KEY_HASS]
        user = request.get("hass_user")
        if not user_allowed(hass, user):
            return self.json({"ok": False, "error": "Nicht freigegeben"}, HTTPStatus.FORBIDDEN)
        files: list[tuple[str, bytes]] = []
        form: dict[str, str] = {}
        try:
            reader = await request.multipart()
            while (part := await reader.next()) is not None:
                if getattr(part, "filename", None):
                    files.append((part.filename, bytes(await part.read(decode=False))))
                elif part.name in ("mapping", "preview", "replace"):
                    form[part.name] = (await part.text())[:20000]
        except Exception:  # noqa: BLE001
            return self.json({"ok": False, "error": "Der Upload konnte nicht gelesen werden"}, HTTPStatus.BAD_REQUEST)
        if not files:
            return self.json({"ok": False, "error": "Keine Datei erhalten"}, HTTPStatus.BAD_REQUEST)
        is_pdf = [data.startswith(b"%PDF") for _, data in files]
        if any(is_pdf) and not all(is_pdf):
            return self.json({"ok": False, "error": "Bitte entweder nur PDF-Dateien oder nur CSV-Dateien hochladen"}, HTTPStatus.BAD_REQUEST)
        runtime = _runtime(hass)
        path = hass.config.path("finanzcheck_import", "bookings.json")
        if form.get("replace") == "1":
            # Ein neuer Upload ersetzt die wartende Importdatei, er ergänzt sie nicht (T-114). Ohne `replace` (z. B. eigene Skripte) wird wie bisher ergänzt.
            await hass.async_add_executor_job(_discard_pending, path)
        if not any(is_pdf) and structured.is_structured(files):
            try:
                result = await hass.async_add_executor_job(_process_structured, files, path)
            except Exception as err:  # noqa: BLE001
                return self.json({"ok": False, "error": f"Datei konnte nicht gelesen werden ({type(err).__name__})"}, HTTPStatus.UNPROCESSABLE_ENTITY)
            return self.json({"ok": result["written"], **result}, HTTPStatus.OK if result["written"] else HTTPStatus.UNPROCESSABLE_ENTITY)
        if not all(is_pdf):
            if any(len(data) > 10 * 1024 * 1024 for _, data in files):
                return self.json({"ok": False, "error": "CSV-Datei zu groß (mehr als 10 MB)"}, HTTPStatus.BAD_REQUEST)
            try:
                mapping = json.loads(form["mapping"]) if form.get("mapping") else None
                if mapping is not None and not isinstance(mapping, dict):
                    raise ValueError
            except ValueError:
                return self.json({"ok": False, "error": "Ungültige Spaltenzuordnung"}, HTTPStatus.BAD_REQUEST)
            preview = form.get("preview") == "1"
            try:
                result = await hass.async_add_executor_job(_process_csv, files, path, mapping, preview, runtime.store.csv_profiles)
            except Exception as err:  # noqa: BLE001
                return self.json({"ok": False, "error": f"CSV konnte nicht gelesen werden ({type(err).__name__})"}, HTTPStatus.UNPROCESSABLE_ENTITY)
            analysis = result.get("analysis") or {}
            if result["written"] and analysis.get("signature"):
                runtime.store.save_csv_profile(analysis["signature"], analysis["fields"], analysis["options"],
                                               [str(c)[:40] for c in analysis.get("columns", [])], os.path.splitext(files[0][0])[0] if files else "")
            ok = result["can_import"] if preview else result["written"]
            return self.json({"ok": ok, **result}, HTTPStatus.OK if (ok or preview) else HTTPStatus.UNPROCESSABLE_ENTITY)
        if (error := await _ensure_pypdf(hass)) is not None:
            return self.json({"ok": False, "error": error}, HTTPStatus.INTERNAL_SERVER_ERROR)
        try:
            result = await hass.async_add_executor_job(_process_upload, files, path, runtime.store.last_statement)
        except Exception as err:  # noqa: BLE001
            return self.json({"ok": False, "error": f"PDF konnte nicht gelesen werden ({type(err).__name__})"}, HTTPStatus.UNPROCESSABLE_ENTITY)
        return self.json({"ok": result["written"], **result}, HTTPStatus.OK if result["written"] else HTTPStatus.UNPROCESSABLE_ENTITY)


    async def delete(self, request: Any) -> Any:
        """Wartende Importdatei verwerfen: das Importfenster wurde ohne Import geschlossen (T-114)."""
        hass: HomeAssistant = request.app[KEY_HASS]
        if not user_allowed(hass, request.get("hass_user")):
            return self.json({"ok": False, "error": "Nicht freigegeben"}, HTTPStatus.FORBIDDEN)
        path = hass.config.path("finanzcheck_import", "bookings.json")
        removed = await hass.async_add_executor_job(_discard_pending, path)
        return self.json({"ok": True, "removed": removed})


def _process_depot_upload(files: list[tuple[str, bytes]], path: str) -> dict:
    """Läuft im Executor: Wertpapierabrechnungen (PDF) lesen, streng prüfen, Importdatei schreiben (T-136). Nicht lesbare Dateien werden gemeldet."""
    texts: list[tuple[str, str]] = []
    unreadable: list[dict[str, str]] = []
    for name, data in files:
        try:
            texts.append((name, depotpdf.pdf_text(data)))
        except Exception as err:  # noqa: BLE001 - eine kaputte Datei darf die anderen nicht verhindern
            unreadable.append({"datei": name, "grund": f"PDF nicht lesbar ({type(err).__name__})"})
    result = depotpdf.build_import(texts, None)
    result["skipped"] = unreadable + result["skipped"]
    payload = result.pop("payload")
    if payload is not None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)
    result["written"] = payload is not None
    return result


class DepotUploadView(HomeAssistantView):
    """Wertpapierabrechnungen (PDF) hochladen (T-136). Schreibt finanzcheck_import/depot_statements.json; importiert wird danach im Panel."""

    url = "/api/finanzcheck/depot_upload"
    name = "api:finanzcheck:depot_upload"
    requires_auth = True
    max_body_size = 60 * 1024 * 1024

    async def post(self, request: Any) -> Any:
        hass: HomeAssistant = request.app[KEY_HASS]
        if not user_allowed(hass, request.get("hass_user")):
            return self.json({"ok": False, "error": "Nicht freigegeben"}, HTTPStatus.FORBIDDEN)
        files: list[tuple[str, bytes]] = []
        try:
            reader = await request.multipart()
            while (part := await reader.next()) is not None:
                if getattr(part, "filename", None):
                    files.append((part.filename, bytes(await part.read(decode=False))))
        except Exception:  # noqa: BLE001
            return self.json({"ok": False, "error": "Der Upload konnte nicht gelesen werden"}, HTTPStatus.BAD_REQUEST)
        if not files:
            return self.json({"ok": False, "error": "Keine Datei erhalten"}, HTTPStatus.BAD_REQUEST)
        if not all(data.startswith(b"%PDF") for _, data in files):
            return self.json({"ok": False, "error": "Bitte nur PDF-Dateien der Wertpapierabrechnung hochladen"}, HTTPStatus.BAD_REQUEST)
        path = hass.config.path("finanzcheck_import", "depot_statements.json")
        await hass.async_add_executor_job(_discard_pending, path)  # ein neuer Upload ersetzt die wartende Datei
        if (error := await _ensure_pypdf(hass)) is not None:
            return self.json({"ok": False, "error": error}, HTTPStatus.INTERNAL_SERVER_ERROR)
        try:
            result = await hass.async_add_executor_job(_process_depot_upload, files, path)
        except Exception as err:  # noqa: BLE001
            return self.json({"ok": False, "error": f"PDF konnte nicht gelesen werden ({type(err).__name__})"}, HTTPStatus.UNPROCESSABLE_ENTITY)
        return self.json({"ok": result["written"], **result}, HTTPStatus.OK if result["written"] else HTTPStatus.UNPROCESSABLE_ENTITY)

    async def delete(self, request: Any) -> Any:
        """Wartende Datei verwerfen: das Prüffenster wurde ohne Import geschlossen."""
        hass: HomeAssistant = request.app[KEY_HASS]
        if not user_allowed(hass, request.get("hass_user")):
            return self.json({"ok": False, "error": "Nicht freigegeben"}, HTTPStatus.FORBIDDEN)
        path = hass.config.path("finanzcheck_import", "depot_statements.json")
        removed = await hass.async_add_executor_job(_discard_pending, path)
        return self.json({"ok": True, "removed": removed})


class ExportView(HomeAssistantView):
    """Alle Daten als ZIP herunterladen (JSON + CSV je Tabelle), nur für Admins und freigegebene Benutzer."""

    url = "/api/finanzcheck/export"
    name = "api:finanzcheck:export"
    requires_auth = True

    async def get(self, request: Any) -> Any:
        from aiohttp import web

        hass: HomeAssistant = request.app[KEY_HASS]
        if not user_allowed(hass, request.get("hass_user")):
            return self.json({"ok": False, "error": "Nicht freigegeben"}, HTTPStatus.FORBIDDEN)
        now = dt_util.now()
        data = _runtime(hass).store.export_dict()
        body = await hass.async_add_executor_job(dataexport.build_zip, data, now.isoformat(timespec="seconds"), PANEL_VERSION)
        return web.Response(
            body=body,
            content_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="{dataexport.file_name(now.date().isoformat())}"',
                "Cache-Control": "no-store",
            },
        )


    async def post(self, request: Any) -> Any:
        """Verschlüsselter Export (.fcbak, T-013): Passwort im JSON-Body (nicht in der URL), mindestens 8 Zeichen, wird nicht gespeichert."""
        from aiohttp import web

        hass: HomeAssistant = request.app[KEY_HASS]
        if not user_allowed(hass, request.get("hass_user")):
            return self.json({"ok": False, "error": "Nicht freigegeben"}, HTTPStatus.FORBIDDEN)
        try:
            password = (await request.json()).get("password")
        except Exception:  # noqa: BLE001
            return self.json({"ok": False, "error": "Passwort fehlt"}, HTTPStatus.BAD_REQUEST)
        now = dt_util.now()
        store = _runtime(hass).store

        def _build() -> bytes:
            return cryptobak.encrypt(dataexport.build_zip(store.export_dict(), now.isoformat(timespec="seconds"), PANEL_VERSION), password)

        try:
            body = await hass.async_add_executor_job(_build)
        except cryptobak.CryptoError as err:
            return self.json({"ok": False, "error": str(err)}, HTTPStatus.BAD_REQUEST)
        except Exception as err:  # noqa: BLE001
            return self.json({"ok": False, "error": f"Verschlüsselung fehlgeschlagen ({type(err).__name__})"}, HTTPStatus.INTERNAL_SERVER_ERROR)
        return web.Response(body=body, content_type="application/octet-stream",
                            headers={"Content-Disposition": f'attachment; filename="finanzcheck_export_{now.date().isoformat()}.fcbak"', "Cache-Control": "no-store"})


class RestoreView(HomeAssistantView):
    """Daten aus einem FinanzCheck-Export wiederherstellen (T-042): zuerst Probelauf (Standard), mit apply=1 anwenden."""

    url = "/api/finanzcheck/restore"
    name = "api:finanzcheck:restore"
    requires_auth = True
    max_body_size = 100 * 1024 * 1024

    async def post(self, request: Any) -> Any:
        hass: HomeAssistant = request.app[KEY_HASS]
        if not user_allowed(hass, request.get("hass_user")):
            return self.json({"ok": False, "error": "Nicht freigegeben"}, HTTPStatus.FORBIDDEN)
        raw: bytes | None = None
        apply = False
        password = ""
        try:
            reader = await request.multipart()
            while (part := await reader.next()) is not None:
                if getattr(part, "filename", None):
                    raw = bytes(await part.read(decode=False))
                elif part.name == "apply":
                    apply = (await part.text())[:5] == "1"
                elif part.name == "password":
                    password = (await part.text())[:500]
        except Exception:  # noqa: BLE001
            return self.json({"ok": False, "error": "Der Upload konnte nicht gelesen werden"}, HTTPStatus.BAD_REQUEST)
        if not raw:
            return self.json({"ok": False, "error": "Keine Datei erhalten"}, HTTPStatus.BAD_REQUEST)
        store = _runtime(hass).store
        if cryptobak.is_encrypted(raw):
            if not password:
                return self.json({"ok": False, "password_required": True, "error": "Diese Sicherung ist verschlüsselt, bitte das Passwort eingeben"}, HTTPStatus.UNPROCESSABLE_ENTITY)
            try:
                raw = await hass.async_add_executor_job(cryptobak.decrypt, raw, password)
            except cryptobak.CryptoError as err:
                return self.json({"ok": False, "password_required": True, "error": str(err)}, HTTPStatus.UNPROCESSABLE_ENTITY)
        try:
            export = await hass.async_add_executor_job(restore.read_export, raw)
        except restore.RestoreError as err:
            return self.json({"ok": False, "error": str(err)}, HTTPStatus.UNPROCESSABLE_ENTITY)
        except Exception as err:  # noqa: BLE001
            return self.json({"ok": False, "error": f"Der Export konnte nicht gelesen werden ({type(err).__name__})"}, HTTPStatus.UNPROCESSABLE_ENTITY)
        rows = restore.compare(store.export_dict(), export["data"])
        info = {"exported": export["exported"], "app_version": export["app_version"], "rows": rows, "ignored": export["ignored"]}
        if not apply:
            return self.json({"ok": True, "applied": False, **info})
        now = dt_util.now()
        backup = hass.config.path("finanzcheck_export", f"vor_wiederherstellung_{now.strftime('%Y-%m-%d_%H%M%S')}.zip")
        try:
            body = await hass.async_add_executor_job(dataexport.build_zip, store.export_dict(), now.isoformat(timespec="seconds"), PANEL_VERSION)

            def _write() -> None:
                os.makedirs(os.path.dirname(backup), exist_ok=True)
                with open(backup, "wb") as fh:
                    fh.write(body)

            await hass.async_add_executor_job(_write)
        except Exception as err:  # noqa: BLE001 - ohne Sicherung des jetzigen Stands wird nichts überschrieben
            return self.json({"ok": False, "error": f"Die Sicherung des jetzigen Stands ist fehlgeschlagen ({type(err).__name__}); es wurde nichts geändert"}, HTTPStatus.INTERNAL_SERVER_ERROR)
        try:
            store.restore_all(export["data"])
        except Exception as err:  # noqa: BLE001
            return self.json({"ok": False, "error": f"Wiederherstellung fehlgeschlagen ({type(err).__name__}); der alte Stand ist unverändert"}, HTTPStatus.INTERNAL_SERVER_ERROR)
        return self.json({"ok": True, "applied": True, "backup": os.path.basename(backup), **info})


async def async_register(hass: HomeAssistant) -> None:
    """Statische Datei, Websocket-Befehle (einmalig) und Seitenleisten-Panel registrieren."""
    if not hass.data.get(_FLAG):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "frontend"), False)]
        )
        websocket_api.async_register_command(hass, ws_data)
        websocket_api.async_register_command(hass, ws_call)
        websocket_api.async_register_command(hass, ws_month_categories)
        websocket_api.async_register_command(hass, ws_gain)
        # Eigene Dashboard-Karte (nur JS, keine Daten; die Daten kommen per Admin-Websocket) automatisch auf allen Seiten laden
        frontend.add_extra_js_url(hass, f"{STATIC_URL}/cards.js?v={PANEL_VERSION}")
        hass.http.register_view(UploadView())
        hass.http.register_view(DepotUploadView())
        hass.http.register_view(ExportView())
        hass.http.register_view(RestoreView())
        hass.data[_FLAG] = True
    if PANEL_PATH not in hass.data.get(frontend.DATA_PANELS, {}):
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL_PATH,
            webcomponent_name="finanzcheck-panel",
            sidebar_title="FinanzCheck",
            sidebar_icon="mdi:cash-multiple",
            module_url=f"{STATIC_URL}/panel.js?v={PANEL_VERSION}",
            require_admin=False,  # Zugriff wird serverseitig geprüft (Admins + Benutzerauswahl in den Optionen)
        )


def unregister(hass: HomeAssistant) -> None:
    frontend.async_remove_panel(hass, PANEL_PATH, warn_if_unknown=False)
