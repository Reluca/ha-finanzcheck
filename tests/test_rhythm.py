"""Tests für die HA-freie Rhythmus-/Betragslogik. Start: python -I tests/test_rhythm.py"""

import importlib.util
import pathlib
import unittest
from datetime import date

path = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck" / "rhythm.py"
spec = importlib.util.spec_from_file_location("rhythm", path)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


def item(rhythm, amounts, **kw):
    return {"name": "x", "category": "c", "direction": "expense", "rhythm": rhythm, "amounts": amounts, **kw}


class RhythmTests(unittest.TestCase):
    def test_monthly(self):
        self.assertTrue(r.is_due({"every": 1}, "2026-05"))

    def test_quarterly_from(self):
        rh = {"every": 3, "from": "2026-02"}
        due = [m for m in range(1, 13) if r.is_due(rh, f"2026-{m:02d}")]
        self.assertEqual(due, [2, 5, 8, 11])
        self.assertFalse(r.is_due(rh, "2026-01"))

    def test_yearly_across_years(self):
        rh = {"every": 12, "from": "2025-10"}
        self.assertTrue(r.is_due(rh, "2026-10"))
        self.assertFalse(r.is_due(rh, "2026-11"))
        self.assertFalse(r.is_due(rh, "2024-10"))

    def test_month_list_abfall(self):
        rh = {"months": [2, 5, 8, 11]}
        self.assertTrue(r.is_due(rh, "2027-08"))
        self.assertFalse(r.is_due(rh, "2027-09"))

    def test_every_needs_from(self):
        with self.assertRaises(ValueError):
            r.is_due({"every": 6}, "2026-01")

    def test_amount_history_keeps_past(self):
        it = item({"every": 1}, [{"from": "2025-01", "amount": 37.46}, {"from": "2026-01", "amount": 41.37}])
        self.assertIsNone(r.amount_for(it, "2024-12"))
        self.assertEqual(r.amount_for(it, "2025-12"), 37.46)
        self.assertEqual(r.amount_for(it, "2026-03"), 41.37)

    def test_active_window_and_archive(self):
        it = item({"every": 1}, [{"from": "2026-01", "amount": 10}], start="2026-03", end="2026-06")
        self.assertEqual(r.planned(it, "2026-02"), 0.0)
        self.assertEqual(r.planned(it, "2026-04"), 10.0)
        self.assertEqual(r.planned(it, "2026-07"), 0.0)
        it["archived"] = True
        self.assertEqual(r.planned(it, "2026-04"), 0.0)

    def test_month_summary_plan_vs_actual(self):
        items = {
            "a": item({"every": 1}, [{"from": "2026-01", "amount": 156}]),
            "b": item({"months": [2]}, [{"from": "2026-01", "amount": 70.2}]),
            "inc": item({"every": 1}, [{"from": "2026-01", "amount": 1000}], direction="income"),
        }
        s = r.month_summary(items, {"a|2026-01": 170.0}, "2026-01")
        self.assertEqual(s["totals"]["expense"], {"plan": 156.0, "actual": 170.0})
        self.assertEqual(s["totals"]["income"]["plan"], 1000.0)
        s2 = r.month_summary(items, {}, "2026-02")
        self.assertEqual(s2["totals"]["expense"]["plan"], 226.2)


class DueDayTests(unittest.TestCase):
    def test_due_day_in_month_rows(self):
        items = {"a": item({"every": 1}, [{"from": "2026-01", "amount": 10}], due_day="end")}
        rows = r.month_summary(items, {}, "2026-03")["items"]
        self.assertEqual(rows[0]["due_day"], "end")


class AutoActualTests(unittest.TestCase):
    def inc(self, **kw):
        return {"i": item({"every": 1}, [{"from": "2026-01", "amount": 1000}], direction="income", due_day=25, **kw)}

    def test_due_date(self):
        self.assertEqual(r.due_date("2026-02", "end"), date(2026, 2, 28))
        self.assertEqual(r.due_date("2026-11", 25), date(2026, 11, 25))
        self.assertEqual(r.due_date("2026-11", None), date(2026, 11, 1))
        self.assertEqual(r.due_date("2026-02", 31), date(2026, 2, 28))

    def test_category_auto_only_from_due_day(self):
        cats = {"c": {"auto_actual": True}}
        before = r.month_summary(self.inc(), {}, "2026-11", date(2026, 11, 24), cats)
        after = r.month_summary(self.inc(), {}, "2026-11", date(2026, 11, 25), cats)
        self.assertIsNone(before["items"][0]["actual"])
        self.assertEqual(before["totals"]["income"]["actual"], 0.0)
        self.assertEqual(after["items"][0]["actual"], 1000.0)
        self.assertTrue(after["items"][0]["actual_auto"])
        self.assertEqual(after["totals"]["income"], {"plan": 1000.0, "actual": 1000.0})

    def test_manual_actual_wins(self):
        cats = {"c": {"auto_actual": True}}
        out = r.month_summary(self.inc(), {"i|2026-11": 950.0}, "2026-11", date(2026, 11, 30), cats)
        self.assertEqual(out["items"][0]["actual"], 950.0)
        self.assertFalse(out["items"][0]["actual_auto"])

    def test_item_setting_beats_category(self):
        yes_cat, no_cat = {"c": {"auto_actual": True}}, {"c": {"auto_actual": False}}
        t = date(2026, 11, 30)
        self.assertIsNone(r.month_summary(self.inc(auto_actual=False), {}, "2026-11", t, yes_cat)["items"][0]["actual"])
        self.assertEqual(r.month_summary(self.inc(auto_actual=True), {}, "2026-11", t, no_cat)["items"][0]["actual"], 1000.0)
        self.assertEqual(r.month_summary(self.inc(auto_actual=None), {}, "2026-11", t, yes_cat)["items"][0]["actual"], 1000.0)

    def test_no_today_means_no_auto_and_future_month_open(self):
        cats = {"c": {"auto_actual": True}}
        self.assertIsNone(r.month_summary(self.inc(), {}, "2026-11", None, cats)["items"][0]["actual"])
        self.assertIsNone(r.month_summary(self.inc(), {}, "2026-12", date(2026, 11, 30), cats)["items"][0]["actual"])


class AlignAmountTests(unittest.TestCase):
    def test_earlier_start_pulls_first_amount(self):
        it = item({"every": 1}, [{"from": "2026-11", "amount": 3950.0}], start="2026-11")
        self.assertEqual(r.planned(it, "2026-02"), 0.0)           # so war es: Januar bis Oktober wurden mit 0 geplant
        it["start"] = "2026-01"
        r.align_first_amount(it, "2026-01")
        self.assertEqual(it["amounts"][0]["from"], "2026-01")
        self.assertEqual(r.planned(it, "2026-02"), 3950.0)

    def test_later_start_keeps_amounts(self):
        it = item({"every": 1}, [{"from": "2026-01", "amount": 10.0}, {"from": "2026-07", "amount": 12.0}])
        r.align_first_amount(it, "2026-03")
        self.assertEqual([a["from"] for a in it["amounts"]], ["2026-01", "2026-07"])


if __name__ == "__main__":
    unittest.main()
