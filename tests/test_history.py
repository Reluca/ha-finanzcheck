"""Tests Positionsverlauf und Ausschüttungen (T-007). Start: python -X utf8 -I tests/test_history.py"""

import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc12")
pkg.__path__ = [str(base)]
sys.modules["fc12"] = pkg
for name in ("rhythm", "depot", "dataexport", "restore", "migrations"):
    spec = importlib.util.spec_from_file_location(f"fc12.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc12.{name}"] = mod
    spec.loader.exec_module(mod)
dp, dx = sys.modules["fc12.depot"], sys.modules["fc12.dataexport"]


def tx(side, units, price, day, fees=0.0, tid=None, **kw):
    return {"id": tid or f"{side}{day}", "position": "P", "date": day, "side": side, "units": units, "price": price, "fees": fees, **kw}


def div(amount, day, tax=None, did=None):
    return {"id": did or f"d{day}", "date": day, "amount": amount, **({"tax": tax} if tax is not None else {})}


class HistoryTests(unittest.TestCase):
    def test_summary_numbers(self):
        txs = [tx("buy", 10, 100.0, "2026-01-10", 5.0), tx("buy", 5, 120.0, "2026-03-01"), tx("sell", 4, 130.0, "2026-06-01", 2.0)]
        h = dp.position_history(txs, [div(12.34, "2026-04-15", tax=3.0)], 140.0)
        s = h["summary"]
        self.assertEqual(s["units"], 11.0)
        self.assertEqual(s["eingesetzt"], 1605.0)      # 1000+5 + 600
        self.assertEqual(s["erloes"], 518.0)           # 4*130-2
        self.assertEqual(s["ausschuettungen"], 12.34)
        self.assertEqual(s["wert"], 1540.0)
        self.assertEqual(s["kursgewinn"], 453.0)       # 1540+518-1605
        self.assertEqual(s["wertentwicklung"], 465.34)
        self.assertEqual(s["gebuehren"], 7.0)
        self.assertEqual(s["steuern"], 3.0)
        self.assertAlmostEqual(s["rendite_prozent"], 28.99, places=2)

    def test_rows_order_and_running_values(self):
        txs = [tx("sell", 4, 130.0, "2026-06-01"), tx("buy", 10, 100.0, "2026-01-10")]
        h = dp.position_history(txs, [div(10.0, "2026-06-01")], None)
        self.assertEqual([r["kind"] for r in h["rows"]], ["buy", "sell", "dividend"])  # am selben Tag: Kauf, Verkauf, Ausschüttung
        self.assertEqual([r["units_after"] for r in h["rows"]], [10.0, 6.0, 6.0])
        self.assertEqual([r["cash"] for r in h["rows"]], [-1000.0, 520.0, 10.0])
        self.assertEqual(h["rows"][-1]["net_invested_after"], 470.0)  # 1000 - 520 - 10
        self.assertIsNone(h["summary"]["wert"])
        self.assertIsNone(h["summary"]["wertentwicklung"])

    def test_distribution_does_not_change_fifo(self):
        txs = [tx("buy", 10, 100.0, "2026-01-10")]
        before = dp.fifo(txs, 110.0)
        dp.position_history(txs, [div(50.0, "2026-02-01")], 110.0)
        self.assertEqual(dp.fifo(txs, 110.0), before)

    def test_empty_and_oversold(self):
        h = dp.position_history([], None, 10.0)
        self.assertEqual(h["rows"], [])
        self.assertEqual(h["summary"]["eingesetzt"], 0.0)
        self.assertIsNone(h["summary"]["rendite_prozent"])
        h = dp.position_history([tx("sell", 1, 10.0, "2026-01-01")], None, 10.0)
        self.assertTrue(h["summary"]["oversold"])

    def test_invariant_cash_sum(self):
        txs = [tx("buy", 3, 33.33, "2026-01-01", 1.5), tx("sell", 1, 40.0, "2026-02-01", 0.5)]
        h = dp.position_history(txs, [div(1.11, "2026-03-01")], 50.0)
        s = h["summary"]
        self.assertAlmostEqual(sum(r["cash"] for r in h["rows"]), s["erloes"] + s["ausschuettungen"] - s["eingesetzt"], places=2)


from datetime import date


