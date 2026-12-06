"""Tests Kalender, Prognose, Ausreißer (T-019, T-022). Start: python -X utf8 -I tests/test_outlook.py"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc15")
pkg.__path__ = [str(base)]
sys.modules["fc15"] = pkg
for name in ("rhythm", "bookings", "outlook"):
    spec = importlib.util.spec_from_file_location(f"fc15.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc15.{name}"] = mod
    spec.loader.exec_module(mod)
ol, bk = sys.modules["fc15.outlook"], sys.modules["fc15.bookings"]

CATS = {"c1": {"name": "Wohnen", "direction": "expense"}, "c2": {"name": "Gehalt", "direction": "income"}, "c3": {"name": "Lebensmittel", "direction": "expense"}}
ITEMS = {"i1": {"name": "Miete", "category": "c1", "rhythm": {"every": 1}, "amounts": [{"from": "2026-01", "amount": 800.0}], "due_day": 3},
         "i2": {"name": "Lohn", "category": "c2", "rhythm": {"every": 1}, "amounts": [{"from": "2026-01", "amount": 2000.0}], "due_day": 25},
         "i3": {"name": "Versicherung", "category": "c1", "rhythm": {"every": 12, "from": "2026-03"}, "amounts": [{"from": "2026-01", "amount": 300.0}], "due_day": 10}}


def bks(*rows):
    return {f"b{i}": {"kind": "bank", "source": "bank", "item": None, **r} for i, r in enumerate(rows)}


class CalendarTests(unittest.TestCase):
    def test_states(self):
        b = bks({"date": "2026-12-03", "amount": -800.0, "item": "i1"})
        c = ol.calendar_month(ITEMS, CATS, b, "2026-12", date(2026, 12, 10))
        self.assertEqual([(r["name"], r["state"]) for r in c["rows"]], [("Miete", "paid"), ("Lohn", "open")])  # Versicherung nur im März
        self.assertEqual((c["expense_total"], c["expense_open"], c["income_total"], c["income_open"]), (800.0, 0.0, 2000.0, 2000.0))
        c = ol.calendar_month(ITEMS, CATS, {}, "2026-12", date(2026, 12, 10))
        self.assertEqual(c["rows"][0]["state"], "overdue")
        self.assertEqual(c["expense_open"], 800.0)

    def test_yearly_month_and_archived(self):
        names = [r["name"] for r in ol.calendar_month(ITEMS, CATS, {}, "2027-03", date(2026, 12, 1))["rows"]]
        self.assertEqual(names, ["Miete", "Versicherung", "Lohn"])
        arch = {**ITEMS, "i1": {**ITEMS["i1"], "archived": True}}
        self.assertNotIn("Miete", [r["name"] for r in ol.calendar_month(arch, CATS, {}, "2026-12", date(2026, 12, 1))["rows"]])


class ForecastTests(unittest.TestCase):
    def test_current_month(self):
        b = bks({"date": "2026-12-03", "amount": -800.0, "item": "i1"}, {"date": "2026-12-05", "amount": -50.0}, {"date": "2026-12-10", "amount": -50.0})
        f = ol.forecast(ITEMS, CATS, b, "2026-12", date(2026, 12, 10))
        self.assertEqual(f["kind"], "forecast")
        self.assertEqual(f["booked"], 900.0)
        self.assertEqual(f["open_fixed"], 0.0)
        self.assertEqual(f["variable_rest"], 100.0 / 10 * 21)  # 10 Euro pro Tag, 21 Resttage
        self.assertEqual(f["forecast"], 900.0 + 210.0)

    def test_past_and_future(self):
        b = bks({"date": "2026-11-03", "amount": -800.0, "item": "i1"}, {"date": "2026-11-04", "amount": 20.0})
        self.assertEqual(ol.forecast(ITEMS, CATS, b, "2026-11", date(2026, 12, 10)), {"month": "2026-11", "kind": "actual", "booked": 800.0, "open_fixed": 0.0, "variable_rest": 0.0, "forecast": 800.0})
        self.assertEqual(ol.forecast(ITEMS, CATS, {}, "2027-01", date(2026, 12, 10))["forecast"], 800.0)


class OutlierTests(unittest.TestCase):
    def spend(self, **m):
        return {bk.category_slug("Lebensmittel"): {"name": "Lebensmittel", "months": {k.replace("_", "-"): v for k, v in m.items()}}}

    def test_flagged(self):
        sp = self.spend(**{"2026_06": 300.0, "2026_07": 310.0, "2026_08": 290.0, "2026_09": 305.0, "2026_10": 295.0, "2026_11": 300.0, "2026_12": 520.0})
        r = ol.outliers(CATS, sp, "2026-12")
        self.assertEqual([x["name"] for x in r], ["Lebensmittel"])
        self.assertEqual(r[0]["usual"], 300.0)

    def test_not_flagged(self):
        sp = self.spend(**{"2026_06": 300.0, "2026_07": 310.0, "2026_08": 290.0, "2026_09": 305.0, "2026_12": 330.0})
        self.assertEqual(ol.outliers(CATS, sp, "2026-12"), [])  # normal
        few = self.spend(**{"2026_10": 300.0, "2026_11": 300.0, "2026_12": 900.0})
        self.assertEqual(ol.outliers(CATS, few, "2026-12"), [])  # zu wenig Historie
        small = self.spend(**{"2026_06": 5.0, "2026_07": 5.0, "2026_08": 5.0, "2026_09": 5.0, "2026_12": 12.0})
        self.assertEqual(ol.outliers(CATS, small, "2026-12"), [])  # unter 10 Euro Unterschied


if __name__ == "__main__":
    unittest.main()
