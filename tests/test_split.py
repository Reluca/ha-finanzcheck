"""Tests Buchung aufteilen (T-065). Start: python -X utf8 -I tests/test_split.py"""

import ast
import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc9")
pkg.__path__ = [str(base)]
sys.modules["fc9"] = pkg
for name in ("rhythm", "bookings", "dataexport", "migrations", "restore"):
    spec = importlib.util.spec_from_file_location(f"fc9.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc9.{name}"] = mod
    spec.loader.exec_module(mod)
bk, dx, rs = sys.modules["fc9.bookings"], sys.modules["fc9.dataexport"], sys.modules["fc9.restore"]

CATS = {"food": {"name": "Lebensmittel", "direction": "expense"}, "drug": {"name": "Drogerie", "direction": "expense"},
        "gift": {"name": "Geschenke", "direction": "expense"}, "inc": {"name": "Gehalt", "direction": "income"}}


def b_(**kw):
    base_ = {"date": "2026-03-10", "valuta": "2026-03-10", "amount": -100.0, "type": "Kartenzahlung", "counterparty": "Markt", "purpose": "",
             "iban": None, "key": "k", "source": "bank", "kind": "normal", "category": "food", "item": None, "locked": False}
    base_.update(kw)
    return base_


def split(b, parts):
    out = bk.plan_split(b, parts, CATS)
    b2 = {**b, "splits": out, "category": None, "item": None, "locked": True, "rule": "aufgeteilt"}
    return b2


class Plan(unittest.TestCase):
    def test_ok_and_ids(self):
        p = bk.plan_split(b_(), [{"category": "food", "amount": -60.0}, {"category": "drug", "amount": -40.0, "note": "Shampoo"}], CATS)
        self.assertEqual([x["id"] for x in p], ["s1", "s2"])
        self.assertEqual(p[1]["note"], "Shampoo")

    def test_sum_in_cents(self):
        # 0,10 + 0,20 gegen 0,30: Fließkomma darf nicht stören
        b = b_(amount=-0.30)
        bk.plan_split(b, [{"category": "food", "amount": -0.10}, {"category": "drug", "amount": -0.20}], CATS)
        with self.assertRaises(ValueError) as cm:
            bk.plan_split(b, [{"category": "food", "amount": -0.10}, {"category": "drug", "amount": -0.21}], CATS)
        self.assertIn("Differenz", str(cm.exception))

    def test_rejections(self):
        two = [{"category": "food", "amount": -50.0}, {"category": "drug", "amount": -50.0}]
        for b, parts, text in [
            (b_(kind="transfer"), two, "Umbuchungen"), (b_(item="i1"), two, "Fixposten"),
            (b_(), two[:1], "mindestens 2"), (b_(), [{"category": "food", "amount": -100.0}] * 21, "Höchstens 20"),
            (b_(), [{"category": "food", "amount": -100.0}, {"category": "drug", "amount": 0.0}], "nicht 0"),
            (b_(), [{"category": "food", "amount": -50.0}, {"category": "nix", "amount": -50.0}], "Kategorie unbekannt"),
            (b_(), [{"category": "food", "amount": -50.0}, {"category": "drug", "amount": -40.0}], "statt"),
        ]:
            with self.assertRaises(ValueError, msg=text) as cm:
                bk.plan_split(b, parts, CATS)
            self.assertIn(text, str(cm.exception))

    def test_mixed_signs_allowed(self):  # Rabatt/Pfand: -120 und +20 ergeben -100
        p = bk.plan_split(b_(), [{"category": "food", "amount": -120.0}, {"category": "drug", "amount": 20.0}], CATS)
        self.assertEqual(sum(x["amount"] for x in p), -100.0)

    def test_twenty_parts(self):
        bk.plan_split(b_(amount=-20.0), [{"category": "food", "amount": -1.0}] * 20, CATS)

    def test_income_splittable(self):
        bk.plan_split(b_(amount=300.0, category="inc"), [{"category": "inc", "amount": 200.0}, {"category": "food", "amount": 100.0}], CATS)


