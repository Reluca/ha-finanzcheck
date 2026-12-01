"""Tests der Einrichtungshilfe (Starterpaket, Demo-Daten, Checkliste) mit dem echten FinanzStore und Attrappen für Home Assistant.

Start: python -X utf8 -I tests/test_onboarding.py
"""

import copy
import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date
from unittest.mock import MagicMock

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"


class _Stub(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        value = MagicMock(name=f"{self.__name__}.{name}")
        setattr(self, name, value)
        return value


class _Finder:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in ("homeassistant", "voluptuous"):
            return importlib.util.spec_from_loader(name, self)
        return None

    def create_module(self, spec):
        m = _Stub(spec.name)
        m.__path__ = []
        return m

    def exec_module(self, module):
        pass


sys.meta_path.insert(0, _Finder())
pkg = types.ModuleType("fco")
pkg.__path__ = [str(base)]
sys.modules["fco"] = pkg
for name in ("const", "rhythm", "depot", "accounts", "bookings", "series", "snapshot", "onboarding", "paneldata", "store"):
    spec = importlib.util.spec_from_file_location(f"fco.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fco.{name}"] = mod
    spec.loader.exec_module(mod)
ob, bk, paneldata, FinanzStore = sys.modules["fco.onboarding"], sys.modules["fco.bookings"], sys.modules["fco.paneldata"], sys.modules["fco.store"].FinanzStore

TODAY = date(2026, 12, 1)


def new_store() -> "FinanzStore":
    s = FinanzStore(MagicMock())
    s.settings["pnl_start"] = TODAY.isoformat()  # wie ensure_default_pnl_start beim Start
    return s


class StarterTest(unittest.TestCase):
    def test_starter_pack_creates_all_once(self):
        s = new_store()
        self.assertTrue(ob.is_empty(s))
        r = ob.apply_starter(s)
        self.assertEqual(r["angelegt"], len(bk.CATEGORIES))
        self.assertEqual(len(s.categories), len(bk.CATEGORIES))
        r2 = ob.apply_starter(s)  # zweimal: nichts doppelt
        self.assertEqual(r2, {"angelegt": 0, "vorhanden": len(bk.CATEGORIES)})
        self.assertEqual(len(s.categories), len(bk.CATEGORIES))
        self.assertFalse(ob.is_empty(s))

    def test_starter_subset_and_unknown(self):
        s = new_store()
        self.assertEqual(ob.apply_starter(s, ["Gehalt", "Lebensmittel"])["angelegt"], 2)
        with self.assertRaises(ValueError):
            ob.apply_starter(s, ["Gibt es nicht"])
        self.assertEqual(len(s.categories), 2)

    def test_existing_category_is_reused(self):
        s = new_store()
        s.add_category(name="lebensmittel", direction="expense")
        r = ob.apply_starter(s, ["Lebensmittel"])
        self.assertEqual(r["angelegt"], 0)
        self.assertEqual(len(s.categories), 1)


class StatusTest(unittest.TestCase):
    def test_checklist_follows_data(self):
        s = new_store()
        st = ob.status(s)
        self.assertTrue(st["empty"])
        self.assertFalse(any(x["done"] for x in st["steps"]))
        ob.apply_starter(s, ["Gehalt"])
        s.add_account(name="Konto")
        done = {x["key"]: x["done"] for x in ob.status(s)["steps"]}
        self.assertTrue(done["categories"] and done["accounts"])
        self.assertFalse(done["items"] or done["bookings"] or done["depot"] or done["prices"])
        self.assertFalse(ob.status(s)["empty"])

    def test_dismiss(self):
        s = new_store()
        self.assertFalse(ob.status(s)["dismissed"])
        ob.dismiss(s)
        self.assertTrue(ob.status(s)["dismissed"])
        ob.dismiss(s, False)
        self.assertFalse(ob.status(s)["dismissed"])


class DemoTest(unittest.TestCase):
    def test_demo_loads_and_panel_data_builds(self):
        s = new_store()
        r = ob.apply_demo(s, TODAY)
        self.assertGreater(r["items"], 2)
        self.assertGreater(r["bookings"], 3)
        self.assertTrue(ob.demo_active(s))
        data = paneldata.build_data(s, "2026-12", TODAY)
        self.assertTrue(data["onboarding"]["demo"])
        self.assertFalse(data["onboarding"]["empty"])
        self.assertGreater(data["snapshot"]["net_worth"], 0)
        self.assertGreater(data["portfolio"]["totals"]["value"], 0)
        self.assertEqual(len(data["history"]["net_worth"]) > 10, True)
        for b in s.bookings.values():  # jede Demo-Buchung hat eine existierende Kategorie
            self.assertIn(b["category"], s.categories)

    def test_demo_remove_restores_exactly(self):
        s = new_store()
        before = copy.deepcopy(s._as_dict())
        ob.apply_demo(s, TODAY)
        self.assertNotEqual(s._as_dict(), before)
        ob.remove_demo(s)
        self.assertEqual(s._as_dict(), before)
        self.assertTrue(ob.is_empty(s))
        self.assertEqual(s.pnl_start, TODAY.isoformat())

    def test_demo_remove_keeps_own_data(self):
        s = new_store()
        ob.apply_demo(s, TODAY)
        own_cat = s.add_category(name="Eigene Kategorie", direction="expense")
        own_acc = s.add_account(name="Mein Konto")
        s.set_balance(own_acc, "2026-12-01", 123.0)
        ob.remove_demo(s)
        self.assertEqual(list(s.categories), [own_cat])
        self.assertEqual(list(s.accounts), [own_acc])
        self.assertEqual(s.balances, {own_acc: {"2026-12-01": 123.0}})
        self.assertFalse(s.items or s.bookings or s.positions or s.transactions or s.depots or s.prices or s.actuals)

    def test_demo_needs_empty_install(self):
        s = new_store()
        s.add_account(name="Echtes Konto")
        with self.assertRaises(ValueError):
            ob.apply_demo(s, TODAY)
        self.assertFalse(ob.demo_active(s))
        self.assertEqual(len(s.accounts), 1)

    def test_demo_twice_and_remove_without_demo(self):
        s = new_store()
        ob.apply_demo(s, TODAY)
        with self.assertRaises(ValueError):
            ob.apply_demo(s, TODAY)
        ob.remove_demo(s)
        with self.assertRaises(ValueError):
            ob.remove_demo(s)

    def test_demo_has_no_isin_so_no_internet_lookup(self):
        s = new_store()
        ob.apply_demo(s, TODAY)
        self.assertTrue(all(not p.get("isin") for p in s.positions.values()))

    def test_pnl_start_restored_when_none(self):
        s = FinanzStore(MagicMock())
        ob.apply_demo(s, TODAY)
        self.assertIsNotNone(s.pnl_start)
        ob.remove_demo(s)
        self.assertIsNone(s.pnl_start)


if __name__ == "__main__":
    unittest.main(verbosity=1)