class ReturnTests(unittest.TestCase):
    def test_xirr_simple(self):
        self.assertAlmostEqual(dp.xirr([(date(2025, 1, 1), -100.0), (date(2026, 1, 1), 110.0)]), 10.0, places=1)

    def test_xirr_unavailable(self):
        self.assertIsNone(dp.xirr([(date(2025, 1, 1), -100.0)]))
        self.assertIsNone(dp.xirr([(date(2025, 1, 1), -100.0), (date(2025, 1, 1), 110.0)]))  # gleicher Tag
        self.assertIsNone(dp.xirr([(date(2025, 1, 1), 100.0), (date(2026, 1, 1), 110.0)]))  # nie eingezahlt

    def test_twr_ignores_cash_timing(self):
        txs = [tx("buy", 10, 10.0, "2026-01-01"), tx("buy", 10, 20.0, "2026-02-01")]
        hist = {"2026-01-01": 10.0, "2026-02-01": 20.0, "2026-03-01": 20.0}
        r = dp.twr(txs, None, hist, 20.0, "2026-03-01")
        self.assertEqual(r["prozent"], 100.0)  # erst Verdopplung, dann Seitwärts; die zweite Einzahlung zählt nicht
        # geldgewichtet weicht davon ab: 100 Einsatz wird 400 Wert, aber 200 kamen später dazu
        self.assertEqual(dp.position_history(txs, None, 20.0)["summary"]["wertentwicklung"], 100.0)

    def test_twr_with_distribution_and_sale(self):
        txs = [tx("buy", 10, 10.0, "2026-01-01"), tx("sell", 10, 11.0, "2026-02-01")]
        r = dp.twr(txs, [div(5.0, "2026-01-15")], {"2026-01-01": 10.0, "2026-01-15": 10.0, "2026-02-01": 11.0}, 11.0, "2026-02-01")
        self.assertEqual(r["prozent"], 15.5)  # (100+5)/100 * 110/100 - 1
        self.assertIsNone(r["pa_prozent"])  # unter einem Jahr

    def test_twr_missing_price_is_none(self):
        self.assertIsNone(dp.twr([tx("buy", 1, 10.0, "2026-01-01")], None, {}, None, None))
        self.assertIsNone(dp.twr([tx("buy", 1, 10.0, "2026-01-01")], [div(1.0, "2026-02-01")], {}, 10.0, "2026-03-01"))

    def test_portfolio_return(self):
        pos = {"P": {"name": "X"}, "Q": {"name": "Y"}}
        txs = [tx("buy", 10, 10.0, "2025-01-01"), {**tx("buy", 5, 10.0, "2025-01-01"), "position": "Q"}]
        out = dp.portfolio_return(pos, txs, {"P": {"2026-01-01": 11.0}, "Q": {}})
        self.assertFalse(out["complete"])  # Q ohne Kurs: Gesamt nicht berechnet
        self.assertIsNone(out["total_irr_prozent"])
        p = next(r for r in out["positions"] if r["id"] == "P")
        self.assertAlmostEqual(p["irr_prozent"], 10.0, places=1)
        out = dp.portfolio_return({"P": pos["P"]}, txs[:1], {"P": {"2026-01-01": 11.0}})
        self.assertAlmostEqual(out["total_irr_prozent"], 10.0, places=1)


class CostMethodTests(unittest.TestCase):
    def test_methods_total_equal(self):
        txs = [tx("buy", 10, 10.0, "2026-01-01"), tx("buy", 10, 20.0, "2026-02-01"), tx("buy", 10, 15.0, "2026-03-01"), tx("sell", 10, 30.0, "2026-04-01")]
        m = dp.cost_methods(txs, 25.0)
        self.assertEqual(m["fifo"]["realized"], 200.0)   # 300 - 10*10
        self.assertEqual(m["lifo"]["realized"], 150.0)   # 300 - 10*15
        self.assertEqual(m["hifo"]["realized"], 100.0)   # 300 - 10*20
        self.assertEqual(m["avg"]["realized"], 150.0)    # Durchschnitt 15
        self.assertEqual({v["total"] for v in m.values()}, {m["fifo"]["total"]})  # Gesamtgewinn gleich
        self.assertEqual(m["fifo"]["realized"], dp.fifo(txs, 25.0)["realized"])

    def test_no_price(self):
        m = dp.cost_methods([tx("buy", 1, 10.0, "2026-01-01")], None)
        self.assertIsNone(m["fifo"]["unrealized"])
        self.assertIsNone(m["fifo"]["total"])