class Shares(unittest.TestCase):
    def test_without_split_one_share(self):
        self.assertEqual(bk.booking_shares(b_()), [{"amount": -100.0, "category": "food", "item": None}])

    def test_with_split(self):
        s = bk.booking_shares(split(b_(), [{"category": "food", "amount": -60.0}, {"category": "drug", "amount": -40.0}]))
        self.assertEqual([(x["category"], x["amount"]) for x in s], [("food", -60.0), ("drug", -40.0)])


class Evaluation(unittest.TestCase):
    def setUp(self):
        self.plain = {"1": b_(), "2": b_(date="2026-03-11", amount=-20.0, category="drug"), "3": b_(date="2026-03-12", amount=500.0, category="inc"),
                      "4": b_(date="2026-04-01", amount=-7.0)}
        self.parts = [{"category": "food", "amount": -60.0}, {"category": "drug", "amount": -40.0}]
        self.splitted = {**self.plain, "1": split(self.plain["1"], self.parts)}

    def test_month_total_unchanged(self):
        a, b = bk.month_overview(self.plain, "2026-03"), bk.month_overview(self.splitted, "2026-03")
        for k in ("variable_expense", "other_income", "expense_total", "income_total", "balance", "count"):
            self.assertEqual(a[k], b[k], k)
        self.assertEqual(sum(v["sum"] for k, v in b["by_category"].items() if k != "inc"), 120.0)

    def test_by_category_uses_parts(self):
        ov = bk.month_overview(self.splitted, "2026-03")
        self.assertEqual(ov["by_category"]["food"], {"sum": 60.0, "count": 1})
        self.assertEqual(ov["by_category"]["drug"], {"sum": 60.0, "count": 2})  # 40 aus dem Teil + 20 eigener Umsatz
        self.assertEqual(ov["unassigned"], 0)

    def test_spending_by_category_month(self):
        a, b = bk.spending_by_category_month(self.plain, CATS), bk.spending_by_category_month(self.splitted, CATS)
        self.assertEqual(sum(sum(e["months"].values()) for e in a.values()), sum(sum(e["months"].values()) for e in b.values()))
        self.assertEqual(b["lebensmittel"]["months"], {"2026-03": 60.0, "2026-04": 7.0})
        self.assertEqual(b["drogerie"]["months"], {"2026-03": 60.0})

    def test_mixed_signs_reduce_category(self):
        bks = {"1": split(b_(), [{"category": "food", "amount": -120.0}, {"category": "drug", "amount": 20.0}])}
        cm = bk.spending_by_category_month(bks, CATS)
        self.assertEqual((cm["lebensmittel"]["months"], cm["drogerie"]["months"]), ({"2026-03": 120.0}, {"2026-03": -20.0}))
        ov = bk.month_overview(bks, "2026-03")
        self.assertEqual((ov["variable_expense"], ov["by_category"]["drug"]["sum"]), (100.0, -20.0))

    def test_income_split(self):
        bks = {"1": split(b_(amount=300.0, category="inc"), [{"category": "inc", "amount": 200.0}, {"category": "food", "amount": 100.0}])}
        ov = bk.month_overview(bks, "2026-03")
        self.assertEqual(ov["other_income"], 300.0)
        self.assertEqual(ov["income_by_source"]["cat:inc"]["sum"], 200.0)
        self.assertEqual(ov["income_by_source"]["cat:food"]["sum"], 100.0)

    def test_variable_expense_by_month_keeps_total(self):
        self.assertEqual(bk.variable_expense_by_month(self.splitted), bk.variable_expense_by_month(self.plain))


