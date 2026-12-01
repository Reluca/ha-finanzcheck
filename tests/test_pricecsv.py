"""Tests CSV-Kursimport. Start: python -X utf8 -I tests/test_pricecsv.py"""

import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fcp")
pkg.__path__ = [str(base)]
sys.modules["fcp"] = pkg
for name in ("csvimport", "pricecsv"):
    spec = importlib.util.spec_from_file_location(f"fcp.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fcp.{name}"] = mod
    spec.loader.exec_module(mod)
pc = sys.modules["fcp.pricecsv"]

KVG = """Fonds Beispiel Global;;
Preise vom 01.11.2026 bis 30.11.2026;;
;;
Datum;Rücknahmepreis;Ausgabepreis
30.11.2026;512,34;537,01
27.11.2026;503,10;528,25
26.11.2026;"1.001,5";1.051,58
25.11.2026;n/a;n/a
"""
YAHOO = """Date,Open,High,Low,Close,Adj Close,Volume
2026-11-25,87.0,88.5,86.9,88.1,88.1,1000
2026-11-26,88.1,89.0,87.5,88.75,88.75,900
2026-11-27,88.75,89.9,88.0,89.2345,89.2345,800
"""


class PriceCsvTest(unittest.TestCase):
    def test_parse_price(self):
        for text, want in (("88.1", 88.1), ("88,10", 88.1), ("1.234,5678", 1234.5678), ("1,234.56", 1234.56), ("88,10 EUR", 88.1),
                           ("€ 12,5", 12.5), ("1'234.5", 1234.5), ("0,000123", 0.000123)):
            self.assertEqual(pc.parse_price(text), want, text)
        for bad in ("", "n/a", "-5", "0", "abc", "12-", "1e5"):
            self.assertIsNone(pc.parse_price(bad), bad)

    def test_kvg_export_with_preamble_and_redemption_price(self):
        r = pc.parse(KVG)
        self.assertTrue(r["ok"], r["problems"])
        self.assertEqual(r["prices"], {"2026-11-30": 512.34, "2026-11-27": 503.1, "2026-11-26": 1001.5})
        self.assertEqual((r["first"], r["last"], r["count"], r["skipped"]), ("2026-11-26", "2026-11-30", 3, 1))
        self.assertEqual((r["date_col"], r["price_col"]), (0, 1))  # Rücknahmepreis, nicht Ausgabepreis
        self.assertEqual(r["headers"], ["Datum", "Rücknahmepreis", "Ausgabepreis"])

    def test_english_export_uses_close_and_keeps_decimals(self):
        r = pc.parse(YAHOO)
        self.assertTrue(r["ok"])
        self.assertEqual(r["prices"]["2026-11-27"], 89.2345)
        self.assertEqual((r["date_col"], r["price_col"]), (0, 4))

    def test_without_header(self):
        r = pc.parse("31.10.2026;12,34\n30.10.2026;12,30\n29.10.2026;12,01\n")
        self.assertTrue(r["ok"], r["problems"])
        self.assertEqual(r["prices"]["2026-10-30"], 12.3)
        self.assertEqual(r["headers"], ["Spalte 1", "Spalte 2"])

    def test_us_date_order_and_override(self):
        text = "Date,Low,Close\n11/27/2026,1,10.5\n11/26/2026,1,10.4\n"
        self.assertEqual(pc.parse(text, date_order="mdy")["prices"], {"2026-11-27": 10.5, "2026-11-26": 10.4})
        r = pc.parse(text, price_col=1, date_order="mdy")  # Nutzer wählt die Spalte "Low"
        self.assertEqual(set(r["prices"].values()), {1.0})

    def test_duplicate_days_last_wins(self):
        r = pc.parse("Datum;Kurs\n01.11.2026;10\n01.11.2026;11\n02.11.2026;12\n")
        self.assertEqual(r["prices"], {"2026-11-01": 11.0, "2026-11-02": 12.0})

    def test_rejects_garbage_and_empty(self):
        for text in ("", "   \n", "Name;Wert\nAnna;Ben\nCara;Dora\n", "foo\nbar\nbaz"):
            r = pc.parse(text)
            self.assertFalse(r["ok"], text)
            self.assertTrue(r["problems"])
            self.assertEqual(r["prices"], {})

    def test_too_many_unreadable_rows_is_rejected(self):
        rows = "\n".join(f"{i:02d}.01.2026;x" for i in range(1, 28)) + "\n01.02.2026;10\n"
        r = pc.parse("Datum;Kurs\n" + rows)
        self.assertFalse(r["ok"])

    def test_bom_is_ignored(self):
        self.assertTrue(pc.parse("\ufeff" + YAHOO)["ok"])


if __name__ == "__main__":
    unittest.main()
