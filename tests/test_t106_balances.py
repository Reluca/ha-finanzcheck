"""T-106: Kontostand aus dem Endsaldo des Auszugs setzen und mit Rückgängig zurücknehmen (erfundene Daten).

Start: python -X utf8 -I tests/test_t106_balances.py
"""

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
pkg = types.ModuleType("fci")
pkg.__path__ = [str(base)]
sys.modules["fci"] = pkg
for name in ("const", "migrations", "rhythm", "bookings", "store"):
    spec = importlib.util.spec_from_file_location(f"fci.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fci.{name}"] = mod
    spec.loader.exec_module(mod)
bk = sys.modules["fci.bookings"]
FinanzStore = sys.modules["fci.store"].FinanzStore


def new_store():
    s = FinanzStore(MagicMock())
    s._store = MagicMock()
    s.accounts = {"A": {"name": "Giro"}, "B": {"name": "Kredit", "liability": True}}
    return s


STAT = [{"datei": "jan.pdf", "bis": "2026-01-30", "endsaldo": 1000.0}, {"datei": "feb.pdf", "bis": "2026-02-27", "endsaldo": 800.5},
        {"datei": "kredit.pdf", "bis": "2026-02-27", "endsaldo": -5000.0}, {"datei": "x.pdf", "bis": "2026-02-27", "endsaldo": 5.0}]
FILES = [{"datei": "jan.pdf", "account": "A"}, {"datei": "feb.pdf", "account": "A"}, {"datei": "kredit.pdf", "account": "B"}, {"datei": "x.pdf", "account": None}]


class BalanceTests(unittest.TestCase):
    def test_plan_balances(self):
        s = new_store()
        s.balances = {"A": {"2026-02-27": 1.0}}
        p = bk.plan_balances(STAT, FILES, s.accounts, s.balances)
        self.assertEqual([(x["account"], x["date"], x["value"], x["prev"]) for x in p],
                         [("A", "2026-01-30", 1000.0, None), ("A", "2026-02-27", 800.5, 1.0), ("B", "2026-02-27", 5000.0, None)])

    def test_apply_and_undo(self):
        s = new_store()
        s.balances = {"A": {"2026-02-27": 1.0}}
        p = bk.plan_balances(STAT, FILES, s.accounts, s.balances)
        s.apply_import([], [], {}, [], "2026-12-03T10:00", None, None, None, p)
        self.assertEqual(s.balances["A"], {"2026-01-30": 1000.0, "2026-02-27": 800.5})
        self.assertEqual(s.balances["B"], {"2026-02-27": 5000.0})
        iid = s.import_log()[-1]["id"]
        self.assertEqual(s.undo_import(iid, True)["staende_zurueck"], 3)
        s.undo_import(iid, False)
        self.assertEqual(s.balances["A"], {"2026-02-27": 1.0})
        self.assertEqual(s.balances["B"], {})

    def test_changed_balance_is_not_reverted(self):
        s = new_store()
        p = bk.plan_balances(STAT, FILES, s.accounts, s.balances)
        s.apply_import([], [], {}, [], "2026-12-03T10:00", None, None, None, p)
        s.balances["A"]["2026-01-30"] = 42.0  # später von Hand geändert
        s.undo_import(s.import_log()[-1]["id"], False)
        self.assertEqual(s.balances["A"].get("2026-01-30"), 42.0)

    def test_changed_balances_t127(self):
        s = new_store()
        s.balances = {"A": {"2026-02-27": 800.5, "2026-01-30": 999.0}}
        p = bk.plan_balances(STAT, FILES, s.accounts, s.balances)
        ch = bk.changed_balances(p)  # A 30.1. weicht ab, A 27.2. ist gleich, B 27.2. neu
        self.assertEqual([(x["account"], x["date"]) for x in ch], [("A", "2026-01-30"), ("B", "2026-02-27")])
        s.apply_import([], [], {}, [], "2026-12-03T10:00", None, None, None, p)  # ohne neue Umsaetze: nur Staende
        again = bk.plan_balances(STAT, FILES, s.accounts, s.balances)
        self.assertEqual(bk.changed_balances(again), [])  # zweiter Durchlauf: nichts mehr zu setzen
        self.assertEqual(len(s.import_log()[-1]["balances"]), 3)
        self.assertEqual(s.import_log()[-1]["added"], 0)

    def test_without_flag_nothing_set(self):
        s = new_store()
        s.apply_import([], [], {}, [], "2026-12-03T10:00")
        self.assertEqual(s.balances, {})


if __name__ == "__main__":
    unittest.main()
