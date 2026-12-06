"""Tests Store-Teil von T-081 und T-075 (Konto je Import, Teilzahlungen, Tage-Rhythmus, Zinsen). Start: python -X utf8 -I tests/test_t075_t081.py"""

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
pkg = types.ModuleType("fct")
pkg.__path__ = [str(base)]
sys.modules["fct"] = pkg
for name in ("const", "migrations", "rhythm", "bookings", "accounts", "store"):
    spec = importlib.util.spec_from_file_location(f"fct.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fct.{name}"] = mod
    spec.loader.exec_module(mod)
bk = sys.modules["fct.bookings"]
rh = sys.modules["fct.rhythm"]
ac = sys.modules["fct.accounts"]
FinanzStore = sys.modules["fct.store"].FinanzStore
from datetime import date


def nb(key, day="2026-11-10", amount=-12.5, cp="Edeka", **kw):
    return {"key": key, "date": day, "valuta": day, "amount": amount, "counterparty": cp, "purpose": "Einkauf", "type": "Lastschrift", **kw}


def new_store():
    s = FinanzStore(MagicMock())
    s._store = MagicMock()
    s.accounts = {"giro": {"name": "Giro"}, "spar": {"name": "Spar"}}
    return s


def imp(s, new, now="2026-12-05T10:00"):
    p = bk.plan_import(s.bookings, new, {}, s.accounts, {}, lambda n: "c", s.deleted_bookings())
    s.apply_import(p["add"], p["remove"], p["stats"], p["skipped"], now, None, p["possible"], p["assign"])
    return p


class AccountImport(unittest.TestCase):
    def test_reimport_adds_account_and_undo_removes_it(self):
        s = new_store()
        imp(s, [nb("k1")])
        self.assertNotIn("own_account", list(s.bookings.values())[0])
        p = imp(s, [nb("k1", own_account="giro")])
        self.assertEqual(p["stats"]["konto_ergaenzt"], 1)
        self.assertEqual(len(s.bookings), 1)
        b = list(s.bookings.values())[0]
        self.assertEqual(b["own_account"], "giro")
        iid = s.import_log()[-1]["id"]
        self.assertEqual(s.undo_import(iid, True)["konto_zurueckgesetzt"], 1)
        s.undo_import(iid, False)
        self.assertNotIn("own_account", list(s.bookings.values())[0])
        self.assertEqual(len(s.bookings), 1)  # der Umsatz selbst bleibt

    def test_assign_and_default_account(self):
        s = new_store()
        imp(s, [nb("k1"), nb("k2", amount=-2.0)])
        self.assertEqual(s.assign_account("giro"), 2)
        self.assertEqual(s.assign_account("spar"), 0)  # schon mit Konto: unverändert
        self.assertEqual(s.assign_account("spar", only_unassigned=False), 2)
        iid = s.import_log()[-1]["id"]
        self.assertEqual(s.assign_account(None, import_id=iid), 2)
        self.assertTrue(all("own_account" not in b for b in s.bookings.values()))
        with self.assertRaises(KeyError):
            s.assign_account("nix")
        s.set_default_account("giro")
        self.assertEqual(s.settings["default_account"], "giro")
        s.set_default_account(None)
        self.assertNotIn("default_account", s.settings)
        with self.assertRaises(KeyError):
            s.set_default_account("nix")


