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
store = SimpleNamespace(
    categories=categories, items=items, actuals={}, depots={"d1": {"name": "Depot A", "owners": ["Anna"], "number": "123456789"}},
    positions={"p1": {"name": "Fonds X", "isin": "DE0000000001", "depot": "d1", "ud": "01"}}, prices={"p1": {"2026-11-27": 10.0}},
    transactions={"t1": {"position": "p1", "date": "2026-10-01", "side": "buy", "units": 10, "price": 9.0, "fees": 0, "status": "confirmed"}},
    plans={"pl1": {"kind": "buy", "position": "p1", "size": {"amount": 100.0}, "rhythm": {"every": 1}, "day": 1, "start": "2026-01-01", "price_mode": "close_same_day",
                   "archived": False, "overrides": {}}},
    accounts=accounts, balances={"a1": {"2026-10-01": 5000.0}}, bookings=bookings,
    rules={"r1": {"pattern": "aldi", "category": "c_food", "sign": "out", "archived": False}}, pnl_start="2026-11-01",
)
json.dump(pd.build_data(store, "2026-11", date(2026, 11, 29)), open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)
print("Daten:", len(bookings), "Umsätze,", plan["stats"])
# Leere Installation (für den Willkommens-Rauchtest) neben der Hauptdatei: <Ausgabe>.empty.json
empty = SimpleNamespace(categories={}, items={}, actuals={}, depots={}, positions={}, prices={}, transactions={}, plans={}, accounts={},
                        balances={}, bookings={}, rules={}, settings={}, pnl_start="2026-11-29")
json.dump(pd.build_data(empty, "2026-11", date(2026, 11, 29)), open(sys.argv[1] + ".empty.json", "w", encoding="utf-8"), ensure_ascii=False)
