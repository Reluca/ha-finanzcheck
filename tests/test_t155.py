"""T-155: Statistik-Reihe der kumulierten Ausschüttungen. Start: python -I tests/test_t155.py"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc5")
pkg.__path__ = [str(base)]
sys.modules["fc5"] = pkg
for name in ("rhythm", "depot", "series"):
    spec = importlib.util.spec_from_file_location(f"fc5.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc5.{name}"] = mod
    spec.loader.exec_module(mod)
series = sys.modules["fc5.series"]


class DistributionSeriesTests(unittest.TestCase):
    def run_series(self, positions):
        return series.compute_daily(
            accounts={}, balances={}, positions=positions,
            transactions={"t": {"position": "p", "date": "2026-11-01", "side": "buy", "units": 10, "price": 5, "fees": 0}},
            prices={"p": {"2026-11-01": 5.0}}, last=date(2026, 11, 5), depots={}, pnl_start=None)

    def test_cumulative_distributions(self):
        pos = {"p": {"name": "P", "distributions": [{"date": "2026-11-03", "amount": 10.0}, {"date": "2026-11-05", "amount": 15.0}]}}
        got = dict(self.run_series(pos)["portfolio_distributions"])
        self.assertEqual(got[date(2026, 11, 2)], 0.0)
        self.assertEqual(got[date(2026, 11, 3)], 10.0)
        self.assertEqual(got[date(2026, 11, 5)], 25.0)

    def test_no_distributions_no_series_and_archived_ignored(self):
        self.assertNotIn("portfolio_distributions", self.run_series({"p": {"name": "P"}}))
        arch = {"p": {"name": "P", "archived": True, "distributions": [{"date": "2026-11-03", "amount": 10.0}]}}
        self.assertNotIn("portfolio_distributions", self.run_series(arch))

    def test_name_registered(self):
        self.assertIn("portfolio_distributions", series.stat_names({}, {}, {}))


if __name__ == "__main__":
    unittest.main()
