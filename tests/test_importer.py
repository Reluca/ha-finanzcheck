"""Tests Import. Start: python -I tests/test_importer.py"""

import importlib.util
import pathlib
import sys
import types
import unittest
from types import SimpleNamespace

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc3")
pkg.__path__ = [str(base)]
sys.modules["fc3"] = pkg
for name in ("rhythm", "depot", "importer"):
    spec = importlib.util.spec_from_file_location(f"fc3.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc3.{name}"] = mod
    spec.loader.exec_module(mod)
imp, dep = sys.modules["fc3.importer"], sys.modules["fc3.depot"]

PLAN = {
    "opening_date": "2026-09-01",
    "depots": [{"name": "Anna Einzel", "number": "123456789", "owners": ["Anna"], "kind": "Einzeldepot"},
               {"name": "Gemeinschaft", "number": "987654321", "owners": ["Anna", "Ben"], "kind": "Gemeinschaftsdepot"}],
    "positions": [{"depot": "Anna Einzel", "ud": "02", "isin": "DE0000000003", "name": "Fonds Global", "group": None},
                  {"depot": "Gemeinschaft", "ud": "10", "isin": "LU0000000004", "name": "Fonds Opti", "group": None}],
    "transactions": [
        {"depot": "Anna Einzel", "ud": "02", "isin": "DE0000000003", "date": "2026-11-13", "side": "buy",
         "units": 0.5, "price": 505.0, "art": "Ertragsausschüttung", "tax": None},
        {"depot": "Anna Einzel", "ud": "02", "isin": "DE0000000003", "date": "2026-11-20", "side": "sell",
         "units": 1.0, "price": 500.0, "art": "Verkauf", "tax": 12.5},
    ],
    "opening": [{"depot": "Anna Einzel", "ud": "02", "isin": "DE0000000003", "units": 12.5, "cost": 6000.0,
                 "price": 480.0, "basis": "neutral"}],
    "konto_kandidaten": [{"depot": "Anna Einzel", "depot_number": "123456789", "ud": "03", "name": "Fonds Rente",
                          "value": 9000.0, "balance_date": "2026-11-26", "owners": ["Anna"]}],
}


def empty():
    return SimpleNamespace(depots={}, positions={}, transactions={}, accounts={}, balances={}, categories={}, items={})


class ImporterTests(unittest.TestCase):
    def test_import_and_idempotent(self):
        st = imp.DryStore(empty())
        first = imp.apply_plan(st, PLAN)
        self.assertEqual(first["depots_neu"], 2)
        self.assertEqual(first["positionen_neu"], 2)
        self.assertEqual(first["buchungen_neu"], 3)  # 2 Buchungen + 1 Anfangsbestand
        self.assertEqual((first["konten_neu"], first["staende_neu"]), (1, 1))
        second = imp.apply_plan(st, PLAN)
        self.assertNotIn("depots_neu", second)
        self.assertNotIn("buchungen_neu", second)
        self.assertEqual(second["buchungen_vorhanden"], 3)
        self.assertEqual(len(st.transactions), 3)
        self.assertEqual(len(st.balances[next(iter(st.accounts))]), 1)

    def test_dry_run_does_not_touch_original(self):
        orig = empty()
        imp.apply_plan(imp.DryStore(orig), PLAN)
        self.assertEqual((orig.depots, orig.transactions, orig.accounts), ({}, {}, {}))

    def test_result_fifo_and_owner(self):
        st = imp.DryStore(empty())
        imp.apply_plan(st, PLAN)
        pid = next(i for i, p in st.positions.items() if p["isin"] == "DE0000000003")
        prices = {pid: {"2026-11-26": 480.0}}
        out = dep.portfolio(st.positions, list(st.transactions.values()), prices, st.depots)
        row = out["positions"][0]
        self.assertAlmostEqual(row["units"], 12.5 + 0.5 - 1.0, places=3)
        self.assertIn("Anna", out["by_owner"])
        sell = next(t for t in st.transactions.values() if t["side"] == "sell")
        self.assertEqual(sell["tax"], 12.5)
        self.assertEqual(sell["status"], "confirmed")

    def test_unknown_depot_raises_before_writing_anything_in_dry_run(self):
        bad = dict(PLAN, positions=[{"depot": "Nope", "ud": "01", "isin": "X", "name": "x"}])
        with self.assertRaises(ValueError):
            imp.apply_plan(imp.DryStore(empty()), bad)


class ItemsAndFixTests(unittest.TestCase):
    ITEMS = dict(PLAN, categories=[{"name": "Versicherungen", "direction": "expense"}],
                 items=[{"name": "Haftpflicht", "category": "Versicherungen", "direction": "expense", "amount": 300.0,
                         "amount_from": "2026-01", "rhythm": {"months": [1]}, "due_day": 1,
                         "extra": {"Vertragsnummer": "X1"}}])

    def test_items_idempotent_and_due_day(self):
        st = imp.DryStore(empty())
        first = imp.apply_plan(st, self.ITEMS)
        self.assertEqual((first["kategorien_neu"], first["posten_neu"]), (1, 1))
        again = imp.apply_plan(st, self.ITEMS)
        self.assertEqual((again["kategorien_vorhanden"], again["posten_vorhanden"]), (1, 1))
        item = next(iter(st.items.values()))
        self.assertEqual(item["due_day"], 1)
        self.assertEqual(item["start"], "2026-01")

    def test_item_with_unknown_category_raises(self):
        bad = dict(self.ITEMS, categories=[])
        with self.assertRaises(ValueError):
            imp.apply_plan(imp.DryStore(empty()), bad)

    def test_opening_price_is_corrected_on_rerun(self):
        st = imp.DryStore(empty())
        imp.apply_plan(st, PLAN)
        fixed = dict(PLAN, opening=[dict(PLAN["opening"][0], price=481.0)])
        res = imp.apply_plan(st, fixed)
        self.assertEqual(res["anfangsbestaende_korrigiert"], 1)
        op = next(t for t in st.transactions.values() if t["slot"].startswith("import|opening"))
        self.assertEqual(op["price"], 481.0)
        self.assertEqual(len(st.transactions), 3)


if __name__ == "__main__":
    unittest.main()
