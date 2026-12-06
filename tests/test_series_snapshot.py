"""Tests Verlaufsreihen und Momentaufnahme. Start: python -I tests/test_series_snapshot.py"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date
from types import SimpleNamespace

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc2")
pkg.__path__ = [str(base)]
sys.modules["fc2"] = pkg
for name in ("rhythm", "depot", "accounts", "series", "snapshot"):
    spec = importlib.util.spec_from_file_location(f"fc2.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc2.{name}"] = mod
    spec.loader.exec_module(mod)
series, snapshot = sys.modules["fc2.series"], sys.modules["fc2.snapshot"]


def item(direction, amount, rh=None, frm="2026-01", **kw):
    return {"name": "x", "category": "c", "direction": direction, "rhythm": rh or {"every": 1},
            "amounts": [{"from": frm, "amount": amount}], "start": frm, **kw}


def store(**kw):
    base_ = dict(items={}, actuals={}, positions={}, transactions={}, prices={}, accounts={}, balances={})
    base_.update(kw)
    return SimpleNamespace(**base_)


class SeriesTests(unittest.TestCase):
    def test_daily_accounts_and_depot(self):
        s = series.compute_daily(
            accounts={"a": {"name": "Spar"}},
            balances={"a": {"2026-01-01": 1000.0, "2026-01-03": 1200.0}},
            positions={"p": {"name": "P"}},
            transactions={"t": {"position": "p", "date": "2026-01-02", "side": "buy", "units": 10, "price": 5, "fees": 0}},
            prices={"p": {"2026-01-02": 5.0, "2026-01-04": 6.0}},
            last=date(2026, 1, 4),
        )
        self.assertEqual([v for _, v in s["accounts_total"]], [1000.0, 1000.0, 1200.0, 1200.0])
        self.assertEqual([v for _, v in s["portfolio_value"]], [0.0, 50.0, 50.0, 60.0])
        self.assertEqual(s["net_worth"][-1], (date(2026, 1, 4), 1260.0))

    def test_archived_dropped_and_empty(self):
        self.assertEqual(series.compute_daily({}, {}, {}, {}, {}, date(2026, 1, 1)), {})
        s = series.compute_daily({"a": {"archived": True}}, {"a": {"2026-01-01": 5.0}}, {}, {}, {}, date(2026, 1, 2))
        self.assertEqual(s, {})

    def test_monthly_plan_and_actual(self):
        items = {"i": item("expense", 100.0), "j": item("income", 500.0, rh={"months": [2]})}
        s = series.compute_monthly(items, {"i|2026-02": 90.0}, date(2026, 3, 15))
        self.assertEqual([v for _, v in s["plan_expense_month"]], [100.0, 100.0, 100.0])
        self.assertEqual([v for _, v in s["plan_income_month"]], [0.0, 500.0, 0.0])
        self.assertEqual(s["actual_expense_month"], [(date(2026, 2, 1), 90.0)])
        self.assertNotIn("actual_income_month", s)


class SnapshotTests(unittest.TestCase):
    def test_values(self):
        st = store(
            items={"i": item("expense", 100.0), "k": item("income", 400.0), "s": item("saving", 50.0)},
            actuals={"i|2026-11": 95.0},
            accounts={"a": {"name": "Spar"}},
            balances={"a": {"2026-11-01": 1000.0}},
            positions={"p": {"name": "P"}},
            transactions={
                "t": {"position": "p", "date": "2026-11-01", "side": "buy", "units": 10, "price": 5,
                      "fees": 0, "status": "auto"}
            },
            prices={"p": {"2026-11-27": 6.0}},
        )
        s = snapshot.compute(st, date(2026, 11, 29))
        self.assertEqual(s["plan_expense"], 100.0)
        self.assertEqual(s["actual_expense"], 95.0)
        self.assertIsNone(s["actual_income"])
        self.assertEqual(s["plan_balance"], 300.0)
        self.assertEqual(s["plan_provision"], 50.0)
        self.assertEqual(s["portfolio_value"], 60.0)
        self.assertEqual(s["portfolio_unrealized"], 10.0)
        self.assertEqual(s["accounts_total"], 1000.0)
        self.assertEqual(s["net_worth"], 1060.0)
        self.assertEqual(s["pending_confirm"], 1)
        self.assertEqual(s["price_date"], date(2026, 11, 27))

    def test_live_prices_counted(self):
        st = store(
            positions={"a": {"name": "A"}, "b": {"name": "B"}, "c": {"name": "C", "archived": True}},
            prices={"a": {"2026-11-27": 1.0, "2026-11-30": 2.0}, "b": {"2026-11-27": 1.0}, "c": {"2026-11-30": 3.0}},
            price_live={
                "a": {"day": "2026-11-30", "time": "13:45"},
                "b": {"day": "2026-11-30", "time": "09:00"},  # Kurs von heute fehlt -> zählt nicht
                "c": {"day": "2026-11-30", "time": "14:00"},  # archiviert -> zählt nicht
            },
        )
        s = snapshot.compute(st, date(2026, 11, 30))
        self.assertEqual((s["price_live_count"], s["price_live_time"]), (1, "13:45"))
        e = snapshot.compute(store(), date(2026, 11, 30))
        self.assertEqual((e["price_live_count"], e["price_live_time"]), (0, None))

    def test_december_next_month_and_empty(self):
        s = snapshot.compute(store(items={"i": item("expense", 10.0)}), date(2026, 12, 31))
        self.assertEqual(s["plan_expense_next"], 10.0)
        e = snapshot.compute(store(), date(2026, 11, 29))
        self.assertEqual((e["net_worth"], e["pending_confirm"], e["price_date"]), (0.0, 0, None))
        for k in ("upcoming_expense_open", "forecast_expense", "portfolio_distributions", "budget_over_count", "budget_warn_count", "item_alert_count", "price_alert_count"):
            self.assertEqual(e[k], 0, k)  # neue Sensoren (T-024, T-020, T-018) liefern ohne Daten 0


class DepotSeriesTests(unittest.TestCase):
    def test_cost_depot_owner_account_series(self):
        s = series.compute_daily(
            accounts={"a": {"name": "Spar"}}, balances={"a": {"2026-01-01": 1000.0}},
            positions={"p": {"name": "P", "depot": "d1"}, "q": {"name": "Q", "depot": "d2"}},
            transactions={
                "t1": {"position": "p", "date": "2026-01-02", "side": "buy", "units": 10, "price": 5, "fees": 0},
                "t2": {"position": "q", "date": "2026-01-02", "side": "buy", "units": 2, "price": 50, "fees": 0},
            },
            prices={"p": {"2026-01-02": 6.0}, "q": {"2026-01-02": 40.0}},
            last=date(2026, 1, 3),
            depots={"d1": {"name": "Anna Depot", "owners": ["Anna"]},
                    "d2": {"name": "Gemeinsam", "owners": ["Anna", "Ben"]}},
        )
        self.assertEqual(s["portfolio_cost"][-1][1], 150.0)       # 10*5 + 2*50
        self.assertEqual(s["portfolio_value"][-1][1], 140.0)      # 10*6 + 2*40
        self.assertEqual(s["portfolio_unrealized"][-1][1], -10.0)
        self.assertEqual(s["depot_d1"][-1][1], 60.0)
        self.assertEqual(s["owner_anna"][-1][1], 60.0)
        self.assertEqual(s["owner_anna_ben"][-1][1], 80.0)
        self.assertEqual(s["account_a"][0][1], 1000.0)
        self.assertEqual(s["net_worth"][-1][1], 1140.0)

    def test_names_and_slug(self):
        self.assertEqual(series.owner_slug("Anna+Ben"), "anna_ben")
        self.assertEqual(series.owner_slug("Jörg"), "jorg")
        names = series.stat_names({"d1": {"name": "Anna Depot", "owners": ["Anna"]}}, {"a": {"name": "Spar"}})
        self.assertEqual(names["depot_d1"], "FinanzCheck Depot Anna Depot")
        self.assertEqual(names["owner_anna"], "FinanzCheck Inhaber Anna")
        self.assertEqual(names["account_a"], "FinanzCheck Konto Spar")
        self.assertIn("net_worth", names)


class GainSeriesTests(unittest.TestCase):
    def test_realized_total_and_per_depot_gain(self):
        s = series.compute_daily(
            accounts={}, balances={}, positions={"p": {"name": "P", "depot": "d1"}, "q": {"name": "Q", "depot": "d2"}},
            transactions={
                "t1": {"position": "p", "date": "2026-01-01", "side": "buy", "units": 10, "price": 5, "fees": 0},
                "t2": {"position": "p", "date": "2026-01-05", "side": "sell", "units": 4, "price": 12, "fees": 0},
                "t3": {"position": "q", "date": "2026-01-01", "side": "buy", "units": 2, "price": 50, "fees": 0},
            },
            prices={"p": {"2026-01-03": 10.0, "2026-01-05": 12.0}, "q": {"2026-01-03": 40.0}}, last=date(2026, 1, 6),
            depots={"d1": {"name": "A", "owners": ["Anna"]}, "d2": {"name": "B", "owners": ["Ben"]}}, pnl_start="2026-01-03",
        )
        day = lambda key: {d.isoformat(): v for d, v in s[key]}
        self.assertEqual(day("portfolio_realized")["2026-01-02"], 0.0)       # vor dem Start nichts
        self.assertEqual(day("portfolio_realized")["2026-01-06"], 8.0)       # 4 Stück: Erlös 48, Einstand zum Startkurs 4 x 10
        self.assertEqual(day("depotgain_d1")["2026-01-06"], 12.0)            # 6 Stück offen: 6 x 12 - 6 x 10
        self.assertEqual(day("depotgain_d2")["2026-01-06"], 0.0)             # Kurs unverändert seit dem Start
        self.assertEqual(day("portfolio_unrealized")["2026-01-06"], 12.0)
        self.assertEqual(day("portfolio_gain_total")["2026-01-06"], 20.0)    # 12 offen + 8 realisiert
        names = series.stat_names({"d1": {"name": "A", "owners": ["Anna"]}}, {})
        self.assertEqual(names["depotgain_d1"], "FinanzCheck Gewinn/Verlust A")
        self.assertEqual(names["portfolio_gain_total"], "FinanzCheck Depot Gewinn/Verlust gesamt")

    def test_hist_pnl_series(self):
        s = series.compute_daily(
            accounts={}, balances={}, positions={"p": {"name": "P", "depot": "d1", "hist_pnl": 100.0}, "q": {"name": "Q", "depot": "d2"}},
            transactions={
                "t1": {"position": "p", "date": "2026-01-01", "side": "buy", "units": 10, "price": 5, "fees": 0},
                "t3": {"position": "q", "date": "2026-01-01", "side": "buy", "units": 2, "price": 50, "fees": 0},
            },
            prices={"p": {"2026-01-03": 10.0, "2026-01-05": 12.0}, "q": {"2026-01-03": 40.0}}, last=date(2026, 1, 6),
            depots={"d1": {"name": "A", "owners": ["Anna"]}, "d2": {"name": "B", "owners": ["Ben"]}}, pnl_start="2026-01-03",
        )
        day = lambda key: {d.isoformat(): v for d, v in s[key]}
        self.assertNotIn("2026-01-02", day("portfolio_gain_all"))             # erst ab dem Startdatum
        self.assertEqual(day("portfolio_gain_all")["2026-01-03"], 100.0)     # Start: offen 0, historisch 100
        self.assertEqual(day("portfolio_gain_all")["2026-01-06"], 120.0)     # 100 historisch + 20 offen
        self.assertEqual(day("depotgainall_d1")["2026-01-06"], 120.0)
        self.assertEqual(day("depotgainall_d2")["2026-01-06"], 0.0)
        names = series.stat_names({"d1": {"name": "A", "owners": ["Anna"]}}, {})
        self.assertEqual(names["depotgainall_d1"], "FinanzCheck Gewinn/Verlust seit Kauf A")


class AutoActualSeriesTests(unittest.TestCase):
    def test_monthly_actual_from_auto_and_snapshot(self):
        cats = {"c": {"auto_actual": True}}
        items = {"g": item("income", 3000.0, due_day=1), "e": item("expense", 100.0, due_day=15)}
        s = series.compute_monthly(items, {}, date(2026, 3, 10), cats)
        self.assertEqual([v for _, v in s["actual_income_month"]], [3000.0, 3000.0, 3000.0])
        self.assertEqual([v for _, v in s["actual_expense_month"]], [100.0, 100.0])  # März erst am 15. fällig
        st = store(items=items, categories=cats)
        snap = snapshot.compute(st, date(2026, 3, 10))
        self.assertEqual(snap["actual_income"], 3000.0)
        self.assertEqual(snap["actual_expense"], 0.0)  # automatischer Posten, aber erst am 15. fällig: bisher 0


class PnlStartSeriesTests(unittest.TestCase):
    def test_unrealized_zero_before_start_and_relative_after(self):
        kw = dict(
            accounts={}, balances={}, positions={"p": {"name": "P"}},
            transactions={"t": {"position": "p", "date": "2026-01-01", "side": "buy", "units": 10, "price": 5, "fees": 0}},
            prices={"p": {"2026-01-01": 6.0, "2026-01-03": 10.0, "2026-01-05": 12.0}}, last=date(2026, 1, 5),
        )
        s = series.compute_daily(pnl_start="2026-01-03", **kw)
        unreal = {d.isoformat(): v for d, v in s["portfolio_unrealized"]}
        cost = {d.isoformat(): v for d, v in s["portfolio_cost"]}
        self.assertEqual(unreal["2026-01-02"], 0.0)       # vor dem Start keine Rechnung
        self.assertEqual(unreal["2026-01-03"], 0.0)       # am Starttag neutral
        self.assertEqual(cost["2026-01-05"], 100.0)       # Einstand = 10 Stück x Kurs vom Starttag
        self.assertEqual(unreal["2026-01-05"], 20.0)
        s0 = series.compute_daily(**kw)                   # ohne Startdatum: echte Kosten
        self.assertEqual(s0["portfolio_cost"][-1][1], 50.0)

    def test_snapshot_uses_pnl_start(self):
        st = store(positions={"p": {"name": "P"}},
                   transactions={"t": {"position": "p", "date": "2026-01-01", "side": "buy", "units": 10, "price": 5, "fees": 0}},
                   prices={"p": {"2026-01-10": 10.0, "2026-02-01": 12.0}})
        st.pnl_start = "2026-01-15"
        s = snapshot.compute(st, date(2026, 2, 2))
        self.assertEqual((s["portfolio_cost"], s["portfolio_unrealized"], s["pnl_start"]), (100.0, 20.0, "2026-01-15"))


class AutoZeroTests(unittest.TestCase):
    def test_auto_item_not_yet_due_shows_zero_not_unknown(self):
        cats = {"c": {"auto_actual": True}}
        items = {"r": item("income", 500.0, due_day="end")}
        snap = snapshot.compute(store(items=items, categories=cats), date(2026, 11, 29))
        self.assertEqual(snap["actual_income"], 0.0)
        snap2 = snapshot.compute(store(items=items, categories=cats), date(2026, 11, 30))
        self.assertEqual(snap2["actual_income"], 500.0)

    def test_without_auto_still_unknown(self):
        items = {"r": item("income", 500.0, due_day=1)}
        self.assertIsNone(snapshot.compute(store(items=items), date(2026, 11, 29))["actual_income"])


if __name__ == "__main__":
    unittest.main()
