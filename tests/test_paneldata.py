"""Test Panel-Datenaufbereitung. Start: python -I tests/test_paneldata.py"""

import importlib.util
import json
import pathlib
import sys
import types
import unittest
from datetime import date
from types import SimpleNamespace

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc5")
pkg.__path__ = [str(base)]
sys.modules["fc5"] = pkg
for name in ("rhythm", "depot", "accounts", "series", "snapshot", "paneldata"):
    spec = importlib.util.spec_from_file_location(f"fc5.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc5.{name}"] = mod
    spec.loader.exec_module(mod)
pd = sys.modules["fc5.paneldata"]


def store():
    return SimpleNamespace(
        categories={"c": {"name": "Haus", "direction": "expense"}},
        items={"i": {"name": "Strom", "category": "c", "direction": "expense", "rhythm": {"every": 1},
                     "amounts": [{"from": "2026-01", "amount": 156.0}], "start": "2026-01", "due_day": 1}},
        actuals={"i|2026-11": 150.0, "i|2026-10": 140.0},
        depots={"d": {"name": "D", "owners": ["Anna"], "number": "12345678"}},
        positions={"p": {"name": "P", "isin": "X", "depot": "d", "ud": "01"}},
        prices={"p": {"2026-11-27": 11.0, "2026-11-20": 10.0}},
        transactions={"t": {"position": "p", "date": "2026-11-01", "side": "buy", "units": 10, "price": 9,
                            "fees": 0, "status": "confirmed"}},
        plans={},
        accounts={"a": {"name": "Spar", "number": "DE001234"}},
        balances={"a": {"2026-11-01": 1000.0}},
    )


class PanelDataTests(unittest.TestCase):
    def test_build_data(self):
        out = pd.build_data(store(), "2026-11", date(2026, 11, 29))
        self.assertEqual(out["actuals"], {"i": 150.0})
        self.assertEqual(out["month_summary"]["totals"]["expense"], {"plan": 156.0, "actual": 150.0})
        self.assertEqual(out["last_prices"]["p"], {"date": "2026-11-27", "price": 11.0})
        self.assertEqual(out["portfolio"]["totals"]["value"], 110.0)
        self.assertEqual(out["snapshot"]["net_worth"], 1110.0)
        self.assertEqual(out["snapshot"]["price_date"], "2026-11-27")
        self.assertEqual(out["accounts"]["a"]["number"], "DE001234")  # Admin sieht die volle Nummer
        self.assertEqual(out["account_summary"]["accounts"][0]["number"], "••••1234")
        self.assertEqual(out["history"]["net_worth"][-1], ["2026-11-29", 1110.0])

    def test_json_serializable(self):
        json.dumps(pd.build_data(store(), "2026-11", date(2026, 11, 29)))

    def test_empty_store(self):
        empty = SimpleNamespace(categories={}, items={}, actuals={}, depots={}, positions={}, prices={},
                                transactions={}, plans={}, accounts={}, balances={})
        out = pd.build_data(empty, "2026-11", date(2026, 11, 29))
        self.assertEqual(out["history"], {})
        self.assertIsNone(out["snapshot"]["price_date"])
        json.dumps(out)


    def test_price_health_in_panel_data(self):
        st = store()
        ok = pd.build_data(st, "2026-11", date(2026, 11, 29))["price_health"]
        self.assertEqual((ok["missing"], ok["stale"], ok["last_run"]), ([], [], None))
        late = pd.build_data(st, "2026-12", date(2026, 12, 10))["price_health"]  # Kurs vom 27.11. ist 13 Tage alt
        self.assertEqual([x["name"] for x in late["stale"]], ["P"])
        st.prices = {}
        st.price_status = {"time": "2026-12-10T10:00", "failed": {"p": "none"}}
        gone = pd.build_data(st, "2026-12", date(2026, 12, 10))
        self.assertEqual([x["name"] for x in gone["price_health"]["missing"]], ["P"])
        self.assertEqual(gone["price_health"]["last_run"]["failed"], {"p": "none"})
        json.dumps(gone)


if __name__ == "__main__":
    unittest.main()
