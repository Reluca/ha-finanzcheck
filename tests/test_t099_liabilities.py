"""T-099/T-100: Guthaben und Schulden getrennt (Sensoren und Statistik), Schulden zaehlen in der Summe negativ.
Start: python -X utf8 -I tests/test_t099_liabilities.py"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date
from types import SimpleNamespace

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc99")
pkg.__path__ = [str(base)]
sys.modules["fc99"] = pkg
for name in ("rhythm", "depot", "accounts", "bookings", "budget", "outlook", "recurring", "series", "snapshot"):
    spec = importlib.util.spec_from_file_location(f"fc99.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc99.{name}"] = mod
    spec.loader.exec_module(mod)
series, snapshot = sys.modules["fc99.series"], sys.modules["fc99.snapshot"]

ACCS = {"g": {"name": "Giro"}, "d": {"name": "Darlehen", "liability": True}, "x": {"name": "Alt", "archived": True}}
BALS = {"g": {"2026-01-01": 1000.0, "2026-01-03": 1200.0}, "d": {"2026-01-01": 300.0}, "x": {"2026-01-01": 77.0}}


class LiabilityTests(unittest.TestCase):
    def test_series_split_and_sign(self):
        s = series.compute_daily(ACCS, BALS, {}, {}, {}, date(2026, 1, 4))
        self.assertEqual([v for _, v in s["accounts_assets"]], [1000.0, 1000.0, 1200.0, 1200.0])
        self.assertEqual([v for _, v in s["accounts_liabilities"]], [300.0] * 4)
        self.assertEqual([v for _, v in s["accounts_total"]], [700.0, 700.0, 900.0, 900.0])
        self.assertEqual(s["net_worth"][-1], (date(2026, 1, 4), 900.0))
        self.assertEqual([v for _, v in s["account_d"]], [300.0] * 4)  # je Konto bleibt der Stand des Kontos

    def test_series_without_liability_unchanged(self):
        s = series.compute_daily({"a": {"name": "A"}}, {"a": {"2026-01-01": 50.0}}, {}, {}, {}, date(2026, 1, 2))
        self.assertEqual([v for _, v in s["accounts_total"]], [50.0, 50.0])
        self.assertEqual([v for _, v in s["accounts_assets"]], [50.0, 50.0])
        self.assertEqual([v for _, v in s["accounts_liabilities"]], [0.0, 0.0])

    def test_names(self):
        names = series.stat_names({}, ACCS)
        self.assertEqual(names["accounts_assets"], "FinanzCheck Guthaben auf Konten")
        self.assertEqual(names["accounts_liabilities"], "FinanzCheck Schulden")

    def test_snapshot_matches_series(self):
        st = SimpleNamespace(items={}, actuals={}, positions={}, transactions={}, prices={}, accounts=ACCS, balances=BALS)
        snap = snapshot.compute(st, date(2026, 1, 4))
        s = series.compute_daily(ACCS, BALS, {}, {}, {}, date(2026, 1, 4))
        self.assertEqual((snap["accounts_assets"], snap["accounts_liabilities"], snap["accounts_total"]), (1200.0, 300.0, 900.0))
        self.assertEqual(snap["accounts_total"], s["accounts_total"][-1][1])
        self.assertEqual(snap["net_worth"], s["net_worth"][-1][1])
        empty = snapshot.compute(SimpleNamespace(items={}, actuals={}, positions={}, transactions={}, prices={}, accounts={}, balances={}), date(2026, 1, 4))
        self.assertEqual((empty["accounts_assets"], empty["accounts_liabilities"]), (0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
