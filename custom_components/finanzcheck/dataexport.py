"""Vollständiger Datenexport in offenen Formaten (Aufgabe T-016).

Reine Logik ohne Home Assistant: aus dem Datenbestand (Wörterbuch wie in `Store._as_dict`) wird ein ZIP gebaut mit
- `finanzcheck.json`: alles, maschinenlesbar, mit Formatkennung und Version,
- `csv/<tabelle>.csv`: je Tabelle eine CSV-Datei (Semikolon, UTF-8 mit BOM, Dezimalpunkt) für Tabellenkalkulationen,
- `LIESMICH.txt`: Beschreibung der Dateien.
Nicht enthalten: die Langzeitstatistik im Recorder und der Alpha-Vantage-Schlüssel (liegt in der HA-Konfiguration).
"""

from __future__ import annotations

import csv
import io
import json
import zipfile
from typing import Any

try:
    from . import contracts
except ImportError:  # eigenständig geladen (Tests ohne Paket): dann entfällt nur die abgeleitete Spalte der Umsatztabelle
    contracts = None  # type: ignore[assignment]

FORMAT = "finanzcheck-export"
FORMAT_VERSION = 1

# Sammlungen der Form {id: {Felder}} -> eine Zeile je Eintrag, Spalte "id" zuerst
OBJECT_TABLES = (
    "categories",
    "items",
    "accounts",
    "depots",
    "positions",
    "transactions",
    "plans",
    "bookings",
    "rules",
    "amazon",
)

README = """FinanzCheck – Datenexport

Dieser Export enthält alle Daten, die FinanzCheck in /config/.storage/finanzcheck.data speichert.

finanzcheck.json   Alles in einer Datei (Format "{fmt}", Version {ver}); Schlüssel wie im Speicher von FinanzCheck.
csv/*.csv          Je Tabelle eine Datei: Trennzeichen Semikolon, UTF-8 mit BOM, Dezimalpunkt, Datum als JJJJ-MM-TT.
                   Verschachtelte Werte (Listen, Objekte) stehen als JSON in der Zelle.

Tabellen:
  categories, items, accounts, depots, positions, transactions, plans, bookings, rules, amazon
                   eine Zeile je Eintrag, Spalte "id" ist die interne Kennung; andere Tabellen verweisen darauf
  actuals          Ist-Beträge je Posten und Monat (item, month, amount)
  prices           Kurse je Position und Tag (position, date, price)
  balances         Kontostände je Konto und Tag (account, date, balance)
  buchungsteile    Teile aufgeteilter Umsätze (booking = Kennung des Umsatzes, id, amount, category, note, item = Fixposten, contract = Vertragsnummer)
  bookings         zusätzlich die abgeleitete Spalte contract_numbers (erkannte Vertragsnummern des Umsatzes, mit "; " getrennt; nicht gespeichert)
  ausschuettungen  Ausschüttungen/Dividenden je Position (position, id, date, amount = netto, tax = nur Info, note)
  steuerarten      Steuerarten des Steuerjahres (id, name, order); Steuerfelder der Umsätze stehen in der Tabelle bookings (tax_type, tax_off, tax_share, tax_note)
  steuerzuordnungen  Zuordnung von Posten oder Kategorien zu Steuerarten (kind = item/category, target = Kennung, type, share = Anteil absetzbar in %)

Nicht enthalten: Langzeitstatistik (Home-Assistant-Datenbank) und der Alpha-Vantage-Schlüssel (HA-Konfiguration).
Die Dateien sind NICHT verschlüsselt. Bewahre sie sicher auf (siehe docs/DATENSCHUTZ.md).

Exportiert am {when} mit FinanzCheck {app}.
"""


