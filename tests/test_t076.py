"""Tests Vergleichswert, Umrechnung von Fremdwährungskursen, Watchlist (T-076). Start: python -X utf8 -I tests/test_t076.py"""

import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc21")
pkg.__path__ = [str(base)]
sys.modules["fc21"] = pkg
for name in ("rhythm", "depot", "prices"):
    spec = importlib.util.spec_from_file_location(f"fc21.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc21.{name}"] = mod
    spec.loader.exec_module(mod)
dp, pr = sys.modules["fc21.depot"], sys.modules["fc21.prices"]


class Convert(unittest.TestCase):
    def test_uses_fx_of_the_day_or_last_earlier(self):
        fx = {"2026-12-01": 0.90, "2026-12-02": 0.92, "2026-12-04": 0.94}
        out = pr.convert_series({"2026-12-01": 100.0, "2026-12-03": 100.0, "2026-12-04": 100.0}, fx)
        self.assertEqual(out, {"2026-12-01": 90.0, "2026-12-03": 92.0, "2026-12-04": 94.0})

    def test_before_first_fx_uses_first(self):
        self.assertEqual(pr.convert_series({"2026-11-30": 10.0}, {"2026-12-01": 0.5}), {"2026-11-30": 5.0})

    def test_without_fx_empty(self):
        self.assertEqual(pr.convert_series({"2026-12-01": 10.0}, {}), {})


class Benchmark(unittest.TestCase):
    H = {"2025-01-02": 100.0, "2025-06-30": 105.0, "2026-01-02": 110.0}

    def test_return_and_per_year(self):
        r = dp.benchmark(self.H, "2025-01-01", 8.0)
        self.assertEqual((r["von"], r["bis"], r["prozent"]), ("2025-01-02", "2026-01-02", 10.0))
        self.assertAlmostEqual(r["prozent_pa"], 10.0, delta=0.05)
        self.assertAlmostEqual(r["differenz_pa"], -2.0, delta=0.05)  # Depot 8 % p. a. gegen Vergleich 10 %

    def test_start_is_first_price_on_or_after(self):
        r = dp.benchmark(self.H, "2025-03-01", None)
        self.assertEqual((r["von"], r["start_kurs"]), ("2025-06-30", 105.0))
        self.assertIsNone(r["differenz_pa"])

    def test_short_period_no_per_year(self):
        r = dp.benchmark({"2026-12-01": 100.0, "2026-12-10": 101.0}, None, 5.0)
        self.assertEqual(r["prozent"], 1.0)
        self.assertIsNone(r["prozent_pa"])

    def test_no_data(self):
        self.assertIsNone(dp.benchmark({}, "2025-01-01", 1.0)["prozent"])
        self.assertIsNone(dp.benchmark({"2026-12-01": 5.0}, "2026-12-01", 1.0)["prozent"])  # nur ein Kurs


class Watchlist(unittest.TestCase):
    def test_watch_position_in_rows_without_value_and_alerts_work(self):
        pos = {"w": {"name": "Welt-ETF", "watch": True, "currency": "USD", "alert_high": 100.0}, "p": {"name": "Aktie"}}
        prices = {"w": {"2026-12-01": 101.0}, "p": {"2026-12-01": 10.0}}
        pf = dp.portfolio(pos, [{"position": "p", "date": "2026-01-01", "units": 2.0, "price": 8.0, "side": "buy", "fees": 0.0}], prices, {})
        rows = {r["id"]: r for r in pf["positions"]}
        self.assertTrue(rows["w"]["watch"])
        self.assertEqual((rows["w"]["currency"], rows["w"]["units"]), ("USD", 0))
        self.assertEqual(sum(r["value"] or 0 for r in pf["positions"]), 20.0)  # die Watchlist-Position zählt nicht zum Wert
        self.assertEqual([a["id"] for a in dp.price_alerts(pf["positions"])], ["w"])


if __name__ == "__main__":
    unittest.main()
