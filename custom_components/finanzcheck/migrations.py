"""Schemaversion und Migrationsrahmen für den Datenbestand (Aufgabe T-041).

Reine Logik ohne Home Assistant. Die Schemaversion (`schema_version` im Datenbestand) ist unabhängig von der HA-Storage-Version
(`STORAGE_VERSION`). Daten ohne Eintrag (alter Bestand) gelten als Version 1.

Eine Migration ist eine Funktion `f(data) -> data`, die den Bestand von Version n auf n+1 hebt. Sie steht in `MIGRATIONS[n]`.
Beim Laden laufen alle nötigen Schritte der Reihe nach auf einer Kopie; schlägt einer fehl, bleibt der Original-Bestand unverändert
und der Fehler wird gemeldet (`MigrationError`). Ist der Bestand neuer als `SCHEMA_VERSION`, wird nichts verändert (`SchemaTooNew`).
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from typing import Any

SCHEMA_VERSION = 1
SCHEMA_KEY = "schema_version"

# {Ausgangsversion: Funktion}, die den Bestand auf Ausgangsversion + 1 hebt. Heute gibt es keine Schritte (Startzustand ist 1).
MIGRATIONS: dict[int, Callable[[dict[str, Any]], dict[str, Any]]] = {}


class SchemaTooNew(Exception):
    """Der Bestand stammt aus einer neueren Version von FinanzCheck."""

    def __init__(self, found: int, known: int) -> None:
        super().__init__(
            f"Die Daten haben die Schemaversion {found}, diese Version von FinanzCheck kennt nur bis {known}. "
            "Die Daten wurden nicht geladen und nichts wurde verändert. Bitte FinanzCheck aktualisieren "
            "(oder eine Sicherung zurückspielen)."
        )
        self.found = found
        self.known = known


class MigrationError(Exception):
    """Ein Migrationsschritt ist fehlgeschlagen; der Bestand blieb unverändert."""

    def __init__(self, step: int, cause: Exception) -> None:
        super().__init__(f"Migration von Schemaversion {step} auf {step + 1} fehlgeschlagen: {cause}")
        self.step = step
        self.cause = cause


def version_of(data: dict[str, Any]) -> int:
    """Schemaversion des Bestands; ohne gültigen Eintrag (alter Bestand) 1."""
    value = data.get(SCHEMA_KEY)
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        return 1
    return value


def needs_migration(data: dict[str, Any], migrations: dict[int, Callable] | None = None, target: int | None = None) -> bool:
    """Wahr, wenn beim Laden Schritte laufen müssen (nur dann wird vorher eine Sicherung angelegt)."""
    goal = SCHEMA_VERSION if target is None else target
    return version_of(data) < goal


def migrate(
    data: dict[str, Any],
    migrations: dict[int, Callable[[dict[str, Any]], dict[str, Any]]] | None = None,
    target: int | None = None,
) -> tuple[dict[str, Any], int]:
    """Hebt `data` auf die Zielversion. Gibt (neuer Bestand, Ausgangsversion) zurück; `data` selbst wird nie verändert.

    - ohne Schemaversion: gilt als 1, das Ergebnis trägt die Zielversion,
    - neuer als bekannt: `SchemaTooNew`,
    - ein Schritt fehlt oder schlägt fehl: `MigrationError`.
    """
    steps = MIGRATIONS if migrations is None else migrations
    goal = SCHEMA_VERSION if target is None else target
    start = version_of(data)
    if start > goal:
        raise SchemaTooNew(start, goal)
    work = copy.deepcopy(data)
    version = start
    while version < goal:
        step = steps.get(version)
        if step is None:
            raise MigrationError(version, KeyError(f"kein Migrationsschritt für Version {version}"))
        try:
            result = step(work)
        except Exception as err:  # noqa: BLE001 - jeder Fehler im Schritt bricht ab, das Original bleibt erhalten
            raise MigrationError(version, err) from err
        if not isinstance(result, dict):
            raise MigrationError(version, TypeError("Schritt hat keinen Datenbestand zurückgegeben"))
        work = result
        version += 1
        work[SCHEMA_KEY] = version
    work[SCHEMA_KEY] = goal
    return work, start