def _cell(value: Any) -> Any:
    """Zellenwert: Zahlen, Text und Wahrheitswerte bleiben, Listen und Objekte werden zu JSON, None zu leer."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return value


def _object_table(rows: dict[str, Any]) -> tuple[list[str], list[list[Any]]]:
    fields: list[str] = []
    for row in rows.values():
        if isinstance(row, dict):
            for key in row:
                if key != "id" and key not in fields:
                    fields.append(key)
    header = ["id", *fields]
    body = [[rid, *[_cell(row.get(f)) for f in fields]] if isinstance(row, dict) else [rid] for rid, row in rows.items()]
    return header, body


def build_tables(data: dict[str, Any]) -> dict[str, tuple[list[str], list[list[Any]]]]:
    """Alle Tabellen als {Name: (Spaltenköpfe, Zeilen)}, sortiert nach Kennung bzw. Datum."""
    tables: dict[str, tuple[list[str], list[list[Any]]]] = {}
    for name in OBJECT_TABLES:
        header, body = _object_table(data.get(name) or {})
        if name == "bookings" and contracts is not None:  # abgeleitet (T-142): erkannte Vertragsnummern je Umsatz
            items, rows = data.get("items") or {}, data.get("bookings") or {}
            header = [*header, "contract_numbers"]
            body = [[*row, "; ".join(contracts.numbers(rows[row[0]], items)) if isinstance(rows.get(row[0]), dict) else ""] for row in body]
        tables[name] = (header, sorted(body, key=lambda r: str(r[0])))
    actuals = []
    for key, amount in (data.get("actuals") or {}).items():
        item, _, month = str(key).partition("|")
        actuals.append([item, month, amount])
    tables["actuals"] = (["item", "month", "amount"], sorted(actuals, key=lambda r: (r[0], r[1])))
    for name, head, col in (("prices", ["position", "date", "price"], "prices"), ("balances", ["account", "date", "balance"], "balances")):
        rows = [[owner, day, value] for owner, series in (data.get(col) or {}).items() for day, value in (series or {}).items()]
        tables[name] = (head, sorted(rows, key=lambda r: (str(r[0]), str(r[1]))))
    parts = [[bid, p.get("id", ""), p.get("amount", ""), p.get("category") or "", p.get("note", ""), p.get("item") or "", p.get("contract") or ""]
             for bid, b in (data.get("bookings") or {}).items() if isinstance(b, dict) for p in (b.get("splits") or []) if isinstance(p, dict)]
    tables["buchungsteile"] = (["booking", "id", "amount", "category", "note", "item", "contract"], sorted(parts, key=lambda r: (str(r[0]), str(r[1]))))
    dist = [[pid, d.get("id", ""), d.get("date", ""), d.get("amount", ""), d.get("tax", ""), d.get("note", "")]
            for pid, p in (data.get("positions") or {}).items() if isinstance(p, dict) for d in (p.get("distributions") or []) if isinstance(d, dict)]
    tables["ausschuettungen"] = (["position", "id", "date", "amount", "tax", "note"], sorted(dist, key=lambda r: (str(r[0]), str(r[2]), str(r[1]))))
    tax = (data.get("settings") or {}).get("tax") or {}
    types = tax.get("types") if isinstance(tax.get("types"), dict) else {}
    tables["steuerarten"] = (["id", "name", "order"], sorted([[k, v.get("name", ""), v.get("order", "")] for k, v in types.items() if isinstance(v, dict)], key=lambda r: str(r[0])))
    links = tax.get("links") if isinstance(tax.get("links"), dict) else {}
    tables["steuerzuordnungen"] = (["kind", "target", "type", "share"], sorted([[*str(k).partition(":")[::2], v.get("type", ""), v.get("share", 100.0)]
                                                                               for k, v in links.items() if isinstance(v, dict)], key=lambda r: (str(r[0]), str(r[1]))))
    return tables


def _csv_bytes(header: list[str], rows: list[list[Any]]) -> bytes:
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, delimiter=";", quoting=csv.QUOTE_MINIMAL, lineterminator="\r\n")
    writer.writerow(header)
    writer.writerows(rows)
    return b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")


def build_zip(data: dict[str, Any], when: str, app_version: str) -> bytes:
    """ZIP-Inhalt (Bytes) für den Datenbestand `data`; `when` ist ein ISO-Zeitstempel."""
    document = {"format": FORMAT, "version": FORMAT_VERSION, "exported": when, "app_version": app_version,
                "schema_version": data.get("schema_version"), "data": data}
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("LIESMICH.txt", README.format(fmt=FORMAT, ver=FORMAT_VERSION, when=when, app=app_version).encode("utf-8"))
        zf.writestr("finanzcheck.json", json.dumps(document, ensure_ascii=False, indent=1, sort_keys=True).encode("utf-8"))
        for name, (header, rows) in build_tables(data).items():
            zf.writestr(f"csv/{name}.csv", _csv_bytes(header, rows))
    return out.getvalue()


def file_name(day: str) -> str:
    return f"finanzcheck_export_{day}.zip"