class Partials(unittest.TestCase):
    def setUp(self):
        self.s = new_store()
        self.s.items = {"i1": {"name": "Miete", "amounts": [{"from": "2026-01", "amount": 100.0}], "rhythm": {"every": 1}, "direction": "expense", "category": "c"}}

    def test_add_sum_and_undo(self):
        s = self.s
        self.assertEqual(s.add_partial("i1", "2026-12", 40.0, "2026-12-02"), 40.0)
        self.assertEqual(s.add_partial("i1", "2026-12", 25.5), 65.5)
        self.assertEqual(s.actuals["i1|2026-12"], 65.5)
        self.assertEqual(len(s.partials("2026-12")["i1"]), 2)
        self.assertEqual(s.undo_partial("i1", "2026-12"), 40.0)
        self.assertIsNone(s.undo_partial("i1", "2026-12"))
        self.assertNotIn("i1|2026-12", s.actuals)
        with self.assertRaises(KeyError):
            s.undo_partial("i1", "2026-12")

    def test_manual_value_counts_as_first_part_and_set_actual_resets(self):
        s = self.s
        s.set_actual("i1", "2026-12", 30.0)
        self.assertEqual(s.add_partial("i1", "2026-12", 20.0), 50.0)
        self.assertEqual(s.undo_partial("i1", "2026-12"), 30.0)
        s.add_partial("i1", "2026-12", 5.0)
        s.set_actual("i1", "2026-12", 99.0)
        self.assertEqual(s.partials("2026-12"), {})
        self.assertEqual(s.actuals["i1|2026-12"], 99.0)

    def test_unknown_item(self):
        with self.assertRaises(KeyError):
            self.s.add_partial("nix", "2026-12", 1.0)


class DayRhythm(unittest.TestCase):
    R = {"days": 14, "first": "2026-01-02"}

    def test_dates_and_counts(self):
        self.assertEqual([d.isoformat() for d in rh.day_dates(self.R, "2026-01")], ["2026-01-02", "2026-01-16", "2026-01-30"])
        self.assertEqual(rh.occurrences(self.R, "2026-02"), 2)  # 13.02., 27.02.
        self.assertEqual(rh.occurrences(self.R, "2025-12"), 0)  # vor dem ersten Termin
        self.assertEqual(rh.occurrences({"days": 7, "first": "2026-12-01"}, "2026-12"), 5)
        self.assertEqual(rh.occurrences({"every": 3, "from": "2026-01"}, "2026-04"), 1)

    def test_year_has_26_dates(self):
        n = sum(rh.occurrences(self.R, f"2026-{m:02d}") for m in range(1, 13))
        self.assertEqual(n, 26)

    def test_planned_multiplies_and_first_date(self):
        item = {"rhythm": self.R, "amounts": [{"from": "2026-01", "amount": 10.0}], "direction": "expense"}
        self.assertEqual(rh.planned(item, "2026-01"), 30.0)
        self.assertEqual(rh.planned(item, "2026-02"), 20.0)
        self.assertEqual(rh.item_due_date(item, "2026-02"), date(2026, 2, 13))
        self.assertEqual(rh.item_due_date({"rhythm": {"every": 1}, "due_day": 15}, "2026-02"), date(2026, 2, 15))

    def test_invalid_step(self):
        with self.assertRaises(ValueError):
            rh.day_dates({"days": 10, "first": "2026-01-01"}, "2026-01")

    def test_month_summary_uses_all_dates(self):
        item = {"name": "X", "category": "c", "direction": "expense", "rhythm": self.R, "amounts": [{"from": "2026-01", "amount": 10.0}]}
        ms = rh.month_summary({"i": item}, {}, "2026-01")
        self.assertEqual(ms["totals"]["expense"]["plan"], 30.0)


class Interest(unittest.TestCase):
    def test_monthly_interest_then_rate(self):
        accs = {"a": {"name": "S", "interest": 12.0, "rate": 100.0, "rate_applied": "2026-09"}}
        r = ac.rate_updates(accs, {"a": {"2026-09-05": 1000.0}}, date(2026, 11, 5))
        self.assertEqual(r[0]["entries"], [("2026-10-01", 1110.0), ("2026-11-01", 1221.1)])  # 1000*1% + 100, dann 1110*1% + 100

    def test_interest_only_and_cap(self):
        accs = {"a": {"name": "S", "interest": 6.0, "rate_applied": "2026-10", "cap": 1006.0}}
        r = ac.rate_updates(accs, {"a": {"2026-10-05": 1000.0}}, date(2026, 12, 5))
        self.assertEqual(r[0]["entries"], [("2026-11-01", 1005.0), ("2026-12-01", 1006.0)])

    def test_no_interest_on_liability(self):
        accs = {"a": {"name": "K", "interest": 5.0, "liability": True, "rate_applied": "2026-10"}}
        self.assertEqual(ac.rate_updates(accs, {"a": {"2026-10-05": 500.0}}, date(2026, 12, 5)), [])


if __name__ == "__main__":
    unittest.main()
