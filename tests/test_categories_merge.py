"""Tests Kategorien löschen und zusammenführen (T-093). Start: python -X utf8 -I tests/test_categories_merge.py"""

import importlib.util
import pathlib
import sys
import types
import unittest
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
pkg = types.ModuleType("fcm")
pkg.__path__ = [str(base)]
sys.modules["fcm"] = pkg
for name in ("const", "migrations", "rhythm", "bookings", "accounts", "store"):
    spec = importlib.util.spec_from_file_location(f"fcm.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fcm.{name}"] = mod
    spec.loader.exec_module(mod)
FinanzStore = sys.modules["fcm.store"].FinanzStore


def new_store():
    s = FinanzStore(MagicMock())
    s._store = MagicMock()
    s.categories = {"a": {"name": "Energie", "direction": "expense", "archived": False},
                    "b": {"name": "Strom", "direction": "expense", "archived": False, "budget": 50.0, "budget_carry": True, "budget_from": "2026-01"},
                    "c": {"name": "Gehalt", "direction": "income", "archived": False},
                    "d": {"name": "Leer", "direction": "expense", "archived": False},
                    "z": {"name": "Alt", "direction": "expense", "archived": True}}
    s.bookings = {"b1": {"category": "b", "amount": -10.0}, "b2": {"category": None, "splits": [{"id": "s1", "category": "b", "amount": -5.0}, {"id": "s2", "category": "a", "amount": -5.0}]},
                  "b3": {"category": "a", "amount": -3.0}}
    s.items = {"i1": {"category": "b", "name": "Abschlag"}}
    s.rules = {"r1": {"category": "b", "pattern": "stadtwerke"}}
    s.settings = {"import_log": [{"id": "x", "merged": {"m1": {"category": "b"}}}]}
    return s


class CategoryUsageDelete(unittest.TestCase):
    def test_usage_counts_splits_items_rules_budget(self):
        s = new_store()
        self.assertEqual(s.category_usage("b"), {"umsaetze": 2, "posten": 1, "regeln": 1, "budget": 1})
        self.assertEqual(s.category_usage("d"), {"umsaetze": 0, "posten": 0, "regeln": 0, "budget": 0})

    def test_delete_unused_only(self):
        s = new_store()
        s.delete_category("d")
        self.assertNotIn("d", s.categories)
        with self.assertRaises(ValueError) as cm:
            s.delete_category("b")
        self.assertIn("2 Umsätze", str(cm.exception))
        self.assertIn("b", s.categories)
        with self.assertRaises(KeyError):
            s.delete_category("nope")


class CategoryMerge(unittest.TestCase):
    def test_preview_changes_nothing(self):
        s = new_store()
        r = s.merge_categories("b", "a", dry_run=True)
        self.assertEqual((r["umsaetze"], r["posten"], r["regeln"], r["budget_uebernommen"]), (2, 1, 1, True))
        self.assertIn("b", s.categories)
        self.assertEqual(s.bookings["b1"]["category"], "b")

    def test_merge_moves_everything_and_budget(self):
        s = new_store()
        s.merge_categories("b", "a", dry_run=False)
        self.assertNotIn("b", s.categories)
        self.assertEqual(s.bookings["b1"]["category"], "a")
        self.assertEqual([p["category"] for p in s.bookings["b2"]["splits"]], ["a", "a"])
        self.assertEqual(s.items["i1"]["category"], "a")
        self.assertEqual(s.rules["r1"]["category"], "a")
        self.assertEqual(s.settings["import_log"][0]["merged"]["m1"]["category"], "a")
        self.assertEqual((s.categories["a"]["budget"], s.categories["a"]["budget_carry"], s.categories["a"]["budget_from"]), (50.0, True, "2026-01"))

    def test_target_budget_stays(self):
        s = new_store()
        s.categories["a"]["budget"] = 99.0
        r = s.merge_categories("b", "a", dry_run=False)
        self.assertFalse(r["budget_uebernommen"])
        self.assertEqual(s.categories["a"]["budget"], 99.0)

    def test_rejects_wrong_direction_same_archived_unknown(self):
        s = new_store()
        for src, dst in (("b", "c"), ("b", "b"), ("b", "z")):
            with self.assertRaises(ValueError):
                s.merge_categories(src, dst, dry_run=False)
        with self.assertRaises(KeyError):
            s.merge_categories("b", "nope", dry_run=False)
        self.assertIn("b", s.categories)


if __name__ == "__main__":
    unittest.main()
