"""Tests Umsätze je Konto (T-081): Zuordnung beim Import, erneuter Import ergänzt das Konto, Kontofilter. Start: python -X utf8 -I tests/test_booking_accounts.py"""

import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc20")
pkg.__path__ = [str(base)]
sys.modules["fc20"] = pkg
for name in ("rhythm", "bookings", "bankstatement", "structured"):
    spec = importlib.util.spec_from_file_location(f"fc20.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc20.{name}"] = mod
    spec.loader.exec_module(mod)
bk, st = sys.modules["fc20.bookings"], sys.modules["fc20.structured"]

ACC = {"giro": {"name": "Giro", "number": "DE02 1203 0000 0000 2020 51"}, "spar": {"name": "Spar", "number": "DE89370400440532013000"},
       "alt": {"name": "Alt", "number": "DE00000000000000000000", "archived": True}}


def nb(day="2026-11-10", amount=-12.5, who="Markt", key=None, **kw):
    b = {"date": day, "valuta": day, "amount": amount, "type": "Kartenzahlung", "counterparty": who, "purpose": "Einkauf", "iban": None,
         "key": key or f"k-{day}-{amount}-{who}"}
    b.update(kw)
    return b


def run(existing, new, **kw):
    accs = kw.pop("accounts", ACC)
    return bk.plan_import(existing, new, {}, accs, {}, lambda n: "cat", [])


class Assign(unittest.TestCase):
    def test_choice_per_file_and_default(self):
        new = [nb(datei="a.csv"), nb(who="X", datei="b.csv")]
        r = bk.assign_accounts(new, [], ACC, {"a.csv": "giro", "b.csv": "spar"})
        self.assertEqual([b["own_account"] for b in new], ["giro", "spar"])
        self.assertEqual(r["missing"], [])
        new2 = [nb(datei="a.csv"), nb(who="X", datei="b.csv")]
        bk.assign_accounts(new2, [], ACC, None, "spar")
        self.assertEqual({b["own_account"] for b in new2}, {"spar"})

    def test_detect_by_own_iban(self):
        new = [nb(datei="x.xml", own_iban="DE02120300000000202051")]
        r = bk.assign_accounts(new, [{"datei": "x.xml", "own_iban": "DE02120300000000202051"}], ACC)
        self.assertEqual(new[0]["own_account"], "giro")
        self.assertEqual(r["files"][0]["how"], "erkannt")

    def test_unknown_means_missing_and_archived_not_detected(self):
        new = [nb(datei="x.csv"), nb(who="Y", datei="y.xml", own_iban="DE00000000000000000000")]
        r = bk.assign_accounts(new, [], ACC)
        self.assertEqual(sorted(r["missing"]), ["x.csv", "y.xml"])
        self.assertNotIn("own_account", new[0])

    def test_unknown_account_rejected(self):
        with self.assertRaises(ValueError):
            bk.assign_accounts([nb()], [], ACC, {"": "nix"})

    def test_mixed_statement_file_per_booking(self):
        new = [nb(datei="m.sta", own_iban="DE02120300000000202051"), nb(who="Y", datei="m.sta", own_iban="DE89370400440532013000")]
        bk.assign_accounts(new, [], ACC)
        self.assertEqual([b["own_account"] for b in new], ["giro", "spar"])


class Reimport(unittest.TestCase):
    def test_reimport_adds_account_to_existing(self):
        first = run({}, [nb()])
        existing = {"b1": {**first["add"][0], "category": "x", "locked": True, "note": "meine Notiz"}}
        again = nb(own_account="giro")
        plan = run(existing, [again])
        self.assertEqual(plan["add"], [])
        self.assertEqual(plan["assign"], {"b1": "giro"})
        self.assertEqual(plan["stats"]["konto_ergaenzt"], 1)
        self.assertEqual(existing["b1"]["note"], "meine Notiz")  # Plan ändert nichts

    def test_second_reimport_is_unchanged(self):
        existing = {"b1": {**run({}, [nb()])["add"][0], "own_account": "giro"}}
        plan = run(existing, [nb(own_account="giro")])
        self.assertEqual((plan["add"], plan["assign"]), ([], {}))

    def test_same_booking_on_other_account_is_new(self):
        existing = {"b1": {**run({}, [nb()])["add"][0], "own_account": "giro"}}
        plan = run(existing, [nb(own_account="spar")])
        self.assertEqual(len(plan["add"]), 1)
        self.assertEqual(plan["add"][0]["own_account"], "spar")
        self.assertEqual(plan["stats"]["gleich_anderes_konto"], 1)

    def test_text_variant_gets_account_too(self):
        old = run({}, [nb(key="old")])["add"][0]
        plan = run({"b1": old}, [nb(key="new", own_account="giro")])  # andere Kennung, gleicher Umsatz
        self.assertEqual((plan["add"], plan["assign"]), ([], {"b1": "giro"}))

    def test_fresh_import_keeps_account_and_drops_helper_fields(self):
        plan = run({}, [nb(own_account="giro", datei="a.csv", own_iban="X")])
        rec = plan["add"][0]
        self.assertEqual(rec["own_account"], "giro")
        self.assertNotIn("datei", rec)
        self.assertNotIn("own_iban", rec)

    def test_without_account_has_no_field(self):
        self.assertNotIn("own_account", run({}, [nb()])["add"][0])

    def test_without_account_new_matches_any_existing(self):  # wie bisher: kein Konto gewählt -> Abgleich über alle
        existing = {"b1": {**run({}, [nb()])["add"][0], "own_account": "giro"}}
        self.assertEqual(run(existing, [nb()])["add"], [])


class Filter(unittest.TestCase):
    def setUp(self):
        self.b = {"1": {**nb(amount=-10.0), "own_account": "giro", "source": "bank", "category": "c"},
                  "2": {**nb(amount=-20.0, who="B"), "own_account": "spar", "source": "bank", "category": "c"},
                  "3": {**nb(amount=-30.0, who="C"), "source": "bank", "category": "c"},
                  "4": {**nb(amount=100.0, who="D"), "own_account": "giro", "source": "bank", "category": "i"}}

    def test_in_account(self):
        self.assertEqual([i for i, x in self.b.items() if bk.in_account(x, "giro")], ["1", "4"])
        self.assertEqual([i for i, x in self.b.items() if bk.in_account(x, "-")], ["3"])
        self.assertEqual(len([i for i, x in self.b.items() if bk.in_account(x, None)]), 4)

    def test_overview_sums_add_up(self):
        tot = bk.month_overview(self.b, "2026-11")
        parts = [bk.month_overview(self.b, "2026-11", a) for a in ("giro", "spar", "-")]
        for k in ("variable_expense", "other_income", "count"):
            self.assertAlmostEqual(sum(p[k] for p in parts), tot[k], 6)
        self.assertEqual(bk.month_overview(self.b, "2026-11", "giro")["variable_expense"], 10.0)


class StructuredIban(unittest.TestCase):
    MT = (":20:X\n:25:DE02120300000000202051\n:60F:C261101EUR0,00\n:61:2611031103C5,00NTRFNONREF\n:86:?20Zweck?32Max\n:62F:C261130EUR5,00\n").encode()

    def test_statement_and_booking_carry_iban_and_file(self):
        r = st.build_import([("a.sta", self.MT)])
        self.assertEqual(r["statements"][0]["own_iban"], "DE02120300000000202051")
        b = r["payload"]["bookings"][0]
        self.assertEqual((b["datei"], b["own_iban"]), ("a.sta", "DE02120300000000202051"))


if __name__ == "__main__":
    unittest.main()
