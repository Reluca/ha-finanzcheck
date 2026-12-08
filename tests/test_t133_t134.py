"""Statistik-Reihen für Budgets (T-133) und Anlageklassen (T-134), erfundene Werte.

Start: python -X utf8 -I tests/test_t133_t134.py
"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fci133")
pkg.__path__ = [str(base)]
sys.modules["fci133"] = pkg
for name in ("const", "migrations", "rhythm", "depot", "accounts", "bookings", "budget", "series"):
    spec = importlib.util.spec_from_file_location(f"fci133.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fci133.{name}"] = mod
    spec.loader.exec_module(mod)
bg, bk, series = sys.modules["fci133.budget"], sys.modules["fci133.bookings"], sys.modules["fci133.series"]

TODAY = date(2026, 4, 15)


def spend(name, **months):
    return {bk.category_slug(name): {"name": name, "months": {k.replace("_", "-"): v for k, v in months.items()}}}


class BudgetSeries(unittest.TestCase):
    def test_ohne_uebertrag_jeden_monat_das_budget(self):
        cats = {"c": {"name": "Lebensmittel", "direction": "expense", "budget": 300.0, "budget_from": "2026-02"}}
        out = bg.month_series(cats, spend("Lebensmittel", **{"2026_02": 250.0}), TODAY)
        self.assertEqual(out["lebensmittel"]["months"], {"2026-02": 300.0, "2026-03": 300.0, "2026-04": 300.0})
        self.assertEqual(out["lebensmittel"]["name"], "Lebensmittel")

    def test_mit_uebertrag_wie_category_status(self):
        cat = {"name": "Lebensmittel", "direction": "expense", "budget": 300.0, "budget_carry": True, "budget_from": "2026-01"}
        sp = spend("Lebensmittel", **{"2026_01": 250.0, "2026_02": 400.0, "2026_03": 100.0})
        out = bg.month_series({"c": cat}, sp, TODAY)["lebensmittel"]["months"]
        # Jan: 300, Übertrag 50; Feb: 350 (400 ausgegeben, Überschreitung wird nicht abgezogen); Mär: 300; Apr: 300 + 200
        self.assertEqual(out, {"2026-01": 300.0, "2026-02": 350.0, "2026-03": 300.0, "2026-04": 500.0})
        for ym, avail in out.items():  # identisch mit der Rechnung der Oberfläche
            self.assertEqual(bg.category_status(cat, sp, ym)["available"], avail)

    def test_budgetbeginn_vor_dem_ersten_monat_nichts(self):
        cats = {"c": {"name": "X", "direction": "expense", "budget": 10.0, "budget_from": "2026-03"}}
        self.assertEqual(sorted(bg.month_series(cats, {}, TODAY)["x"]["months"]), ["2026-03", "2026-04"])
        cats = {"c": {"name": "X", "direction": "expense", "budget": 10.0, "budget_from": "2026-06"}}
        self.assertEqual(bg.month_series(cats, {}, TODAY), {})  # Budget gilt erst ab einem künftigen Monat

    def test_ohne_budget_from_ab_erster_ausgabe(self):
        cats = {"c": {"name": "Lebensmittel", "direction": "expense", "budget": 100.0}}
        out = bg.month_series(cats, spend("Lebensmittel", **{"2026_02": 5.0}), TODAY)["lebensmittel"]["months"]
        self.assertEqual(sorted(out), ["2026-02", "2026-03", "2026-04"])
        self.assertEqual(sorted(bg.month_series(cats, {}, TODAY)["lebensmittel"]["months"]), ["2026-04"])  # ohne Ausgaben nur der laufende Monat

    def test_nur_aktive_ausgabenkategorien_mit_budget(self):
        cats = {
            "a": {"name": "Archiv", "direction": "expense", "budget": 10.0, "archived": True},
            "i": {"name": "Gehalt", "direction": "income", "budget": 10.0},
            "n": {"name": "Ohne", "direction": "expense"},
            "z": {"name": "Null", "direction": "expense", "budget": 0},
            "ok": {"name": "Gut", "direction": "expense", "budget": 10.0},
        }
        self.assertEqual(set(bg.month_series(cats, {}, TODAY)), {"gut"})

    def test_namen_und_monatsreihe(self):
        cats = {"c": {"name": "Baumarkt und Garten", "direction": "expense", "budget": 80.0, "budget_from": "2026-03"}}
        bm = bg.month_series(cats, {}, TODAY)
        self.assertEqual(bg.month_series_names(bm), {"budget_baumarkt_und_garten_month": "FinanzCheck Budget: Baumarkt und Garten"})
        s = series.compute_monthly({}, {}, TODAY, budget_month=bm)
        self.assertEqual(s["budget_baumarkt_und_garten_month"], [(date(2026, 3, 1), 80.0), (date(2026, 4, 1), 80.0)])
        # derselbe Namensteil wie die Ausgaben-Reihe cat_<slug>_month
        cm = spend("Baumarkt und Garten", **{"2026_03": 20.0})
        s = series.compute_monthly({}, {}, TODAY, category_month=cm, budget_month=bm)
        self.assertIn("cat_baumarkt_und_garten_month", s)
        self.assertEqual(s["cat_baumarkt_und_garten_month"][0], (date(2026, 3, 1), 20.0))

    def test_neuaufbau_gleiche_punkte(self):
        cats = {"c": {"name": "X", "direction": "expense", "budget": 10.0, "budget_from": "2026-03"}}
        a = series.compute_monthly({}, {}, TODAY, budget_month=bg.month_series(cats, {}, TODAY))
        b = series.compute_monthly({}, {}, TODAY, budget_month=bg.month_series(cats, {}, TODAY))
        self.assertEqual(a, b)
        self.assertEqual(len({d for d, _ in a["budget_x_month"]}), len(a["budget_x_month"]))  # je Monat genau ein Punkt

    def test_zukuenftige_monate_nicht_in_reihe(self):
        bm = {"x": {"name": "X", "months": {"2026-04": 1.0, "2026-05": 2.0}}}
        self.assertEqual(series.compute_monthly({}, {}, TODAY, budget_month=bm)["budget_x_month"], [(date(2026, 4, 1), 1.0)])


def tx(pid, d, units, price):
    return {"position": pid, "date": d, "side": "buy", "units": units, "price": price, "fees": 0}


class ClassSeries(unittest.TestCase):
    def setUp(self):
        self.positions = {
            "p1": {"name": "A", "depot": "d1", "asset_class": "Aktien"},
            "p2": {"name": "B", "depot": "d1", "asset_class": "aktien "},      # gleicher Slug, andere Schreibweise
            "p3": {"name": "C", "depot": "d1", "asset_class": "Anleihen"},
            "p4": {"name": "D", "depot": "d1"},                                  # ohne Anlageklasse
            "p5": {"name": "E", "depot": "d1", "asset_class": "Gold", "archived": True},
        }
        self.tx = {
            "t1": tx("p1", "2026-01-02", 10, 5), "t2": tx("p2", "2026-01-02", 4, 5), "t3": tx("p3", "2026-01-03", 2, 50),
            "t4": tx("p4", "2026-01-02", 1, 30), "t5": tx("p5", "2026-01-02", 1, 999),
        }
        self.prices = {"p1": {"2026-01-02": 6.0}, "p2": {"2026-01-02": 7.5}, "p3": {"2026-01-03": 55.0}, "p4": {"2026-01-02": 31.0}, "p5": {"2026-01-02": 999.0}}
        self.s = series.compute_daily({}, {}, self.positions, self.tx, self.prices, date(2026, 1, 4), {"d1": {"name": "D", "owners": ["Anna"]}})

    def test_reihen_je_klasse(self):
        self.assertEqual(sorted(k for k in self.s if k.startswith("class_")), ["class_aktien", "class_anleihen", "class_ohne_anlageklasse"])
        self.assertEqual(self.s["class_aktien"][-1][1], 10 * 6.0 + 4 * 7.5)
        self.assertEqual(self.s["class_anleihen"][-1][1], 2 * 55.0)
        self.assertEqual(self.s["class_ohne_anlageklasse"][-1][1], 31.0)

    def test_summe_der_klassen_ist_depotwert(self):
        for i, (_, v) in enumerate(self.s["portfolio_value"]):
            total = sum(self.s[k][i][1] for k in self.s if k.startswith("class_"))
            self.assertAlmostEqual(total, v, places=2)
        self.assertEqual(self.s["portfolio_value"][-1][1], 90.0 + 2 * 55.0 + 31.0)

    def test_klasse_vor_dem_kauf_ist_null(self):
        self.assertEqual(self.s["class_anleihen"][0], (date(2026, 1, 2), 0.0))  # Tag vor dem ersten Kauf der Klasse
        self.assertEqual(len(self.s["class_anleihen"]), len(self.s["portfolio_value"]))

    def test_archivierte_positionen_zaehlen_nicht(self):
        self.assertNotIn("class_gold", self.s)
        self.assertEqual(series.class_slugs(self.positions), {"aktien": "Aktien", "anleihen": "Anleihen", "ohne_anlageklasse": "Ohne Anlageklasse"})

    def test_namen(self):
        names = series.stat_names({}, {}, self.positions)
        self.assertEqual(names["class_aktien"], "FinanzCheck Anlageklasse Aktien")
        self.assertEqual(names["class_ohne_anlageklasse"], "FinanzCheck Anlageklasse Ohne Anlageklasse")
        self.assertNotIn("class_gold", names)
        self.assertNotIn("class_aktien", series.stat_names({}, {}))  # alter Aufruf ohne Positionen bleibt gültig

    def test_ohne_positionen_keine_klassenreihen(self):
        s = series.compute_daily({"a": {"name": "S"}}, {"a": {"2026-01-01": 5.0}}, {}, {}, {}, date(2026, 1, 3))
        self.assertFalse([k for k in s if k.startswith("class_")])

    def test_neuaufbau_ein_punkt_je_tag(self):
        days = [d for d, _ in self.s["class_aktien"]]
        self.assertEqual(len(days), len(set(days)))


class Verdrahtung(unittest.TestCase):
    def test_stats_nutzt_die_reihen(self):
        src = (base / "stats.py").read_text(encoding="utf-8")
        self.assertIn("budget.month_series(store.categories, cat_month, today)", src)
        self.assertIn("budget_month,", src)
        self.assertIn("series.stat_names(store.depots, store.accounts, store.positions)", src)
        self.assertIn("budget.month_series_names(budget_month)", src)


if __name__ == "__main__":
    unittest.main()
