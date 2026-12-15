"""Wiederherstellung aus einem FinanzCheck-Export (Aufgabe T-042).

Reine Logik ohne Home Assistant. Liest das ZIP aus `dataexport.build_zip` (Datei `finanzcheck.json`), prüft es streng und liefert
den Datenbestand (auf die aktuelle Schemaversion gehoben, siehe `migrations.py`) und eine Gegenüberstellung "jetzt / im Export".
Das Zurückschreiben (mit Sicherung vorher und Rücknahme bei Fehlern) machen `FinanzStore.restore_all` und die Panel-Schnittstelle.
"""

from __future__ import annotations

import io
import json
import zipfile
from typing import Any

from . import migrations
from .dataexport import FORMAT, FORMAT_VERSION, OBJECT_TABLES

JSON_NAME = "finanzcheck.json"
MAX_JSON_BYTES = 200 * 1024 * 1024  # entpackt; schützt vor ZIP-Bomben

# Sammlungen des Datenbestands (Schlüssel wie in `FinanzStore._as_dict`) mit Anzeigename; alle sind Wörterbücher.
COLLECTIONS: dict[str, str] = {
    "categories": "Kategorien",
    "items": "Posten",
    "actuals": "Ist-Beträge",
    "accounts": "Konten",
    "balances": "Kontostände",
    "bookings": "Umsätze",
    "rules": "Regeln",
    "amazon": "Amazon-Bestellungen",
    "depots": "Depots",
    "positions": "Positionen",
    "transactions": "Depot-Transaktionen",
    "plans": "Sparpläne",
    "prices": "Kurse",
    "price_live": "Live-Kurs-Markierungen",
    "settings": "Einstellungen",
}
SERIES = ("prices", "balances")  # {id: {Datum: Wert}}: gezählt werden die einzelnen Werte


class RestoreError(Exception):
    """Der Export ist nicht verwendbar; es wurde nichts verändert."""


def read_export(raw: bytes) -> dict[str, Any]:
    """Prüft das ZIP und gibt {"data", "exported", "app_version", "schema_from", "ignored"} zurück oder wirft `RestoreError`."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw))
    except (zipfile.BadZipFile, OSError):
        raise RestoreError("Die Datei ist kein gültiges ZIP. Bitte den Export von FinanzCheck (finanzcheck_export_….zip) wählen.") from None
    with zf:
        try:
            info = zf.getinfo(JSON_NAME)
        except KeyError:
            raise RestoreError(f"Im ZIP fehlt {JSON_NAME}. Das ist kein FinanzCheck-Export.") from None
        if info.file_size > MAX_JSON_BYTES:
            raise RestoreError("Der Export ist unplausibel groß und wird nicht gelesen.")
        try:
            doc = json.loads(zf.read(info).decode("utf-8"))
        except (ValueError, zipfile.BadZipFile, OSError):
            raise RestoreError(f"{JSON_NAME} ist beschädigt und nicht lesbar.") from None
    if not isinstance(doc, dict) or doc.get("format") != FORMAT:
        raise RestoreError("Das ist kein FinanzCheck-Export (Formatkennung fehlt oder stimmt nicht).")
    version = doc.get("version")
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise RestoreError("Die Exportversion fehlt oder ist ungültig.")
    if version > FORMAT_VERSION:
        raise RestoreError(f"Der Export hat die Formatversion {version}, diese FinanzCheck-Version kennt nur bis {FORMAT_VERSION}. Bitte FinanzCheck aktualisieren.")
    data = doc.get("data")
    if not isinstance(data, dict):
        raise RestoreError("Die Daten im Export fehlen.")
    known = {k: data[k] for k in COLLECTIONS if k in data}
    if not known:
        raise RestoreError("Der Export enthält keine bekannten Daten.")
    for key, value in known.items():
        if not isinstance(value, dict):
            raise RestoreError(f"„{COLLECTIONS[key]}“ ({key}) im Export hat ein ungültiges Format.")
        if key in OBJECT_TABLES and not all(isinstance(v, dict) for v in value.values()):
            raise RestoreError(f"„{COLLECTIONS[key]}“ ({key}) im Export enthält ungültige Einträge.")
    clean: dict[str, Any] = dict(known)
    if migrations.SCHEMA_KEY in data:
        clean[migrations.SCHEMA_KEY] = data[migrations.SCHEMA_KEY]
    try:
        migrated, start = migrations.migrate(clean)
    except (migrations.SchemaTooNew, migrations.MigrationError) as err:
        raise RestoreError(str(err)) from None
    return {
        "data": migrated,
        "exported": doc.get("exported"),
        "app_version": doc.get("app_version"),
        "schema_from": start,
        "ignored": sorted(k for k in data if k not in COLLECTIONS and k != migrations.SCHEMA_KEY),
    }


def _count(data: dict[str, Any], key: str) -> int:
    value = data.get(key) or {}
    if key in SERIES:
        return sum(len(s) for s in value.values() if isinstance(s, dict))
    return len(value)


def compare(current: dict[str, Any], new: dict[str, Any]) -> list[dict[str, Any]]:
    """Je Sammlung: Anzahl jetzt und im Export (`new` ist der Bestand aus `read_export`)."""
    return [{"key": key, "label": label, "now": _count(current, key), "export": _count(new, key)} for key, label in COLLECTIONS.items()]
