"""Erzeugt künstliche Panel-Daten (erfundene Werte) für den Rauchtest der Oberfläche.

Aufruf:  python -X utf8 -I tests/panel_smoke/make_data.py <Ausgabe.json>
"""

import importlib.util
import json
import pathlib
import sys
import types
from datetime import date
from types import SimpleNamespace

base = pathlib.Path(__file__).resolve().parents[2] / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fcs")
pkg.__path__ = [str(base)]
sys.modules["fcs"] = pkg
for name in ("rhythm", "depot", "accounts", "bookings", "series", "snapshot", "paneldata"):
    spec = importlib.util.spec_from_file_location(f"fcs.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fcs.{name}"] = mod
    spec.loader.exec_module(mod)
pd, bk = sys.modules["fcs.paneldata"], sys.modules["fcs.bookings"]

categories = {
    "c_vers": {"name": "Versicherungen", "direction": "expense"},
    "c_food": {"name": "Lebensmittel", "direction": "expense"},
    "c_geh": {"name": "Gehalt", "direction": "income", "auto_actual": True},
    "c_sonst": {"name": "Sonstige Ausgaben", "direction": "expense"},
}
items = {
    "i_barm": {"name": "Barmenia Zahn", "category": "c_vers", "direction": "expense", "rhythm": {"every": 1}, "start": "2026-01", "due_day": 2,
               "extra": {"Vertragsnummer": "000000123P00"}, "amounts": [{"from": "2026-01", "amount": 41.37}]},
    "i_geh": {"name": "Gehalt Anna", "category": "c_geh", "direction": "income", "rhythm": {"every": 1}, "start": "2026-01", "due_day": 26,
              "extra": {}, "amounts": [{"from": "2026-01", "amount": 3200.0}]},
    "i_fit": {"name": "Fitness Muster", "category": "c_sonst", "direction": "expense", "rhythm": {"every": 1}, "start": "2026-01", "due_day": 5,
              "extra": {"contract_end": "15.09.2026"}, "amounts": [{"from": "2026-01", "amount": 30.0}]},
    "i_solar": {"name": "Solarvergütung", "category": "c_geh", "direction": "income", "rhythm": {"every": 1}, "start": "2026-01", "due_day": 1,
                "extra": {}, "amounts": [{"from": "2026-01", "amount": 65.0}]},
}
accounts = {"a1": {"name": "Kündigungsgeld", "number": "DE89 3704 0044 0532 0130 00", "owner": "Anna"}}
raw = [
    dict(date="2026-11-03", amount=-41.37, type="Basislastschrift", counterparty="Barmenia Krankenversicherung AG", purpose="Vertrag 000000123P00", iban=None, key="b1"),
    dict(date="2026-11-05", amount=-52.30, type="Kartenzahlung girocard", counterparty="ALDI SE U. CO. KG", purpose="Kartenzahlung", iban=None, key="b2"),
    dict(date="2026-11-07", amount=-2000.0, type="Dauerauftrag", counterparty="Anna Mustermann", purpose="Umbuchung", iban="DE89370400440532013000", key="b3"),
    dict(date="2026-11-09", amount=-17.80, type="Basislastschrift", counterparty="Unbekannt Handel AG", purpose="?", iban=None, key="b4"),
    dict(date="2026-11-26", amount=3200.0, type="Lohn/Gehalt", counterparty="Beispielfirma", purpose="Gehalt", iban=None, key="b5"),
]
plan = bk.plan_import({}, raw, items, accounts, {}, lambda n: next((k for k, c in categories.items() if bk.fold(c["name"]) == bk.fold(n)), "c_sonst"))
bookings = {f"bk{i}": rec for i, rec in enumerate(plan["add"])}
bookings["man1"] = {"source": "manual", "date": "2026-11-20", "valuta": "2026-11-20", "amount": -123.56, "type": "Manuell", "counterparty": "Einkaufen Edeka",
                    "purpose": "", "iban": None, "category": "c_food", "item": None, "kind": "normal", "account": None, "locked": True, "posted": False, "note": ""}
# Steuerjahr (T-115/T-116): Zuordnung eines Postens und einer Kategorie, Einzelmarkierung, Kandidat und Vorjahres-Zahlung ohne Buchung (erfundene Werte)
import importlib