class Interaction(unittest.TestCase):
    ITEMS: dict = {}

    def test_reclassify_never_touches_split(self):
        bks = {"1": split(b_(counterparty="Edeka"), [{"category": "drug", "amount": -50.0}, {"category": "gift", "amount": -50.0}])}
        before = repr(bks)
        res = bk.reclassify(bks, {}, {}, {}, lambda n: "food")
        self.assertEqual((res["geaendert"], repr(bks)), (0, before))
        self.assertEqual(bk.reclassify_plan(bks, {}, {}, {}, lambda n: "food"), [])

    def test_no_suggestion_for_split(self):
        bks = {"1": split(b_(), [{"category": "food", "amount": -50.0}, {"category": "drug", "amount": -50.0}]), "2": b_(date="2026-03-12")}
        self.assertIsNone(bk.suggest_rule(bks, {}, "1"))

    def test_import_merge_keeps_split(self):
        manual = split(b_(source="manual", key=None, date="2026-03-10", counterparty="Einkauf"),
                       [{"category": "food", "amount": -60.0}, {"category": "drug", "amount": -40.0}])
        new = [{"date": "2026-03-11", "valuta": "2026-03-11", "amount": -100.0, "type": "Kartenzahlung", "counterparty": "Markt", "purpose": "", "iban": None, "key": "bank1"}]
        plan = bk.plan_import({"m": manual}, new, {}, {}, {}, lambda n: "food")
        rec = plan["add"][0]
        self.assertEqual(plan["remove"], ["m"])
        self.assertEqual([p["category"] for p in rec["splits"]], ["food", "drug"])
        self.assertEqual((rec["category"], rec["locked"]), (None, True))
        ov = bk.month_overview({"x": rec}, "2026-03")
        self.assertEqual(ov["by_category"]["drug"]["sum"], 40.0)


class Export(unittest.TestCase):
    def test_parts_csv_and_json(self):
        data = {"bookings": {"b1": split(b_(), [{"category": "food", "amount": -60.0}, {"category": "drug", "amount": -40.0, "note": "x"}]), "b2": b_()}}
        tables = dx.build_tables(data)
        header, rows = tables["buchungsteile"]
        self.assertEqual(header, ["booking", "id", "amount", "category", "note", "item", "contract"])
        self.assertEqual(rows, [["b1", "s1", -60.0, "food", "", "", ""], ["b1", "s2", -40.0, "drug", "x", "", ""]])
        import io, json, zipfile
        z = zipfile.ZipFile(io.BytesIO(dx.build_zip(data, "2026-12-05T10:00:00+01:00", "x")))
        self.assertIn("csv/buchungsteile.csv", z.namelist())
        doc = json.loads(z.read("finanzcheck.json"))
        self.assertEqual(len(doc["data"]["bookings"]["b1"]["splits"]), 2)


class RoundTrip(unittest.TestCase):
    def test_export_restore_keeps_splits(self):
        b1 = split(b_(), [{"category": "food", "amount": -60.0}, {"category": "drug", "amount": -40.0}])
        data = {"schema_version": 1, "bookings": {"b1": b1}, "categories": CATS}
        res = rs.read_export(dx.build_zip(data, "2026-12-05T10:00:00+01:00", "x"))
        self.assertEqual(res["data"]["bookings"]["b1"]["splits"], b1["splits"])
        self.assertEqual(bk.month_overview(res["data"]["bookings"], "2026-03")["by_category"]["food"]["sum"], 60.0)


class SourceScan(unittest.TestCase):
    def test_aggregations_read_categories_only_via_shares(self):
        """Quelltext-Scan: die Auswertungen greifen nicht direkt auf die Kategorie des Umsatzes zu."""
        tree = ast.parse((base / "bookings.py").read_text(encoding="utf-8"))
        funcs = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        for name, allowed in (("month_overview", 1), ("spending_by_category_month", 0)):  # month_overview: nur die Prüfung "ohne Kategorie" (nicht bei Aufteilung)
            src = ast.unparse(funcs[name]).replace('"', "'")
            self.assertEqual(src.count("b.get('category')") + src.count("b['category']"), allowed, name)
            self.assertIn("booking_shares(b)", src, name)
        self.assertIn("not b.get('splits') and", ast.unparse(funcs["month_overview"]).replace('"', "'"))

if __name__ == "__main__":
    unittest.main()
