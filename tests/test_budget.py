"""Tests Budgets und Übertrag (T-020, T-021). Start: python -X utf8 -I tests/test_budget.py"""

import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc14")
pkg.__path__ = [str(base)]
sys.modules["fc14"] = pkg
for name in ("rhythm", "bookings", "budget"):
    spec = importlib.util.spec_from_file_location(f"fc14.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc14.{name}"] = mod
    spec.loader.exec_module(mod)
bg, bk = sys.modules["fc14.budget"], sys.modules["fc14.bookings"]


def cat(**kw):
    return {"name": "Lebensmittel", "direction": "expense", **kw}


def spend(**months):
    return {bk.category_slug("Lebensmittel"): {"name": "Lebensmittel", "months": {k.replace("_", "-"): v for k, v in months.items()}}}


class BudgetTests(unittest.TestCase):
    def test_levels(self):
        c = cat(budget=100.0, budget_from="2026-01")
        self.assertEqual(bg.category_status(c, spend(**{"2026_03": 50.0}), "2026-03")["level"], "ok")
        s = bg.category_status(c, spend(**{"2026_03": 80.0}), "2026-03")
        self.assertEqual((s["level"], s["percent"], s["remaining"]), ("warn", 80.0, 20.0))
        s = bg.category_status(c, spend(**{"2026_03": 100.0}), "2026-03")
        self.assertEqual(s["level"], "warn")  # genau 100 % ist noch nicht überschritten
        s = bg.category_status(c, spend(**{"2026_03": 130.5}), "2026-03")
        self.assertEqual((s["level"], s["remaining"]), ("over", -30.5))

    def test_no_budget_or_not_yet(self):
        self.assertIsNone(bg.category_status(cat(), {}, "2026-03"))
        self.assertIsNone(bg.category_status(cat(budget=0), {}, "2026-03"))
        self.assertIsNone(bg.category_status(cat(budget=50.0, budget_from="2026-05"), {}, "2026-03"))

    def test_carry_over(self):
        c = cat(budget=100.0, budget_from="2026-01", budget_carry=True)
        sp = spend(**{"2026_01": 70.0, "2026_02": 130.0, "2026_03": 10.0})
        self.assertEqual(bg.category_status(c, sp, "2026-02")["carry_in"], 30.0)   # 30 übrig aus Januar
        s = bg.category_status(c, sp, "2026-03")
        self.assertEqual(s["carry_in"], 0.0)  # Februar: 130 verfügbar, 130 ausgegeben -> 0 übrig
        s2 = bg.category_status(c, spend(**{"2026_01": 70.0, "2026_02": 150.0}), "2026-03")
        self.assertEqual(s2["carry_in"], 0.0)  # Überschreitung wird nicht abgezogen
        self.assertEqual(s2["available"], 100.0)

    def test_carry_accumulates_and_off(self):
        sp = spend(**{"2026_01": 0.0, "2026_02": 0.0})
        self.assertEqual(bg.category_status(cat(budget=100.0, budget_from="2026-01", budget_carry=True), sp, "2026-03")["available"], 300.0)
        self.assertEqual(bg.category_status(cat(budget=100.0, budget_from="2026-01"), sp, "2026-03")["available"], 100.0)

    def test_status_list_sorted_and_history(self):
        cats = {"a": cat(budget=100.0, budget_from="2026-01"), "b": {"name": "Freizeit", "direction": "expense", "budget": 50.0, "budget_from": "2026-01"},
                "c": {"name": "Gehalt", "direction": "income", "budget": 10.0}, "d": cat(name="Alt", budget=5.0, archived=True)}
        sp = {**spend(**{"2026_03": 20.0}), bk.category_slug("Freizeit"): {"name": "Freizeit", "months": {"2026-03": 60.0}}}
        r = bg.status(cats, sp, "2026-03", months=3)
        self.assertEqual([x["id"] for x in r], ["b", "a"])  # überschrittene zuerst, Einnahmen/archiviert fehlen
        self.assertEqual([h["month"] for h in r[0]["history"]], ["2026-01", "2026-02", "2026-03"])
        self.assertEqual(r[1]["history"][-1]["spent"], 20.0)

    def test_ignores_other_category_and_year_boundary(self):
        c = cat(budget=100.0, budget_from="2025-11", budget_carry=True)
        sp = spend(**{"2025_11": 40.0, "2025_12": 40.0})
        self.assertEqual(bg.category_status(c, sp, "2026-01")["carry_in"], 120.0)  # 60 + (160-40)=120


if __name__ == "__main__":
    unittest.main()
