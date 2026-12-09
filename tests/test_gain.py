"""T-157: Gewinn/Verlust je Anlage nach Woche, Monat, Quartal, Jahr. Start: python -I tests/test_gain.py"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date
from types import SimpleNamespace

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc6")
pkg.__path__ = [str(base)]
sys.modules["fc6"] = pkg
for name in ("rhythm", "depot", "gain"):
    spec = importlib.util.spec_from_file_location(f"fc6.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc6.{name}"] = mod
    spec.loader.exec_module(mod)
gain = sys.modules["fc6.gain"]

TODAY = date(2026, 12, 9)  # Mittwoch
BUY = {"position": "p", "date": "2026-10-05", "side": "buy", "units": 10, "price": 100.0, "fees": 0.0}
PRICES = {"2026-10-05": 100.0, "2026-10-31": 110.0, "2026-11-30": 130.0, "2026-12-08": 120.0}


def store(txs, prices=PRICES, **pos):
    return SimpleNamespace(transactions={str(i): t for i, t in enumerate(txs)}, positions={"p": {"name": "Fonds A", "isin": "X", **pos}}, prices={"p": prices})


def rows(res, kind):
    return res[0]["kinds"][kind]


class GainTests(unittest.TestCase):
    def test_periods_and_deltas(self):
        res = gain.build(store([BUY]), TODAY)
        m = {r["start"][:7]: r for r in rows(res, "month")}
        self.assertEqual(m["2026-10"]["gain"], 100.0)    # Ende Oktober: 10 x (110-100)
        self.assertEqual(m["2026-10"]["delta"], 100.0)
        self.assertEqual(m["2026-11"]["gain"], 300.0)
        self.assertEqual(m["2026-11"]["delta"], 200.0)
        self.assertEqual(m["2026-12"]["gain"], 200.0)    # heute: letzter Kurs 120
        self.assertEqual(m["2026-12"]["delta"], -100.0)
        self.assertTrue(m["2026-12"]["partial"])
        self.assertFalse(m["2026-11"]["partial"])

    def test_all_four_kinds_and_counts(self):
        res = gain.build(store([BUY]), TODAY)
        self.assertEqual(set(res[0]["kinds"]), {"week", "month", "quarter", "year"})
        y = rows(res, "year")
        self.assertEqual(len(y), 1)
        self.assertEqual(y[0]["gain"], 200.0)
        q = {r["start"]: r["gain"] for r in rows(res, "quarter")}
        self.assertEqual(q["2026-10-01"], 200.0)
        w = rows(res, "week")
        self.assertEqual(w[0]["start"], "2026-10-05")    # Montag der ersten Woche
        self.assertEqual(w[-1]["end"], "2026-12-09")

    def test_purchase_does_not_change_gain(self):
        add = {"position": "p", "date": "2026-11-10", "side": "buy", "units": 10, "price": 115.0, "fees": 0.0}
        res = gain.build(store([BUY, add]), TODAY)
        m = {r["start"][:7]: r for r in rows(res, "month")}
        # Ende November: 20 Stück zu 130 = 2600, Einstand 1000 + 1150 -> Gewinn 450 (nur Kursgewinn der neuen Stücke zusätzlich)
        self.assertEqual(m["2026-11"]["gain"], 450.0)

    def test_sale_realizes_gain(self):
        sell = {"position": "p", "date": "2026-11-15", "side": "sell", "units": 10, "price": 125.0, "fees": 0.0}
        res = gain.build(store([BUY, sell]), TODAY)
        m = {r["start"][:7]: r for r in rows(res, "month")}
        self.assertEqual(m["2026-11"]["gain"], 250.0)    # realisiert 250, nichts mehr gehalten
        self.assertEqual(m["2026-12"]["delta"], 0.0)

    def test_no_transactions_and_archived_are_skipped(self):
        self.assertEqual(gain.build(store([]), TODAY), [])
        self.assertEqual(gain.build(store([BUY], archived=True), TODAY), [])

    def test_missing_price_counts_zero_value(self):
        res = gain.build(store([BUY], prices={}), TODAY)
        self.assertEqual(rows(res, "month")[0]["gain"], 0.0)
        self.assertIsNone(res[0]["last_price_date"])

    def test_max_periods_cap_and_sorting(self):
        old = {"position": "p", "date": "2010-01-04", "side": "buy", "units": 1, "price": 1.0, "fees": 0.0}
        res = gain.build(store([old]), TODAY)
        self.assertEqual(len(rows(res, "week")), gain.MAX_PERIODS["week"])
        st = store([BUY]); st.positions["q"] = {"name": "aktie B"}; st.prices["q"] = PRICES
        st.transactions["x"] = {**BUY, "position": "q"}
        self.assertEqual([r["name"] for r in gain.build(st, TODAY)], ["aktie B", "Fonds A"])


if __name__ == "__main__":
    unittest.main()
