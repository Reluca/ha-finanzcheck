"""T-153: Sensoren Sparen/Vorsorge Ist und Depot-Ergebnis im Monat. Start: python -I tests/test_t153.py"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date
from types import SimpleNamespace

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc3")
pkg.__path__ = [str(base)]
sys.modules["fc3"] = pkg
for name in ("rhythm", "depot", "accounts", "series", "snapshot"):
    spec = importlib.util.spec_from_file_location(f"fc3.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc3.{name}"] = mod
    spec.loader.exec_module(mod)
depot, series, snapshot = sys.modules["fc3.depot"], sys.modules["fc3.series"], sys.modules["fc3.snapshot"]

POS = {"p": {"name": "P", "depot": "d"}}
TX = [{"position": "p", "date": "2026-10-05", "side": "buy", "units": 10, "price": 100.0, "fees": 0.0}]
PRICES = {"p": {"2026-10-05": 100.0, "2026-11-30": 110.0, "2026-12-05": 120.0}}


class MonthGainTests(unittest.TestCase):
    def test_month_gain_is_change_since_month_start(self):
        # Ende November: +100 offen, heute (9.12.): +200 offen -> Monatsergebnis +100
        self.assertEqual(depot.month_gain(POS, TX, PRICES, "2026-10-01", date(2026, 12, 9)), 100.0)

    def test_buy_in_month_does_not_change_result(self):
        tx = TX + [{"position": "p", "date": "2026-12-03", "side": "buy", "units": 10, "price": 115.0, "fees": 0.0}]
        # Zusatzkauf zu 115, Kurs heute 120: offen = 200 + 50; Ende November 100 -> 150
        self.assertEqual(depot.month_gain(POS, tx, PRICES, "2026-10-01", date(2026, 12, 9)), 150.0)

    def test_sale_realizes_gain_without_double_count(self):
        tx = TX + [{"position": "p", "date": "2026-12-04", "side": "sell", "units": 10, "price": 115.0, "fees": 0.0}]
        # alles verkauft zu 115: realisiert 150, offen 0; Ende November 100 -> +50
        self.assertEqual(depot.month_gain(POS, tx, PRICES, "2026-10-01", date(2026, 12, 9)), 50.0)

    def test_history_only_before_start(self):
        pos = {"p": {"name": "P", "depot": "d", "hist_pnl": 500.0}}
        # Startdatum im laufenden Monat: Vormonat zählt nur den historischen Wert
        g = depot.month_gain(pos, TX, PRICES, "2026-12-01", date(2026, 12, 9))
        self.assertEqual(g, depot.gain_as_of(pos, TX, PRICES, "2026-12-01", date(2026, 12, 9)) - 500.0)

    def test_matches_series_gain_all(self):
        pos = {"p": {"name": "P", "depot": "d", "hist_pnl": 300.0}}
        s = series.compute_daily(accounts={}, balances={}, positions=pos, transactions={"t": TX[0]}, prices=PRICES,
                                 last=date(2026, 12, 9), depots={"d": {"name": "D", "owners": ["A"]}}, pnl_start="2026-10-01")
        by_day = dict(s["portfolio_gain_all"])
        want = round(by_day[date(2026, 12, 9)] - by_day[date(2026, 11, 30)], 2)
        self.assertEqual(depot.month_gain(pos, TX, PRICES, "2026-10-01", date(2026, 12, 9)), want)

    def test_no_data_is_zero(self):
        self.assertEqual(depot.month_gain({}, [], {}, None, date(2026, 12, 9)), 0.0)


class ProvisionActualTests(unittest.TestCase):
    def test_actual_provision_sums_saving_and_provision(self):
        def it(direction, amount):
            return {"name": "x", "category": "c", "direction": direction, "rhythm": {"every": 1},
                    "amounts": [{"from": "2026-01", "amount": amount}], "start": "2026-01"}
        st = SimpleNamespace(items={"a": it("saving", 100), "b": it("provision", 50), "c": it("expense", 10)},
                             actuals={"a|2026-12": 100.0, "b|2026-12": 60.0}, positions={}, transactions={}, prices={},
                             accounts={}, balances={})
        e = snapshot.compute(st, date(2026, 12, 9))
        self.assertEqual(e["actual_provision"], 160.0)
        self.assertEqual(e["portfolio_month_gain"], 0.0)


if __name__ == "__main__":
    unittest.main()