class AllocationTests(unittest.TestCase):
    ROWS = [{"id": "a", "name": "A", "value": 600.0, "asset_class": "Aktien", "depot": "d1", "last_price": 10.0, "alert_low": 12.0, "alert_high": None},
            {"id": "b", "name": "B", "value": 300.0, "asset_class": "Aktien", "depot": "d2", "last_price": 50.0, "alert_low": None, "alert_high": 50.0},
            {"id": "c", "name": "C", "value": 100.0, "asset_class": "", "depot": "d1", "last_price": 5.0}, {"id": "d", "name": "D", "value": None, "depot": "d1", "last_price": None}]
    DEPOTS = {"d1": {"name": "Depot 1", "bank": "Bank X"}, "d2": {"name": "Depot 2"}}

    def test_allocation(self):
        a = dp.allocation(self.ROWS, self.DEPOTS)
        self.assertEqual(a["total"], 1000.0)
        self.assertEqual([(x["label"], x["value"], x["percent"]) for x in a["asset_class"]], [("Aktien", 900.0, 90.0), ("Ohne Anlageklasse", 100.0, 10.0)])
        self.assertEqual([x["label"] for x in a["provider"]], ["Bank X", "Depot 2"])
        self.assertEqual(sum(x["percent"] for x in a["depot"]), 100.0)
        self.assertEqual(dp.allocation([], {})["total"], 0.0)

    def test_alerts(self):
        al = dp.price_alerts(self.ROWS)
        self.assertEqual([(x["id"], x["kind"]) for x in al], [("a", "low"), ("b", "high")])


class YearlyTests(unittest.TestCase):
    def test_years_and_plan_share(self):
        pos = {"P": {"name": "X", "distributions": [div(2.0, "2026-06-01")]}}
        txs = [tx("buy", 10, 10.0, "2025-03-01"), tx("buy", 5, 12.0, "2026-02-01", plan_id="pl1"), tx("sell", 3, 13.0, "2026-04-01", fees=1.0)]
        prices = {"P": {"2025-12-30": 11.0, "2026-05-01": 14.0}}
        y = dp.yearly_history(pos, txs, prices, date(2026, 7, 1))
        self.assertEqual([r["year"] for r in y], [2025, 2026])
        a, b = y
        self.assertEqual((a["eingezahlt"], a["wert_ende"], a["wertzuwachs"]), (100.0, 110.0, 10.0))
        self.assertEqual((b["eingezahlt"], b["davon_sparplan"], b["erloes"], b["ausschuettungen"]), (60.0, 60.0, 38.0, 2.0))
        self.assertEqual(b["wert_ende"], 168.0)  # 12 Stück x 14
        self.assertEqual(b["wertzuwachs"], 168.0 - 110.0 - 60.0 + 38.0)
        self.assertTrue(b["laufend"])

    def test_invariant_over_years(self):
        pos = {"P": {"name": "X"}}
        txs = [tx("buy", 10, 10.0, "2024-03-01"), tx("buy", 5, 12.0, "2025-02-01"), tx("sell", 3, 13.0, "2026-04-01")]
        prices = {"P": {"2024-12-31": 9.0, "2025-12-31": 15.0, "2026-05-01": 14.0}}
        y = dp.yearly_history(pos, txs, prices, date(2026, 7, 1))
        total = sum(r["wertzuwachs"] for r in y)
        s = dp.position_history(txs, None, 14.0)["summary"]
        self.assertAlmostEqual(total, s["kursgewinn"], places=2)  # Jahreswerte summieren sich zum Kursgewinn

    def test_missing_price_is_none(self):
        y = dp.yearly_history({"P": {"name": "X"}}, [tx("buy", 1, 10.0, "2025-01-01")], {}, date(2026, 1, 5))
        self.assertTrue(all(r["wert_ende"] is None and r["wertzuwachs"] is None for r in y))
        self.assertEqual(dp.yearly_history({}, [], {}, date(2026, 1, 1)), [])


class ExportTests(unittest.TestCase):
    def test_table(self):
        data = {"positions": {"p1": {"name": "X", "distributions": [div(5.0, "2026-05-01", tax=1.0, did="d1")]}, "p2": {"name": "Y"}}}
        header, rows = dx.build_tables(data)["ausschuettungen"]
        self.assertEqual(header, ["position", "id", "date", "amount", "tax", "note"])
        self.assertEqual(rows, [["p1", "d1", "2026-05-01", 5.0, 1.0, ""]])
        self.assertEqual(dx.build_tables({"positions": {}})["ausschuettungen"][1], [])


if __name__ == "__main__":
    unittest.main()
