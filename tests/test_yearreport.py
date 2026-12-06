"""Tests Jahresanalyse und Steuer-Export (T-039). Start: python -X utf8 -I tests/test_yearreport.py"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc16")
pkg.__path__ = [str(base)]
sys.modules["fc16"] = pkg
for name in ("rhythm", "bookings", "yearreport"):
    spec = importlib.util.spec_from_file_location(f"fc16.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc16.{name}"] = mod
    spec.loader.exec_module(mod)
yr = sys.modules["fc16.yearreport"]
CATS = {"c1": {"name": "Wohnen"}, "c2": {"name": "Gehalt"}, "c3": {"name": "Spenden"}}


def bks(*rows):
    return {f"b{i}": {"kind": "bank", "item": None, "category": None, **r} for i, r in enumerate(rows)}


class AnalysisTests(unittest.TestCase):
    def data(self):
        return bks({"date": "2026-01-03", "amount": -800.0, "item": "i1", "category": "c1"}, {"date": "2026-01-10", "amount": -200.0, "category": "c3", "tax_relevant": True},
                   {"date": "2026-01-25", "amount": 2000.0, "category": "c2"}, {"date": "2026-02-03", "amount": -800.0, "item": "i1", "category": "c1"},
                   {"date": "2026-02-04", "amount": -500.0, "kind": "transfer"}, {"date": "2025-12-30", "amount": -1.0})

    def test_totals_and_shares(self):
        a = yr.analysis(self.data(), CATS, 2026, date(2027, 1, 15))
        self.assertEqual((a["income"], a["expense"], a["balance"], a["fixed"], a["variable"]), (2000.0, 1800.0, 200.0, 1600.0, 200.0))
        self.assertEqual(a["fixed_share"], 88.9)
        self.assertEqual(a["months"][0]["balance"], 2000.0 - 1000.0)
        self.assertEqual(a["categories"][0], {"category": "c1", "name": "Wohnen", "amount": 1600.0})
        self.assertEqual(a["tax"], {"count": 1, "expense": 200.0, "income": 0.0})
        self.assertTrue(a["complete"])
        self.assertEqual(a["projection"]["expense"], 1800.0)  # abgeschlossenes Jahr = tatsächlich

    def test_projection_current_year(self):
        a = yr.analysis(self.data(), CATS, 2026, date(2026, 2, 28))
        self.assertAlmostEqual(a["projection"]["expense"], 1800.0 / (2 / 12), places=2)
        self.assertIsNone(yr.analysis(self.data(), CATS, 2026, date(2026, 1, 5))["projection"])  # zu früh im Jahr
        self.assertIsNone(yr.analysis(self.data(), CATS, 2027, date(2026, 12, 1))["projection"])

    def test_split_counts_per_part(self):
        d = bks({"date": "2026-03-01", "amount": -100.0, "splits": [{"id": "s1", "amount": -60.0, "category": "c1"}, {"id": "s2", "amount": -40.0, "category": "c3"}]})
        a = yr.analysis(d, CATS, 2026, date(2027, 1, 1))
        self.assertEqual({c["category"]: c["amount"] for c in a["categories"]}, {"c1": 60.0, "c3": 40.0})

    def test_empty(self):
        a = yr.analysis({}, CATS, 2026, date(2027, 1, 1))
        self.assertIsNone(a["fixed_share"])
        self.assertEqual(a["expense"], 0.0)


class TaxCsvTests(unittest.TestCase):
    def test_csv(self):
        d = bks({"date": "2026-01-10", "amount": -200.0, "category": "c3", "counterparty": "Verein", "purpose": "Spende", "tax_relevant": True},
                {"date": "2026-01-11", "amount": -5.0, "category": "c1"}, {"date": "2025-05-01", "amount": -9.0, "tax_relevant": True},
                {"date": "2026-03-01", "amount": -100.0, "tax_relevant": True, "splits": [{"id": "s1", "amount": -60.0, "category": "c1"}, {"id": "s2", "amount": -40.0, "category": "c3"}]})
        lines = yr.tax_csv(d, CATS, {}, 2026).strip().split("\r\n")
        self.assertEqual(lines[0], "date;counterparty;purpose;amount;category;item;note")
        self.assertEqual(len(lines), 4)  # Kopf + 1 + 2 Teile
        self.assertEqual(lines[1], "2026-01-10;Verein;Spende;-200.00;Spenden;;")
        self.assertFalse(any("2025" in l for l in lines))


if __name__ == "__main__":
    unittest.main()
