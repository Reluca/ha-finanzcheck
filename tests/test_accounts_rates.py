"""Tests Sparrate, Verbindlichkeiten, Aufteilung nach Art (T-023). Start: python -X utf8 -I tests/test_accounts_rates.py"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc17")
pkg.__path__ = [str(base)]
sys.modules["fc17"] = pkg
spec = importlib.util.spec_from_file_location("fc17.accounts", base / "accounts.py")
ac = importlib.util.module_from_spec(spec)
sys.modules["fc17.accounts"] = ac
spec.loader.exec_module(ac)


class SummaryTests(unittest.TestCase):
    def test_liabilities_and_kinds(self):
        accs = {"a": {"name": "Giro", "kind": "Girokonto"}, "b": {"name": "Bar", "kind": "Bargeld"}, "c": {"name": "Kredit", "kind": "Darlehen", "liability": True}, "d": {"name": "X"}}
        bal = {"a": {"2026-12-01": 1000.0}, "b": {"2026-12-01": 50.0}, "c": {"2026-12-01": 300.0}, "d": {"2026-12-01": 10.0}}
        s = ac.summary(accs, bal)
        self.assertEqual((s["total"], s["assets"], s["liabilities"]), (760.0, 1060.0, 300.0))
        kinds = {k["kind"]: k["sum"] for k in s["by_kind"]}
        self.assertEqual(kinds, {"Girokonto": 1000.0, "Bargeld": 50.0, "Darlehen": -300.0, "Sonstige": 10.0})
        self.assertEqual(s["by_kind"][0]["kind"], "Girokonto")


class RateTests(unittest.TestCase):
    def test_first_time_only_marks(self):
        r = ac.rate_updates({"a": {"name": "B", "rate": 100.0}}, {"a": {"2026-11-05": 500.0}}, date(2026, 12, 5))
        self.assertEqual(r, [{"account": "a", "applied": "2026-12", "entries": []}])

    def test_monthly_catch_up_and_cap(self):
        accs = {"a": {"name": "B", "rate": 100.0, "cap": 650.0, "rate_applied": "2026-09"}}
        r = ac.rate_updates(accs, {"a": {"2026-09-05": 500.0}}, date(2026, 12, 5))
        self.assertEqual(r[0]["entries"], [("2026-10-01", 600.0), ("2026-11-01", 650.0)])  # Dezember: Höchstsaldo erreicht
        self.assertEqual(r[0]["applied"], "2026-12")

    def test_no_change_same_month_and_archived(self):
        accs = {"a": {"name": "B", "rate": 100.0, "rate_applied": "2026-12"}, "b": {"name": "C", "rate": 5.0, "archived": True, "rate_applied": "2026-01"}}
        self.assertEqual(ac.rate_updates(accs, {"a": {"2026-12-01": 1.0}}, date(2026, 12, 20)), [])

    def test_year_change_and_no_history(self):
        accs = {"a": {"name": "B", "rate": 50.0, "rate_applied": "2026-11"}}
        r = ac.rate_updates(accs, {}, date(2027, 2, 2))
        self.assertEqual(r[0]["entries"], [("2026-12-01", 50.0), ("2027-01-01", 100.0), ("2027-02-01", 150.0)])

    def test_above_cap_is_never_lowered(self):
        accs = {"a": {"name": "B", "rate": 100.0, "cap": 400.0, "rate_applied": "2026-11"}}
        r = ac.rate_updates(accs, {"a": {"2026-11-01": 500.0}}, date(2026, 12, 5))
        self.assertEqual(r[0]["entries"], [])


if __name__ == "__main__":
    unittest.main()