ty = importlib.import_module("fcs.taxyear")
tax = {}
ty.set_link(tax, "de", "item", "i_barm", "health", 100)
ty.set_link(tax, "de", "category", "c_sonst", "work", 50)
bookings["man1"].update({"tax_type": "donation", "tax_note": "Beleg im Ordner Steuer 2026"})
bookings["old1"] = {"source": "manual", "date": "2025-05-05", "valuta": "2025-05-05", "amount": -20.0, "type": "Manuell", "counterparty": "Spendenverein Muster", "purpose": "Spende",
                    "iban": None, "category": "c_sonst", "item": None, "kind": "normal", "account": None, "locked": True, "posted": False, "note": "", "tax_type": "donation"}
bookings["cand1"] = {"source": "manual", "date": "2026-10-05", "valuta": "2026-10-05", "amount": -90.0, "type": "Manuell", "counterparty": "Steuerberatung Muster GmbH", "purpose": "Honorar",
                     "iban": None, "category": "c_food", "item": None, "kind": "normal", "account": None, "locked": True, "posted": False, "note": ""}
# Sammelabbuchung (T-142): zwei Verträge mit Summe = Umsatz, eine mit falscher Summe, ein Umsatz mit einzelner Vertragsnummer (alles erfunden)
_t = "Versicherer Muster AG 1.2345678.90 11/2026 319,69 3.9876543.21 11/2026 1.438,01 EREF: 20261101123456 MREF: 99887766554433 IBAN: DE02120300000000202051"
for _k, _amt, _txt in (("col1", -1757.70, _t), ("col2", -1700.00, _t), ("ctr1", -12.50, "Beitrag Vertragsnummer: 5.5555555.55 Dezember")):
    bookings[_k] = {"source": "bank", "date": "2026-11-12", "valuta": "2026-11-12", "amount": _amt, "type": "Basislastschrift", "counterparty": "Versicherer Muster AG", "purpose": _txt,
                    "iban": None, "key": _k, "category": "c_vers", "item": None, "kind": "normal", "account": None, "locked": False, "posted": False, "note": ""}
store = SimpleNamespace(
    categories=categories, items=items, actuals={}, depots={"d1": {"name": "Depot A", "owners": ["Anna"], "number": "123456789"}},
    positions={"p1": {"name": "Fonds X", "isin": "DE0000000001", "depot": "d1", "ud": "01"}}, prices={"p1": {"2026-11-27": 10.0}},
    transactions={"t1": {"position": "p1", "date": "2026-10-01", "side": "buy", "units": 10, "price": 9.0, "fees": 0, "status": "confirmed"}},
    plans={"pl1": {"kind": "buy", "position": "p1", "size": {"amount": 100.0}, "rhythm": {"every": 1}, "day": 1, "start": "2026-01-01", "price_mode": "close_same_day",
                   "archived": False, "overrides": {}}},
    accounts=accounts, balances={"a1": {"2026-10-01": 5000.0}}, bookings=bookings, settings={"tax": tax},
    rules={"r1": {"pattern": "aldi", "category": "c_food", "sign": "out", "archived": False},
           "r2": {"pattern": "paypal", "pattern_in": "counterparty", "and_pattern": "tierbedarf|futter", "and_in": "purpose", "not_pattern": "retoure", "not_in": "both", "category": "c_food", "sign": "out", "archived": False}}, pnl_start="2026-11-01",
)
json.dump(pd.build_data(store, "2026-11", date(2026, 11, 29)), open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)
print("Daten:", len(bookings), "Umsätze,", plan["stats"])
# Leere Installation (für den Willkommens-Rauchtest) neben der Hauptdatei: <Ausgabe>.empty.json
empty = SimpleNamespace(categories={}, items={}, actuals={}, depots={}, positions={}, prices={}, transactions={}, plans={}, accounts={},
                        balances={}, bookings={}, rules={}, settings={}, pnl_start="2026-11-29")
json.dump(pd.build_data(empty, "2026-11", date(2026, 11, 29)), open(sys.argv[1] + ".empty.json", "w", encoding="utf-8"), ensure_ascii=False)
# Auswertung des Steuerjahres für die Rauchtests (Antwort des Dienstes get_tax_report)
rep = ty.report(bookings, categories, items, accounts, tax, 2026, "de")
rep["setup"] = ty.setup(tax, categories, items, "de")
json.dump(rep, open(sys.argv[1] + ".tax.json", "w", encoding="utf-8"), ensure_ascii=False)
print("Steuerjahr:", rep["count"], "Buchungen,", len(rep["candidates"]), "Kandidaten,", len(rep["missing"]), "ohne Zahlung")
