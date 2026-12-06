"""Tests Depotlogik. Start: python -I tests/test_depot.py"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc")
pkg.__path__ = [str(base)]
sys.modules["fc"] = pkg
for name in ("rhythm", "depot"):
    spec = importlib.util.spec_from_file_location(f"fc.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc.{name}"] = mod
    spec.loader.exec_module(mod)
d = sys.modules["fc.depot"]


def tx(side, units, price, day, fees=0.0, pos="A"):
    return {"position": pos, "date": day, "side": side, "units": units, "price": price, "fees": fees}


class FifoTests(unittest.TestCase):
    def test_fifo_realized_and_remaining(self):
        res = d.fifo(
            [tx("buy", 10, 10, "2026-01-01"), tx("buy", 10, 20, "2026-02-01"), tx("sell", 15, 30, "2026-03-01")],
            last_price=40,
        )
        # verkauft: 10*10 + 5*20 = 200 Kosten, Erlös 450 -> 250
        self.assertEqual(res["realized"], 250.0)
        self.assertEqual(res["units"], 5.0)
        self.assertEqual(res["cost_basis"], 100.0)
        self.assertEqual(res["value"], 200.0)
        self.assertEqual(res["unrealized"], 100.0)

    def test_fees_in_cost_and_proceeds(self):
        res = d.fifo([tx("buy", 10, 10, "2026-01-01", fees=5), tx("sell", 10, 12, "2026-02-01", fees=5)])
        self.assertEqual(res["realized"], 120 - 5 - 105)

    def test_oversold_flagged(self):
        res = d.fifo([tx("buy", 1, 10, "2026-01-01"), tx("sell", 2, 10, "2026-02-01")])
        self.assertEqual(res["oversold"], 1.0)


class PlanTests(unittest.TestCase):
    def prices(self):
        return {"A": {"2026-03-02": 10.0, "2026-04-01": 12.0}, "B": {"2026-03-02": 5.0, "2026-04-01": 4.0}}

    def test_weekend_shift_and_monthly_savings(self):
        # 1. März 2026 ist Sonntag -> 2. März (Montag)
        plan = {"kind": "buy", "position": "A", "size": {"amount": 150}, "rhythm": {"every": 1},
                "day": 1, "start": "2026-03-01"}
        out = d.generate({"p": plan}, [], self.prices(), date(2026, 4, 1))
        self.assertEqual([t["date"] for t in out], ["2026-03-02", "2026-04-01"])
        self.assertEqual(out[0]["units"], 15.0)
        self.assertEqual(out[1]["units"], round(150 / 12, 6))

    def test_idempotent(self):
        plan = {"kind": "buy", "position": "A", "size": {"units": 1}, "rhythm": {"every": 1}, "day": 1,
                "start": "2026-03-01"}
        first = d.generate({"p": plan}, [], self.prices(), date(2026, 4, 1))
        again = d.generate({"p": plan}, first, self.prices(), date(2026, 4, 1))
        self.assertEqual(again, [])

    def test_missing_price_stays_open(self):
        plan = {"kind": "buy", "position": "A", "size": {"units": 1}, "date": "2026-03-03"}
        self.assertEqual(d.generate({"p": plan}, [], self.prices(), date(2026, 3, 3)), [])

    def test_switch_pair(self):
        existing = [tx("buy", 100, 8, "2026-01-01")]
        plan = {"kind": "switch", "position": "A", "to_position": "B", "size": {"units": 10},
                "date": "2026-03-02"}
        out = d.generate({"p": plan}, existing, self.prices(), date(2026, 3, 2))
        sell, buy = out
        self.assertEqual((sell["side"], sell["units"], sell["position"]), ("sell", 10.0, "A"))
        self.assertEqual((buy["side"], buy["units"], buy["position"]), ("buy", 20.0, "B"))  # 100 EUR / 5
        self.assertEqual(sell["slot"], buy["slot"])

    def test_switch_percent_and_override_skip(self):
        existing = [tx("buy", 100, 8, "2026-01-01")]
        plan = {"kind": "switch", "position": "A", "to_position": "B", "size": {"percent": 10},
                "rhythm": {"every": 1}, "day": 1, "start": "2026-03-01",
                "overrides": {"2026-04-01": None}}
        out = d.generate({"p": plan}, existing, self.prices(), date(2026, 4, 1))
        self.assertEqual(len(out), 2)  # nur März (Verkauf+Kauf), April übersprungen
        self.assertEqual(out[0]["units"], 10.0)

    def test_override_size_and_sell_capped(self):
        existing = [tx("buy", 3, 8, "2026-01-01")]
        plan = {"kind": "sell", "position": "A", "size": {"units": 1}, "rhythm": {"every": 1}, "day": 1,
                "start": "2026-03-01", "overrides": {"2026-04-01": {"units": 50}}}
        out = d.generate({"p": plan}, existing, self.prices(), date(2026, 4, 1))
        self.assertEqual([t["units"] for t in out], [1.0, 2.0])  # April auf Bestand gekürzt

    def test_price_modes(self):
        h = {"2026-03-02": 10.0, "2026-03-04": 11.0}
        self.assertIsNone(d.price_for(h, date(2026, 3, 3), "close_same_day"))
        self.assertEqual(d.price_for(h, date(2026, 3, 3), "close_prev_day"), 10.0)
        self.assertEqual(d.price_for(h, date(2026, 3, 4), "close_prev_day"), 10.0)
        self.assertEqual(d.price_for(h, date(2026, 3, 5), "current"), 11.0)


class CorrectionTests(unittest.TestCase):
    def test_correct_sell_recomputes_open_buy(self):
        txs = {
            "s": {**tx("sell", 10, 10, "2026-03-02"), "status": "auto", "slot": "p|x"},
            "b": {**tx("buy", 20, 5, "2026-03-02", pos="B"), "status": "auto", "slot": "p|x"},
        }
        d.apply_correction(txs, "s", {"price": 12})
        self.assertEqual(txs["s"]["status"], "confirmed")
        self.assertEqual(txs["b"]["units"], 24.0)  # 120 / 5

    def test_confirmed_buy_not_overwritten(self):
        txs = {
            "s": {**tx("sell", 10, 10, "2026-03-02"), "status": "auto", "slot": "p|x"},
            "b": {**tx("buy", 20, 5, "2026-03-02", pos="B"), "status": "confirmed", "slot": "p|x"},
        }
        d.apply_correction(txs, "s", {"price": 12})
        self.assertEqual(txs["b"]["units"], 20.0)


class PortfolioTests(unittest.TestCase):
    def test_totals(self):
        pos = {"A": {"name": "A"}}
        out = d.portfolio(pos, [tx("buy", 10, 10, "2026-01-01")], {"A": {"2026-02-01": 11.0}})
        self.assertEqual(out["totals"], {"cost_basis": 100.0, "value": 110.0, "unrealized": 10.0, "realized": 0.0,
                                         "distributions": 0.0, "hist_pnl": 0.0, "gain_total": 10.0})

    def test_distributions_not_in_gain_total(self):
        pos = {"A": {"name": "A", "distributions": [{"id": "d", "date": "2026-02-01", "amount": 4.5}]}}
        out = d.portfolio(pos, [tx("buy", 10, 10, "2026-01-01")], {"A": {"2026-02-01": 11.0}})
        self.assertEqual(out["positions"][0]["distributions"], 4.5)
        self.assertEqual(out["totals"]["distributions"], 4.5)
        self.assertEqual(out["totals"]["gain_total"], 10.0)

    def test_hist_pnl(self):
        # A: historisch +50, aktiv, offen +10; B: archiviert (verkauft), historisch -20 zählt nur in der Summe
        pos = {"A": {"name": "A", "depot": "d1", "hist_pnl": 50}, "B": {"name": "B", "depot": "d1", "hist_pnl": -20, "archived": True}}
        out = d.portfolio(pos, [tx("buy", 10, 10, "2026-01-01", pos="A")], {"A": {"2026-02-01": 11.0}}, {"d1": {"owners": ["R"]}})
        self.assertEqual(out["totals"]["hist_pnl"], 30.0)
        self.assertEqual(out["totals"]["gain_total"], 40.0)          # 30 historisch + 10 offen
        self.assertEqual(out["by_depot"]["d1"]["gain_total"], 40.0)
        self.assertEqual(out["by_owner"]["R"]["hist_pnl"], 30.0)
        row = out["positions"][0]
        self.assertEqual((row["hist_pnl"], row["gain_total"]), (50.0, 60.0))
        self.assertEqual(len(out["positions"]), 1)                   # archivierte Position erscheint nicht als Zeile


class PortfolioGroupTests(unittest.TestCase):
    def test_by_depot_and_owner(self):
        pos = {"a": {"name": "A", "depot": "d1", "ud": "02"}, "b": {"name": "B", "depot": "d2"}, "c": {"name": "C"}}
        depots = {"d1": {"owners": ["Anna"]}, "d2": {"owners": ["Anna", "Ben"]}}
        txs = [tx("buy", 10, 10, "2026-01-01", pos="a"), tx("buy", 5, 20, "2026-01-01", pos="b"),
               tx("buy", 1, 7, "2026-01-01", pos="c")]
        prices = {"a": {"2026-02-01": 11.0}, "b": {"2026-02-01": 22.0}, "c": {"2026-02-01": 7.0}}
        out = d.portfolio(pos, txs, prices, depots)
        self.assertEqual(out["by_depot"]["d1"]["value"], 110.0)
        self.assertEqual(out["by_owner"]["Anna+Ben"]["value"], 110.0)
        self.assertEqual(out["by_owner"]["ohne Inhaber"]["value"], 7.0)
        self.assertEqual(out["totals"]["value"], 227.0)
        self.assertEqual(out["positions"][0]["ud"], "02")


class FifoSinceTests(unittest.TestCase):
    HIST = {"2026-01-10": 10.0, "2026-02-01": 12.0}

    def test_baseline_neutral_then_real_buys(self):
        txs = [tx("buy", 10, 5, "2026-01-01"), tx("buy", 5, 11, "2026-01-20")]
        r = d.fifo_since(txs, self.HIST, "2026-01-15", last_price=12.0)
        # Bestand zum Start: 10 Stück zum Kurs 10.0 (nicht 5.0), danach 5 Stück zu 11.0
        self.assertEqual(r["units"], 15.0)
        self.assertEqual(r["cost_basis"], 10 * 10 + 5 * 11)
        self.assertEqual(r["unrealized"], 15 * 12 - 155)
        self.assertEqual(r["realized"], 0.0)

    def test_sell_after_start_realizes_against_start_price(self):
        txs = [tx("buy", 10, 5, "2026-01-01"), tx("sell", 4, 14, "2026-01-25")]
        r = d.fifo_since(txs, self.HIST, "2026-01-15", last_price=12.0)
        self.assertEqual(r["realized"], 4 * 14 - 4 * 10)
        self.assertEqual(r["units"], 6.0)

    def test_sells_before_start_are_ignored(self):
        txs = [tx("buy", 10, 5, "2026-01-01"), tx("sell", 10, 9, "2026-01-05"), tx("buy", 2, 11, "2026-01-20")]
        r = d.fifo_since(txs, self.HIST, "2026-01-15", last_price=12.0)
        self.assertEqual((r["units"], r["realized"], r["cost_basis"]), (2.0, 0.0, 22.0))

    def test_no_price_until_start_falls_back_to_real_cost(self):
        txs = [tx("buy", 10, 5, "2026-01-01")]
        r = d.fifo_since(txs, {"2026-03-01": 9.0}, "2026-01-15", last_price=9.0)
        self.assertEqual(r["cost_basis"], 50.0)

    def test_portfolio_with_start_date(self):
        pos = {"a": {"name": "A"}}
        txs = [tx("buy", 10, 5, "2026-01-01", pos="a")]
        prices = {"a": {"2026-01-10": 10.0, "2026-02-01": 12.0}}
        out = d.portfolio(pos, txs, prices, None, "2026-01-15")
        self.assertEqual((out["totals"]["cost_basis"], out["totals"]["value"], out["totals"]["unrealized"]), (100.0, 120.0, 20.0))
        out2 = d.portfolio(pos, txs, prices)
        self.assertEqual(out2["totals"]["unrealized"], 70.0)  # ohne Startdatum: echte Kosten 50



class PriceHealthTests(unittest.TestCase):
    """T-033: fehlende und veraltete Kurse werden gemeldet, nie als 0 gewertet."""

    TODAY = date(2026, 12, 3)

    def rows(self, *specs):
        return [{"id": i, "name": n, "units": u, "last_price": p, "last_price_date": dt} for i, n, u, p, dt in specs]

    def test_missing_price_is_reported_and_not_valued_as_zero(self):
        txs = [tx("buy", 10, 5.0, "2026-01-01", pos="A")]
        res = d.portfolio({"A": {"name": "Aktie A"}}, txs, {})
        row = res["positions"][0]
        self.assertIsNone(row["value"])  # kein Wert statt 0
        self.assertIsNone(row["unrealized"])
        health = d.price_health(res["positions"], self.TODAY)
        self.assertEqual(health["missing"], [{"id": "A", "name": "Aktie A"}])
        self.assertEqual(health["stale"], [])

    def test_stale_threshold(self):
        rows = self.rows(("a", "Frisch", 1, 1.0, "2026-12-02"), ("b", "Wochenende", 1, 1.0, "2026-11-28"),
                         ("c", "Alt", 1, 1.0, "2026-11-27"), ("d", "Sehr alt", 1, 1.0, "2026-10-01"))
        h = d.price_health(rows, self.TODAY)
        self.assertEqual([x["id"] for x in h["stale"]], ["c", "d"])
        self.assertEqual(h["stale"][0]["days"], 6)
        self.assertEqual(h["missing"], [])

    def test_positions_without_holding_are_ignored(self):
        rows = self.rows(("a", "Verkauft", 0, None, None), ("b", "Leer", None, None, None), ("c", "Alt", 0, 1.0, "2020-01-01"))
        self.assertEqual(d.price_health(rows, self.TODAY), {"missing": [], "stale": []})

    def test_bad_date_does_not_crash(self):
        rows = self.rows(("a", "Kaputt", 1, 1.0, "gestern"), ("b", "Ohne Datum", 1, 1.0, None))
        self.assertEqual(d.price_health(rows, self.TODAY), {"missing": [], "stale": []})

if __name__ == "__main__":
    unittest.main()
