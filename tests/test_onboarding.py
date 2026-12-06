"""Tests der Einrichtungshilfe (Starterpaket, Demo-Daten, Checkliste) mit dem echten FinanzStore und Attrappen für Home Assistant.

Start: python -X utf8 -I tests/test_onboarding.py
"""

import copy
import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date
from unittest.mock import MagicMock

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"


class _Stub(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        value = MagicMock(name=f"{self.__name__}.{name}")
        setattr(self, name, value)
        return value


class _Finder:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in ("homeassistant", "voluptuous"):
            return importlib.util.spec_from_loader(name, self)
        return None

    def create_module(self, spec):
        m = _Stub(spec.name)
        m.__path__ = []
        return m

    def exec_module(self, module):
        pass


sys.meta_path.insert(0, _Finder())
pkg = types.ModuleType("fco")
pkg.__path__ = [str(base)]
sys.modules["fco"] = pkg
for name in ("const", "migrations", "rhythm", "depot", "accounts", "bookings", "series", "snapshot", "onboarding", "paneldata", "store"):
    spec = importlib.util.spec_from_file_location(f"fco.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fco.{name}"] = mod
    spec.loader.exec_module(mod)
ob, bk, paneldata, FinanzStore = sys.modules["fco.onboarding"], sys.modules["fco.bookings"], sys.modules["fco.paneldata"], sys.modules["fco.store"].FinanzStore

TODAY = date(2026, 12, 1)


def new_store() -> "FinanzStore":
    s = FinanzStore(MagicMock())
    s.settings["pnl_start"] = TODAY.isoformat()  # wie ensure_default_pnl_start beim Start
    return s


class StarterTest(unittest.TestCase):
    def test_starter_pack_creates_all_once(self):
        s = new_store()
        self.assertTrue(ob.is_empty(s))
        r = ob.apply_starter(s)
        self.assertEqual(r["angelegt"], len(bk.CATEGORIES))
        self.assertEqual(len(s.categories), len(bk.CATEGORIES))
        r2 = ob.apply_starter(s)  # zweimal: nichts doppelt
        self.assertEqual(r2, {"angelegt": 0, "vorhanden": len(bk.CATEGORIES)})
        self.assertEqual(len(s.categories), len(bk.CATEGORIES))
        self.assertFalse(ob.is_empty(s))

    def test_starter_contains_rent_and_utilities(self):
        """T-061: Miete und Nebenkosten stehen im Starterpaket, deutsch und englisch (ohne Doppelte)."""
        s = new_store()
        ob.apply_starter(s)
        names = {c["name"] for c in s.categories.values()}
        self.assertTrue({"Miete", "Nebenkosten"} <= names)
        e = new_store()
        ob.apply_starter(e, language="en")
        self.assertTrue({"Rent", "Utilities and service charges"} <= {c["name"] for c in e.categories.values()})
        e.category_by_name("Miete")  # deutscher Name findet die englische Kategorie
        self.assertEqual(len(e.categories), len(bk.CATEGORIES))
        self.assertEqual(ob.apply_starter(e)["angelegt"], 0)

    def test_starter_subset_and_unknown(self):
        s = new_store()
        self.assertEqual(ob.apply_starter(s, ["Gehalt", "Lebensmittel"])["angelegt"], 2)
        with self.assertRaises(ValueError):
            ob.apply_starter(s, ["Gibt es nicht"])
        self.assertEqual(len(s.categories), 2)

    def test_existing_category_is_reused(self):
        s = new_store()
        s.add_category(name="lebensmittel", direction="expense")
        r = ob.apply_starter(s, ["Lebensmittel"])
        self.assertEqual(r["angelegt"], 0)
        self.assertEqual(len(s.categories), 1)


class StatusTest(unittest.TestCase):
    def test_checklist_follows_data(self):
        s = new_store()
        st = ob.status(s)
        self.assertTrue(st["empty"])
        self.assertFalse(any(x["done"] for x in st["steps"]))
        ob.apply_starter(s, ["Gehalt"])
        s.add_account(name="Konto")
        done = {x["key"]: x["done"] for x in ob.status(s)["steps"]}
        self.assertTrue(done["categories"] and done["accounts"])
        self.assertFalse(done["items"] or done["bookings"] or done["depot"] or done["prices"])
        self.assertFalse(ob.status(s)["empty"])

    def test_dismiss(self):
        s = new_store()
        self.assertFalse(ob.status(s)["dismissed"])
        ob.dismiss(s)
        self.assertTrue(ob.status(s)["dismissed"])
        ob.dismiss(s, False)
        self.assertFalse(ob.status(s)["dismissed"])


class DemoTest(unittest.TestCase):
    def test_demo_loads_and_panel_data_builds(self):
        s = new_store()
        r = ob.apply_demo(s, TODAY)
        self.assertGreater(r["items"], 2)
        self.assertGreater(r["bookings"], 3)
        self.assertTrue(ob.demo_active(s))
        data = paneldata.build_data(s, "2026-12", TODAY)
        self.assertTrue(data["onboarding"]["demo"])
        self.assertFalse(data["onboarding"]["empty"])
        self.assertGreater(data["snapshot"]["net_worth"], 0)
        self.assertGreater(data["portfolio"]["totals"]["value"], 0)
        self.assertEqual(len(data["history"]["net_worth"]) > 10, True)
        for b in s.bookings.values():  # jede Demo-Buchung hat eine existierende Kategorie (aufgeteilte je Teil)
            for c in ([sp["category"] for sp in b["splits"]] if b.get("splits") else [b["category"]]):
                self.assertIn(c, s.categories)

    def test_demo_remove_restores_exactly(self):
        s = new_store()
        before = copy.deepcopy(s._as_dict())
        ob.apply_demo(s, TODAY)
        self.assertNotEqual(s._as_dict(), before)
        ob.remove_demo(s)
        self.assertEqual(s._as_dict(), before)
        self.assertTrue(ob.is_empty(s))
        self.assertEqual(s.pnl_start, TODAY.isoformat())

    def test_demo_remove_keeps_own_data(self):
        s = new_store()
        ob.apply_demo(s, TODAY)
        own_cat = s.add_category(name="Eigene Kategorie", direction="expense")
        own_acc = s.add_account(name="Mein Konto")
        s.set_balance(own_acc, "2026-12-01", 123.0)
        ob.remove_demo(s)
        self.assertEqual(list(s.categories), [own_cat])
        self.assertEqual(list(s.accounts), [own_acc])
        self.assertEqual(s.balances, {own_acc: {"2026-12-01": 123.0}})
        self.assertFalse(s.items or s.bookings or s.positions or s.transactions or s.depots or s.prices or s.actuals)

    def test_demo_needs_empty_install(self):
        s = new_store()
        s.add_account(name="Echtes Konto")
        with self.assertRaises(ValueError):
            ob.apply_demo(s, TODAY)
        self.assertFalse(ob.demo_active(s))
        self.assertEqual(len(s.accounts), 1)

    def test_demo_twice_and_remove_without_demo(self):
        s = new_store()
        ob.apply_demo(s, TODAY)
        with self.assertRaises(ValueError):
            ob.apply_demo(s, TODAY)
        ob.remove_demo(s)
        with self.assertRaises(ValueError):
            ob.remove_demo(s)

    def test_demo_has_no_isin_so_no_internet_lookup(self):
        s = new_store()
        ob.apply_demo(s, TODAY)
        self.assertTrue(all(not p.get("isin") for p in s.positions.values()))

    def test_pnl_start_restored_when_none(self):
        s = FinanzStore(MagicMock())
        ob.apply_demo(s, TODAY)
        self.assertIsNotNone(s.pnl_start)
        ob.remove_demo(s)
        self.assertIsNone(s.pnl_start)


class DemoContentTest(unittest.TestCase):
    """T-095: die Demo-Daten decken das Jahr ab und füllen jeden Reiter und Dialog."""

    def setUp(self):
        self.s = new_store()
        ob.apply_demo(self.s, TODAY)

    def test_whole_year_two_accounts_and_loan(self):
        s = self.s
        months = {b["date"][:7] for b in s.bookings.values()}
        self.assertEqual(months, {f"2026-{m:02d}" for m in range(1, 13)})
        accs = {a["name"]: aid for aid, a in s.accounts.items()}
        self.assertEqual(len(accs), 3)
        used = {b.get("own_account") for b in s.bookings.values()}
        self.assertEqual(used, {accs["Demo-Girokonto"], accs["Demo-Tagesgeld"]})  # jeder Umsatz hat ein Konto, beide Konten haben Umsätze
        self.assertTrue(s.accounts[accs["Demo-Darlehen"]]["liability"])
        self.assertTrue(s.accounts[accs["Demo-Tagesgeld"]]["rate"] and s.accounts[accs["Demo-Tagesgeld"]]["interest"])

    def test_balances_match_bookings(self):
        s = self.s
        for aid in (a for a, x in s.accounts.items() if not x.get("liability")):
            hist = s.balances[aid]
            first = min(hist)
            total = round(hist[first] + sum(b["amount"] for b in s.bookings.values() if b.get("own_account") == aid), 2)
            self.assertAlmostEqual(hist[max(hist)], total, places=2)

    def test_transfers_cancel_out(self):
        s = self.s
        tr = [b for b in s.bookings.values() if b["kind"] == "transfer"]
        self.assertGreaterEqual(len(tr), 20)
        self.assertEqual(round(sum(b["amount"] for b in tr), 2), 0.0)
        self.assertTrue(all(b["posted"] for b in tr))

    def test_features_have_content(self):
        s = self.s
        d = paneldata.build_data(s, "2026-12", TODAY)
        self.assertTrue(any(i.get("extra", {}).get("contract_end") for i in s.items.values()))
        self.assertTrue(s.settings.get("partials"))
        self.assertTrue(any(b.get("splits") for b in s.bookings.values()))
        self.assertTrue(any(c.get("budget") for c in s.categories.values()))
        self.assertTrue(any(p.get("watch") for p in s.positions.values()))
        self.assertGreaterEqual(len(s.positions), 3)
        self.assertTrue(any(t.get("plan_id") for t in s.transactions.values()))
        self.assertTrue(any(t["side"] == "sell" for t in s.transactions.values()))
        self.assertTrue(any(p.get("distributions") for p in s.positions.values()))
        self.assertTrue(d["onboarding"]["demo"])

    def test_hints_suggestions_and_alerts(self):
        s = self.s
        rec = sys.modules.get("fco.recurring") or self._load("recurring")
        found = rec.detect(s.bookings, s.rules, TODAY, posten=s.items)
        self.assertTrue(any("fitness" in f["pattern"] for f in found), found)
        kinds = {a["kind"] for a in rec.alerts(s.items, s.bookings, TODAY)}
        self.assertIn("notice", kinds)
        self.assertIn("amount_changed", kinds)
        learn = bk.learn_suggestions(s.bookings, s.rules, bk.LEARN_DEFAULT)
        self.assertTrue(any("hofladen" in x["pattern"] for x in learn), learn)
        budgets = self._load("budget").status(s.categories, bk.spending_by_category_month(s.bookings, s.categories), "2026-11")
        self.assertTrue({r["level"] for r in budgets} >= {"ok", "warn", "over"}, [(r["name"], r["level"]) for r in budgets])

    def test_rules_keep_demo_stable(self):
        """„Regeln neu anwenden“ verändert die Demo-Zuordnung nicht."""
        s = self.s
        plan = bk.reclassify_plan(s.bookings, s.items, s.accounts, s.rules, s.find_category)
        self.assertEqual(plan, [])

    def test_removal_is_exact_with_partials(self):
        s = self.s
        ob.remove_demo(s)
        self.assertTrue(ob.is_empty(s))
        self.assertNotIn("partials", s.settings)

    def _load(self, name):
        spec = importlib.util.spec_from_file_location(f"fco.{name}", base / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[f"fco.{name}"] = mod
        spec.loader.exec_module(mod)
        return mod


class EnglishTest(unittest.TestCase):
    def test_starter_pack_in_english(self):
        s = new_store()
        r = ob.apply_starter(s, language="en")
        self.assertEqual(r["angelegt"], len(bk.CATEGORIES))
        names = {c["name"] for c in s.categories.values()}
        self.assertIn("Groceries", names)
        self.assertIn("Salary", names)
        self.assertNotIn("Lebensmittel", names)
        self.assertEqual(s.settings["language"], "en")
        # Richtung und Symbol stimmen
        by = {c["name"]: c for c in s.categories.values()}
        self.assertEqual(by["Salary"]["direction"], "income")
        self.assertEqual(by["Groceries"]["icon"], "mdi:cart")
        # zweiter Lauf, auch mit deutschen Namen: nichts doppelt
        self.assertEqual(ob.apply_starter(s, ["Lebensmittel", "Gehalt"])["angelegt"], 0)
        self.assertEqual(ob.apply_starter(s, ["Groceries"])["angelegt"], 0)
        self.assertEqual(len(s.categories), len(bk.CATEGORIES))

    def test_german_stays_default(self):
        s = new_store()
        ob.apply_starter(s, ["Lebensmittel"])
        self.assertEqual([c["name"] for c in s.categories.values()], ["Lebensmittel"])
        self.assertEqual(s.language, "de")

    def test_rules_find_english_categories(self):
        """Die Standardregeln nennen deutsche Namen; sie müssen die englisch benannte Kategorie finden statt eine zweite anzulegen."""
        s = new_store()
        ob.apply_starter(s, ["Lebensmittel"], language="en")
        cid = next(iter(s.categories))
        self.assertEqual(s.category_by_name("Lebensmittel"), cid)
        self.assertEqual(s.category_by_name("Groceries"), cid)
        self.assertEqual(s.category_by_name("groceries"), cid)
        self.assertEqual(len(s.categories), 1)

    def test_missing_category_is_created_in_installation_language(self):
        s = new_store()
        s.set_language("en")
        s.category_by_name("Sonstige Ausgaben")
        self.assertEqual([c["name"] for c in s.categories.values()], ["Other expenses"])
        s2 = new_store()
        s2.category_by_name("Sonstige Ausgaben")
        self.assertEqual([c["name"] for c in s2.categories.values()], ["Sonstige Ausgaben"])

    def test_own_category_names_are_not_translated(self):
        s = new_store()
        s.set_language("en")
        cid = s.category_by_name("Hundesteuer")
        self.assertEqual(s.categories[cid]["name"], "Hundesteuer")

    def test_unknown_starter_name_in_either_language(self):
        s = new_store()
        with self.assertRaises(ValueError):
            ob.apply_starter(s, ["Groceries", "Does not exist"])

    def test_default_language_from_home_assistant_only_once(self):
        s = new_store()
        s.ensure_default_language("en-GB")
        self.assertEqual(s.language, "en")
        s.ensure_default_language("de")  # spätere Starts ändern nichts
        self.assertEqual(s.language, "en")
        s2 = new_store()
        s2.ensure_default_language("de")
        self.assertEqual(s2.language, "de")
        s3 = new_store()
        s3.ensure_default_language(None)
        self.assertEqual(s3.language, "de")

    def test_demo_in_english_and_exact_removal(self):
        s = new_store()
        before = copy.deepcopy(s._as_dict())
        ob.apply_demo(s, TODAY, language="en")
        texts = [c["name"] for c in s.categories.values()] + [i["name"] for i in s.items.values()] + [a["name"] for a in s.accounts.values()]
        self.assertIn("Rent (demo)", texts)
        self.assertIn("Housing", texts)
        self.assertIn("Demo checking account", texts)
        self.assertIn("Groceries", texts)
        self.assertFalse(any("Miete" in t or "Wohnen" in t for t in texts))
        self.assertTrue(any(b["counterparty"].startswith("Example") for b in s.bookings.values()))
        data = paneldata.build_data(s, "2026-12", TODAY)
        self.assertGreater(data["snapshot"]["net_worth"], 0)
        ob.remove_demo(s)
        after = s._as_dict()
        after["settings"] = {k: v for k, v in after["settings"].items() if k != "language"}  # die gewählte Sprache bleibt bewusst
        self.assertEqual(after, before)

    def test_demo_german_default_unchanged(self):
        s = new_store()
        ob.apply_demo(s, TODAY)
        self.assertIn("Miete (Demo)", [i["name"] for i in s.items.values()])


if __name__ == "__main__":
    unittest.main(verbosity=1)
