"""Tests für Kontoauszug-Parser und Umsatz-Logik (mit erfundenen Beispieldaten). Start: python -X utf8 -I tests/test_bookings.py"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc8")
pkg.__path__ = [str(base)]
sys.modules["fc8"] = pkg
for name in ("rhythm", "bankstatement", "bookings"):
    spec = importlib.util.spec_from_file_location(f"fc8.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc8.{name}"] = mod
    spec.loader.exec_module(mod)
bs, bk, rh = sys.modules["fc8.bankstatement"], sys.modules["fc8.bookings"], sys.modules["fc8.rhythm"]

RAW = """Kontokorrent
Kontoauszug
Nr.
1/2026
alter Kontostand vom 30.12.2025
Vorgang
Wert
1.000,00 H
02.01. 02.01. Basislastschrift PN:931 8,50 S
PayPal Europe S.a.r.l. et Cie S.C.A
1047271115080/PP.2123.PP/. Der Dorfladen, Ihr Einkauf
bei Der Dorfladen EREF: 1047 CRED: DE16 IBAN: DE02120300000000202051 BIC: COBADEFF
02.01. 02.01. Kartenzahlung girocard PN:931 13,70 S
SG-VR Payment GmbH
Der Beck GmbH - Filiale 280/MUSTERSTADT/DE
30.12.2025 um 09:21:13 Uhr
Übertrag auf Blatt 2 977,80 H
Bitte beachten Sie die Hinweise
Kontonummer
Bu-Tag
Vorgang
Übertrag von Blatt 1 977,80 H
02.01. 02.01. Dauerauftrag PN:900 30,00 S
Clara Mustermann
Taschengeld /*DA-2* IBAN: DE8937040044053201
3000 BIC: GENODEF1XXX
15.01. 15.01. Lohn/Gehalt PN:100 3.000,00 H
Beispiel Firma GmbH
Gehalt Januar
────────────────────────────────────────────────────────────────
neuer Kontostand vom 30.01.2026 3.947,80 H
────────────────────────────────────────────────────────────────
Sehr geehrte Kundin
"""

RAW_NOISE = RAW.replace("""Gehalt Januar
──""", """Gehalt Januar
erstellt am Blatt von
Kontonummer
Bitte beachten Sie die Hinweise auf der Rückseite oder am Ende des Dokuments
Bu-Tag
──""")

RAW2 = """alter Kontostand vom 30.01.2026
Vorgang
Wert
3.947,80 H
03.02. 03.02. Basislastschrift PN:931 100,00 S
Netflix International
Abo Februar
────────────────────────────────────────────────────────────────
neuer Kontostand vom 27.02.2026 3.847,80 H
────────────────────────────────────────────────────────────────
"""


class ParserTests(unittest.TestCase):
    def setUp(self):
        self.st = bs.parse_statement(RAW)

    def test_balances_reconcile(self):
        self.assertEqual((self.st.opening, self.st.closing), (1000.0, 3947.8))
        self.assertEqual(self.st.check(), 0.0)
        self.assertEqual(len(self.st.bookings), 4)

    def test_fields(self):
        b = self.st.bookings
        self.assertEqual((b[0]["date"], b[0]["amount"], b[0]["type"]), ("2026-01-02", -8.5, "Basislastschrift"))
        self.assertEqual(b[0]["counterparty"], "PayPal Europe S.a.r.l. et Cie S.C.A")
        self.assertIn("Der Dorfladen", b[0]["purpose"])
        self.assertEqual(b[0]["iban"], "DE02120300000000202051")
        self.assertEqual(b[1]["counterparty"], "Der Beck GmbH - Filiale 280/MUSTERSTADT/DE")  # Händler statt Zahlungsdienst
        self.assertEqual(b[2]["iban"], "DE89370400440532013000")  # IBAN im PDF mitten in der Nummer umgebrochen
        self.assertEqual((b[3]["amount"], b[3]["type"]), (3000.0, "Lohn/Gehalt"))

    def test_keys_unique_and_stable(self):
        keys = [b["key"] for b in self.st.bookings]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(keys, [b["key"] for b in bs.parse_statement(RAW).bookings])


class ImportBuildTests(unittest.TestCase):
    def test_header_footer_noise_not_in_purpose(self):
        st = bs.parse_statement(RAW_NOISE)
        self.assertEqual(st.bookings[-1]["purpose"], "Gehalt Januar")
        self.assertEqual(st.check(), 0.0)
        self.assertEqual([b["key"] for b in st.bookings][:3], [b["key"] for b in bs.parse_statement(RAW).bookings][:3])

    def test_two_statements_in_any_order(self):
        res = bs.build_import([("feb.pdf", RAW2), ("jan.pdf", RAW)])
        self.assertEqual(res["problems"], [])
        self.assertEqual([r["datei"] for r in res["statements"]], ["jan.pdf", "feb.pdf"])  # nach Zeitraum sortiert
        self.assertEqual(res["new"], 5)
        self.assertEqual(len(res["payload"]["bookings"]), 5)

    def test_unbalanced_statement_is_rejected(self):
        broken = RAW2.replace("3.947,80 H", "3.000,00 H")  # Anfangssaldo passt nicht zu den Buchungen des Auszugs: echter Fehler (T-113: Lücke allein lehnt nicht ab)
        res = bs.build_import([("jan.pdf", RAW), ("feb.pdf", broken)])
        self.assertIsNone(res["payload"])
        self.assertTrue(any("Saldo weicht" in p for p in res["problems"]))
        self.assertFalse(any("schließt nicht" in p for p in res["problems"]))  # die Lücke ist nur ein Hinweis

    def test_foreign_text_is_rejected(self):
        res = bs.build_import([("x.pdf", "Das ist kein Kontoauszug")])
        self.assertIsNone(res["payload"])
        self.assertIn("PDF-Layout wird nicht erkannt", res["problems"][0])
        self.assertIn("CSV", res["problems"][0])

    def test_foreign_file_is_skipped_others_import(self):
        """T-087: eine fremde Datei blockiert die gültigen nicht, sie wird gekennzeichnet und übersprungen."""
        res = bs.build_import([("jan.pdf", RAW), ("x.pdf", "Das ist kein Kontoauszug"), ("feb.pdf", RAW2)])
        self.assertEqual(res["problems"], [])
        self.assertIsNotNone(res["payload"])
        self.assertEqual([r["datei"] for r in res["statements"]], ["jan.pdf", "feb.pdf"])
        self.assertEqual([s["datei"] for s in res["skipped"]], ["x.pdf"])
        self.assertEqual(res["payload"]["skipped_files"][0]["datei"], "x.pdf")
        self.assertTrue(any("x.pdf" in h and "übersprungen" in h for h in res["hinweise"]))

    def test_saldo_problem_still_blocks_with_foreign_file(self):
        broken = RAW2.replace("3.947,80 H", "3.000,00 H")
        res = bs.build_import([("jan.pdf", RAW), ("x.pdf", "kein Auszug"), ("feb.pdf", broken)])
        self.assertIsNone(res["payload"])
        self.assertTrue(any("Saldo weicht" in p for p in res["problems"]))

    def test_all_foreign_files_rejected(self):
        res = bs.build_import([("x.pdf", "kein Auszug"), ("y.pdf", "auch nicht")])
        self.assertIsNone(res["payload"])
        self.assertEqual(len(res["problems"]), 2)

    def test_last_statement_hints_and_merge_with_existing_file(self):
        res = bs.build_import([("feb.pdf", RAW2)], last={"date": "2026-01-30", "closing": 3947.8})
        self.assertEqual(res["hinweise"], [])
        gap = bs.build_import([("feb.pdf", RAW2)], last={"date": "2025-12-30", "closing": 1000.0})
        self.assertTrue(any("fehlt vermutlich" in h for h in gap["hinweise"]))
        first = bs.build_import([("jan.pdf", RAW)])["payload"]
        merged = bs.build_import([("feb.pdf", RAW2), ("jan.pdf", RAW)], existing=first)["payload"]
        self.assertEqual(len(merged["bookings"]), 5)  # Januar wird nicht doppelt aufgenommen
        self.assertEqual(sorted(r["datei"] for r in merged["statements"]), ["feb.pdf", "jan.pdf"])


ITEMS = {
    "i_barm": {"name": "Barmenia Zahnzusatzversicherung", "direction": "expense", "category": "c_vers", "extra": {"Vertragsnummer": "000000123P00"},
               "amounts": [{"from": "2026-01", "amount": 41.37}]},
    "i_clara": {"name": "Clara Taschengeld", "direction": "expense", "category": "c_fam", "amounts": [{"from": "2026-01", "amount": 30.0}]},
    "i_mnet": {"name": "M-net", "direction": "expense", "category": "c_kom", "amounts": [{"from": "2026-01", "amount": 48.0}]},
    "i_giro": {"name": "Jahresbeitrag girocard (Anna & Ben)", "direction": "expense", "category": "c_x", "amounts": [{"from": "2026-01", "amount": 20.0}]},
    "i_gehalt": {"name": "Gehalt Anna", "direction": "income", "category": "c_geh", "extra": {}, "amounts": [{"from": "2026-01", "amount": 3200.0}]},
}
ACCOUNTS = {"a1": {"name": "Kündigungsgeld", "number": "DE89 3704 0044 0532 0130 00"}}


def bk_(**kw):
    base_ = {"date": "2026-03-10", "valuta": "2026-03-10", "amount": -10.0, "type": "Basislastschrift", "counterparty": "", "purpose": "", "iban": None, "key": "k"}
    base_.update(kw)
    return base_


class ToleranterDuplikatTest(unittest.TestCase):
    def test_same_booking_with_different_purpose_tail_is_duplicate(self):
        old = bk_(source="bank", key="OLD", counterparty="Beispielfirma", type="Lohn/Gehalt", amount=3000.0,
                  purpose="Gehalt Januar erstellt am Blatt von Kontonummer Bitte beachten")
        new = bk_(key="NEW", counterparty="Beispielfirma", type="Lohn/Gehalt", amount=3000.0, purpose="Gehalt Januar")
        plan = bk.plan_import({"o": old}, [new], ITEMS, ACCOUNTS, {}, lambda n: f"cat:{n}")
        self.assertEqual((plan["stats"].get("duplikate"), plan["stats"].get("neu", 0)), (1, 0))

    def test_two_real_identical_bookings_are_both_kept(self):
        a = bk_(key="A", counterparty="Kiosk", purpose="Kartenzahlung 10:01", amount=-3.0)
        b = bk_(key="B", counterparty="Kiosk", purpose="Kartenzahlung 10:01", amount=-3.0)
        plan = bk.plan_import({"o": {**a, "source": "bank"}}, [a, b], ITEMS, ACCOUNTS, {}, lambda n: f"cat:{n}")
        self.assertEqual((plan["stats"]["duplikate"], plan["stats"]["neu"]), (1, 1))  # nur eines schon bekannt


class ClassifyTests(unittest.TestCase):
    def cl(self, **kw):
        return bk.classify(bk_(**kw), ITEMS, ACCOUNTS, {})

    def test_transfer_to_own_account(self):
        c = self.cl(counterparty="Anna Mustermann", purpose="Umbuchung", iban="DE89370400440532013000", amount=-2000.0)
        self.assertEqual((c["kind"], c["account"]), ("transfer", "a1"))

    def test_item_by_contract_number_and_name(self):
        self.assertEqual(self.cl(counterparty="Barmenia Krankenversicherung AG", purpose="Vertrag 000000123P00 EREF", amount=-41.37)["item"], "i_barm")
        self.assertEqual(self.cl(counterparty="Clara Mustermann", purpose="Taschengeld /*DA-2*", amount=-30.0, type="Dauerauftrag")["item"], "i_clara")
        self.assertEqual(self.cl(counterparty="M-net Telek. GmbH", purpose="Rechnung", amount=-49.9)["item"], "i_mnet")

    def test_common_words_do_not_match_item(self):
        # "girocard", "Anna", "Ben" kommen in vielen Umsätzen vor und dürfen keinen Posten anziehen
        c = self.cl(counterparty="Anna und Ben Mustermann", purpose="Kartenzahlung girocard", amount=-20.0)
        self.assertIsNone(c["item"])

    def test_income_item_needs_positive_amount(self):
        self.assertIsNone(self.cl(counterparty="Gehalt Anna", amount=-5.0)["item"])

    def test_default_categories(self):
        self.assertEqual(self.cl(counterparty="DANKE 12345 E CENTER MUSTERMARKT")["category_name"], "Lebensmittel")
        self.assertEqual(self.cl(counterparty="PayPal Europe", purpose="Der Dorfladen, Ihr Einkauf bei Der Dorfladen")["category_name"], "Lebensmittel")
        self.assertEqual(self.cl(counterparty="PayPal Europe", purpose="irgendwas")["category_name"], "Online-Shopping")
        self.assertEqual(self.cl(counterparty="VR THB", type="Auszahlung girocard", amount=-200.0)["category_name"], "Bargeld")
        self.assertEqual(self.cl(counterparty="Kontoführungsentgelt", type="Abschluss", amount=-6.0)["category_name"], "Bankgebühren")
        self.assertEqual(self.cl(counterparty="Beispielfirma", type="Lohn/Gehalt", amount=3000.0)["category_name"], "Gehalt")
        self.assertEqual(self.cl(counterparty="Bundesagentur Familienkasse", type="Gutschrift", amount=250.0)["category_name"], "Kindergeld")
        self.assertEqual(self.cl(counterparty="Unbekannt AG")["category_name"], "Sonstige Ausgaben")
        self.assertEqual(self.cl(counterparty="Unbekannt AG", amount=12.0)["category_name"], "Sonstige Einnahmen")

    def test_rent_and_utilities_rules(self):
        """T-061: Miete und Nebenkosten haben eigene Kategorien und Standardregeln (nur Ausgaben)."""
        self.assertEqual(self.cl(counterparty="Beispiel Vermietung", purpose="Miete Dezember 2026")["category_name"], "Miete")
        self.assertEqual(self.cl(counterparty="Hausverwaltung Muster", purpose="Kaltmiete und Nebenkosten Vorauszahlung")["category_name"], "Miete")
        self.assertEqual(self.cl(counterparty="Hausverwaltung Muster", purpose="Nebenkostenabrechnung 2025")["category_name"], "Nebenkosten")
        self.assertEqual(self.cl(counterparty="WEG Beispielstraße", purpose="Hausgeld 12/2026")["category_name"], "Nebenkosten")
        self.assertEqual(self.cl(counterparty="Autovermietung Beispiel", purpose="Mietwagen Urlaub")["category_name"], "Sonstige Ausgaben")
        self.assertEqual(self.cl(counterparty="Beispiel Vermietung", purpose="Miete Dezember", amount=500.0)["category_name"], "Sonstige Einnahmen")  # Einnahmen nicht
        self.assertEqual(bk.CATEGORIES["Miete"][0], "expense")
        self.assertEqual(bk.CATEGORIES["Nebenkosten"][0], "expense")
        self.assertEqual((bk.CATEGORY_EN["Miete"], bk.CATEGORY_EN["Nebenkosten"]), ("Rent", "Utilities and service charges"))
        self.assertEqual(set(bk.CATEGORIES), set(bk.CATEGORY_EN))

    def test_user_rule_wins(self):
        rules = {"r1": {"pattern": "Edeka", "category": "c_mine"}}
        c = bk.classify(bk_(counterparty="EDEKA Markt"), ITEMS, ACCOUNTS, rules)
        self.assertEqual(c["category"], "c_mine")


class UserRuleTests(unittest.TestCase):
    ITEMS3 = {"i_pocket": {"name": "Taschengeld Clara", "direction": "expense", "category": "c_fam", "extra": {},
                           "amounts": [{"from": "2026-01", "amount": 30.0}]}}

    def cl(self, rules, **kw):
        return bk.classify(bk_(**kw), self.ITEMS3, {}, rules)

    def test_oder_muster_und_umlaute(self):
        rules = {"r1": {"pattern": "Bäckerei Müller|Metzgerei Schmidt", "category": "c_food"}}
        self.assertEqual(self.cl(rules, counterparty="BÄCKEREI MÜLLER GmbH")["category"], "c_food")
        self.assertEqual(self.cl(rules, counterparty="Metzgerei Schmidt")["category"], "c_food")
        self.assertIsNone(self.cl(rules, counterparty="Schreinerei Meier")["category"])

    def test_leeres_muster_trifft_nichts(self):
        self.assertIsNone(self.cl({"r1": {"pattern": "|", "category": "c_x"}}, counterparty="Irgendwer")["category"])

    def test_regel_vor_fixposten_normal_nach_fixposten_mit_fallback(self):
        text = dict(counterparty="Max Mustermann", purpose="Taschengeld Clara", amount=-30.0)
        normal = {"r1": {"pattern": "mustermann", "category": "c_priv"}}
        fallback = {"r1": {"pattern": "mustermann", "category": "c_priv", "fallback": True}}
        self.assertEqual(self.cl(normal, **text)["item"], None)  # normale Regel gewinnt vor dem Fixposten
        self.assertEqual(self.cl(normal, **text)["category"], "c_priv")
        self.assertEqual(self.cl(fallback, **text)["item"], "i_pocket")  # Fallback lässt den Fixposten gewinnen
        other = dict(counterparty="Max Mustermann", purpose="Geschenk", amount=-50.0)
        self.assertEqual(self.cl(fallback, **other)["category"], "c_priv")  # ... greift aber, wenn kein Posten passt
        self.assertEqual(self.cl(fallback, **other)["category_name"], None)  # und vor den Standardregeln

    def test_archivierte_regel_und_vorzeichen(self):
        rules = {"r1": {"pattern": "mustermann", "category": "c_priv", "archived": True},
                 "r2": {"pattern": "mustermann", "category": "c_in", "sign": "in"}}
        self.assertIsNone(self.cl(rules, counterparty="Mustermann", amount=-5.0)["category"])
        self.assertEqual(self.cl(rules, counterparty="Mustermann", amount=5.0)["category"], "c_in")


class AusschlusswoerterTests(unittest.TestCase):
    ITEMS4 = {"i_x": {"name": "Anna Musterbeitrag", "direction": "expense", "category": "c", "extra": {},
                      "amounts": [{"from": "2026-01", "amount": 10.0}]}}

    def tearDown(self):
        bk.set_extra_generic(set())

    def test_inhaber_namen_werden_abgeleitet(self):
        words = bk.generic_from_data({"d1": {"owners": ["Anna", "Ben"]}, "d2": {"owners": ["Anna+Ben"]}}, {"a": {"owner": "Clara"}}, {"ignore_words": ["Mustermann", "xy"]})
        self.assertEqual(words, {"anna", "ben", "clara", "mustermann"})  # "xy" ist zu kurz

    def test_name_zieht_keinen_posten_an(self):
        b = bk_(counterparty="Musterbeitrag Dauerauftrag", purpose="von Anna", amount=-10.0)  # Name nicht zusammenhängend im Text
        self.assertEqual(bk.match_item(b, self.ITEMS4), "i_x")  # ohne Ausschluss: zwei Wörter und passender Betrag (T-118), Treffer
        self.assertIsNone(bk.match_item({**b, "amount": -99.0}, self.ITEMS4))  # T-118: nur über Namenswörter und mit falschem Betrag kein Treffer
        bk.set_extra_generic({"anna"})
        self.assertIsNone(bk.match_item({**b, "amount": -99.0}, self.ITEMS4))  # "anna" ist nur ein Vorname: ein Wort genügt nicht


class StemMatchTests(unittest.TestCase):
    ITEMS2 = {
        "i_solar": {"name": "Solarenergie produziert", "direction": "income", "category": "c_s", "extra": {}, "amounts": [{"from": "2026-01", "amount": 65.0}]},
        "i_adac": {"name": "ADAC Reiserücktritt", "direction": "expense", "category": "c_m", "extra": {}, "amounts": [{"from": "2026-01", "amount": 32.9}]},
        "i_wasser": {"name": "Schmutzwassergebühr", "direction": "expense", "category": "c_a", "extra": {}, "amounts": [{"from": "2026-01", "amount": 35.0}]},
    }

    def item(self, **kw):
        return bk.match_item(bk_(**kw), self.ITEMS2)

    def test_word_start_with_matching_amount(self):
        # "SOLAR-VERGUETUNG" im Bankumsatz, Posten heißt "Solarenergie produziert"
        self.assertEqual(self.item(counterparty="MSW - MUSTERSTADTWERKE AG", purpose="VST 100001 SOLAR-VERGUETUNG 65,00 EUR", amount=65.0), "i_solar")
        self.assertEqual(self.item(counterparty="ENTWAESSERUNGSBETRIEB", purpose="SCHMUTZW.VST 200002 AB.36,00 EUR", amount=-36.0), "i_wasser")

    def test_word_start_needs_matching_amount(self):
        self.assertIsNone(self.item(counterparty="MSW", purpose="SOLAR-VERGUETUNG Nachzahlung", amount=900.0))

    def test_word_start_does_not_create_false_hit(self):
        # "ADAC" + "Reise" (Wortanfang von Reiserücktritt) bei ganz anderem Betrag: kein Treffer
        self.assertIsNone(self.item(counterparty="PayPal Europe", purpose="ADAC Medien und Reise GmbH, Ihr Einkauf", amount=-9.6))


class ImportTests(unittest.TestCase):
    def resolver(self, name):
        return f"cat:{name}"

    def test_dedupe_and_manual_merge(self):
        existing = {
            "old": bk_(source="bank", key="K1", counterparty="Aldi"),
            "man": {"source": "manual", "date": "2026-03-08", "amount": -23.5, "counterparty": "Einkaufen Edeka", "note": "", "category": "c_food", "kind": "normal"},
        }
        new = [bk_(key="K1", counterparty="Aldi"), bk_(key="K2", amount=-23.5, counterparty="E CENTER", date="2026-03-10"),
               bk_(key="K3", amount=-5.0, counterparty="Bäcker")]
        plan = bk.plan_import(existing, new, ITEMS, ACCOUNTS, {}, self.resolver)
        self.assertEqual(plan["stats"]["duplikate"], 1)
        self.assertEqual(plan["stats"]["neu"], 2)
        self.assertEqual(plan["stats"]["manuell_zugeordnet"], 1)
        self.assertEqual(plan["remove"], ["man"])
        merged = next(r for r in plan["add"] if r["key"] == "K2")
        self.assertEqual((merged["category"], merged["locked"], merged["note"]), ("c_food", True, "Einkaufen Edeka"))

    def test_reclassify_keeps_locked_and_manual(self):
        bks = {
            "a": bk_(source="bank", counterparty="EDEKA", category=None, locked=False),
            "b": bk_(source="bank", counterparty="EDEKA", category="mine", locked=True),
            "c": bk_(source="manual", counterparty="EDEKA", category=None, locked=False),
            "d": bk_(source="manual", counterparty="EDEKA", category="mine", locked=True),
        }
        res = bk.reclassify(bks, ITEMS, ACCOUNTS, {}, self.resolver)
        self.assertEqual(res["geaendert"], 2)
        self.assertEqual((bks["a"]["category"], bks["b"]["category"], bks["c"]["category"], bks["d"]["category"]), ("cat:Lebensmittel", "mine", "cat:Lebensmittel", "mine"))

    def test_reclassify_manual_user_rule(self):
        bks = {"m": bk_(source="manual", counterparty="Musterfirma", category="sonst", locked=False)}
        rules = {"r1": {"pattern": "Musterfirma", "category": "cat_muster", "sign": None, "archived": False}}
        res = bk.reclassify(bks, ITEMS, ACCOUNTS, rules, self.resolver)
        self.assertEqual((res["geaendert"], bks["m"]["category"]), (1, "cat_muster"))


class ReclassifyPlanTests(unittest.TestCase):
    """T-050/T-051: Probelauf, Auswahl einzelner Umsätze, Zeitraum."""

    def resolver(self, name):
        return f"cat:{name}"

    def finder(self, name):
        return None  # keine Kategorie vorhanden: Probelauf darf nichts anlegen

    def data(self):
        return {
            "a": bk_(source="bank", counterparty="EDEKA", category=None, locked=False, date="2026-03-05"),
            "b": bk_(source="bank", counterparty="EDEKA", category="mine", locked=True, date="2026-03-06"),
            "c": bk_(source="manual", counterparty="EDEKA", category=None, locked=False, date="2026-04-01"),
            "d": bk_(source="bank", counterparty="Musterfirma", category="alt", locked=False, date="2026-03-20"),
        }

    RULES = {"r1": {"pattern": "Musterfirma", "category": "cat_muster", "sign": None, "archived": False}}

    def test_plan_changes_nothing_and_skips_locked(self):
        bks = self.data()
        before = {k: dict(v) for k, v in bks.items()}
        plan = bk.reclassify_plan(bks, ITEMS, ACCOUNTS, self.RULES, self.finder)
        self.assertEqual(bks, before)
        self.assertEqual(sorted(x["id"] for x in plan), ["a", "c", "d"])
        d = next(x for x in plan if x["id"] == "d")
        self.assertEqual((d["von"]["category"], d["nach"]["category"], d["rule"]), ("alt", "cat_muster", "Regel Musterfirma"))
        a = next(x for x in plan if x["id"] == "a")
        self.assertEqual((a["nach"]["category"], a["nach"]["category_name"]), (None, "Lebensmittel"))  # Kategorie gibt es noch nicht

    def test_neuer_posten_ordnet_fruehere_umsaetze_zu(self):
        """T-092: nach dem Anlegen eines Postens zeigt der Probelauf die passenden früheren Umsätze; nur diese werden mit ids zugeordnet."""
        items = {"i_rente": {"name": "Rente", "direction": "income", "category": "c_rente", "amounts": [{"from": "2026-01", "amount": 1138.08}]}}
        bks = {
            "a": {**bk_(amount=1138.08, counterparty="Deutsche Post AG", purpose="RV-RENTE 01.2026", key="a"), "category": "x", "item": None, "kind": "bank", "locked": False},
            "b": {**bk_(amount=1138.08, counterparty="Deutsche Post AG", purpose="RV-RENTE 02.2026", key="b"), "category": "x", "item": None, "kind": "bank", "locked": True},
            "c": {**bk_(amount=-12.0, counterparty="Edeka", purpose="Einkauf", key="c"), "category": "y", "item": None, "kind": "bank", "locked": False},
        }
        rules = {"r1": {"pattern": "RV-RENTE", "item": "i_rente", "sign": "in", "archived": False}}
        plan = [x for x in bk.reclassify_plan(bks, items, {}, rules, lambda n: None) if x["nach"]["item"] == "i_rente"]
        self.assertEqual([x["id"] for x in plan], ["a"])  # b ist gesperrt, c passt nicht
        bk.reclassify(bks, items, {}, rules, lambda n: "c_x", {"a"})
        self.assertEqual(bks["a"]["item"], "i_rente")
        self.assertIsNone(bks["b"]["item"])
        self.assertIsNone(bks["c"]["item"])

    def test_plan_matches_apply(self):
        bks = self.data()
        plan = bk.reclassify_plan(bks, ITEMS, ACCOUNTS, self.RULES, self.resolver)
        res = bk.reclassify(bks, ITEMS, ACCOUNTS, self.RULES, self.resolver)
        self.assertEqual(res["geaendert"], len(plan))

    def test_only_ids(self):
        bks = self.data()
        res = bk.reclassify(bks, ITEMS, ACCOUNTS, self.RULES, self.resolver, {"d"})
        self.assertEqual(res["geaendert"], 1)
        self.assertEqual((bks["a"]["category"], bks["c"]["category"], bks["d"]["category"]), (None, None, "cat_muster"))
        self.assertEqual(bk.reclassify(bks, ITEMS, ACCOUNTS, self.RULES, self.resolver, set())["geaendert"], 0)

    def test_date_range_inclusive(self):
        bks = self.data()
        plan = bk.reclassify_plan(bks, ITEMS, ACCOUNTS, self.RULES, self.finder, "2026-03-05", "2026-03-20")
        self.assertEqual(sorted(x["id"] for x in plan), ["a", "d"])  # beide Randtage zählen mit
        plan = bk.reclassify_plan(bks, ITEMS, ACCOUNTS, self.RULES, self.finder, "2026-03-06", "2026-03-19")
        self.assertEqual(plan, [])
        plan = bk.reclassify_plan(bks, ITEMS, ACCOUNTS, self.RULES, self.finder, "2026-04-01", None)
        self.assertEqual([x["id"] for x in plan], ["c"])
        res = bk.reclassify(bks, ITEMS, ACCOUNTS, self.RULES, self.resolver, None, None, "2026-03-31")
        self.assertEqual((res["geaendert"], bks["c"]["category"]), (2, None))


class CategoryMonthTests(unittest.TestCase):
    CATS = {"food": {"name": "Lebensmittel", "direction": "expense"}, "inc": {"name": "Gehalt", "direction": "income"},
            "spar": {"name": "Sparen", "direction": "saving"}}

    def test_spending_by_category_and_month(self):
        bks = {
            "1": bk_(date="2026-03-02", amount=-100.0, category="food"),
            "2": bk_(date="2026-03-09", amount=-50.0, category="food"),
            "3": bk_(date="2026-03-12", amount=13.95, category="food"),            # Erstattung mindert
            "4": bk_(date="2026-03-15", amount=3200.0, category="inc"),            # Einnahme zählt nicht
            "5": bk_(date="2026-03-20", amount=-2000.0, category="food", kind="transfer", account="a1"),  # Umbuchung zählt nicht
            "6": bk_(date="2026-04-01", amount=-163.0, category="spar", item="i"),
            "7": bk_(date="2026-04-02", amount=-9.0),                              # ohne Kategorie
        }
        out = bk.spending_by_category_month(bks, self.CATS)
        self.assertEqual(out["lebensmittel"]["months"], {"2026-03": 136.05})
        self.assertEqual(out["sparen"]["months"], {"2026-04": 163.0})
        self.assertEqual(out["ohne_kategorie"]["months"], {"2026-04": 9.0})
        self.assertNotIn("gehalt", out)
        self.assertEqual(bk.category_month_names(out)["cat_lebensmittel_month"], "Lebensmittel")
        self.assertEqual(bk.category_slug("Mitgliedschaften und Beiträge"), "mitgliedschaften_und_beitrage")


class MonthCardDataTests(unittest.TestCase):
    def test_values_for_month_sorted_and_months(self):
        cm = {"lebensmittel": {"name": "Lebensmittel", "months": {"2026-03": 150.0, "2026-04": 20.0}},
              "drogerie": {"name": "Drogerie", "months": {"2026-03": 300.0}},
              "leer": {"name": "Leer", "months": {"2026-03": 0.0}}}
        self.assertEqual(bk.category_values_for_month(cm, "2026-03"), [{"name": "Drogerie", "value": 300.0}, {"name": "Lebensmittel", "value": 150.0}])
        self.assertEqual(bk.category_values_for_month(cm, "2026-05"), [])
        self.assertEqual(bk.months_with_spending(cm), ["2026-03", "2026-04"])


class SummaryTests(unittest.TestCase):
    BOOKINGS = {
        "1": bk_(date="2026-03-02", amount=-3200.0 * 0 - 41.37, item="i_barm"),
        "2": bk_(date="2026-03-05", amount=-100.0, category="food"),
        "3": bk_(date="2026-03-06", amount=-50.0, category="food"),
        "4": bk_(date="2026-03-07", amount=-2000.0, kind="transfer", account="a1"),
        "5": bk_(date="2026-03-15", amount=3200.0, item="i_gehalt"),
        "6": bk_(date="2026-03-20", amount=300.0, category="x"),
        "7": bk_(date="2026-04-01", amount=-10.0, category="food"),
    }

    def test_overview(self):
        ov = bk.month_overview(self.BOOKINGS, "2026-03")
        self.assertEqual(ov["variable_expense"], 150.0)
        self.assertEqual(ov["fixed_expense"], 41.37)
        self.assertEqual(ov["transfers_out"], 2000.0)
        self.assertEqual(ov["other_income"], 300.0)
        self.assertEqual(ov["by_category"]["food"], {"sum": 150.0, "count": 2})
        # T-068: Festeinnahmen (gehalt) zählen mit, Saldo = Einnahmen - Ausgaben, Umbuchungen getrennt
        self.assertEqual(ov["fixed_income"], 3200.0)
        self.assertEqual(ov["income_total"], 3500.0)
        self.assertEqual(ov["expense_total"], 191.37)
        self.assertEqual(ov["balance"], 3308.63)
        self.assertEqual(ov["balance_after_transfers"], 1308.63)
        self.assertEqual(ov["income_by_source"]["item:i_gehalt"], {"sum": 3200.0, "count": 1})
        self.assertEqual(ov["income_by_source"]["cat:x"], {"sum": 300.0, "count": 1})
        self.assertEqual(round(ov["income_total"] - ov["expense_total"], 2), ov["balance"])
        self.assertEqual(bk.variable_expense_by_month(self.BOOKINGS), {"2026-03": 150.0, "2026-04": 10.0})

    def test_bank_actuals_and_month_summary_precedence(self):
        ba = bk.bank_actuals(self.BOOKINGS, ITEMS)
        self.assertEqual(ba["i_barm|2026-03"], 41.37)
        self.assertEqual(ba["i_gehalt|2026-03"], 3200.0)
        items = {k: {**v, "rhythm": {"every": 1}, "start": "2026-01"} for k, v in ITEMS.items()}
        s = rh.month_summary(items, {}, "2026-03", date(2026, 3, 31), None, ba)
        rows = {r["id"]: r for r in s["items"]}
        self.assertEqual((rows["i_barm"]["actual"], rows["i_barm"]["actual_source"]), (41.37, "bank"))
        s2 = rh.month_summary(items, {"i_barm|2026-03": 40.0}, "2026-03", date(2026, 3, 31), None, ba)
        self.assertEqual({r["id"]: r["actual"] for r in s2["items"]}["i_barm"], 40.0)  # von Hand hat Vorrang

    def test_transfer_posting_only_newer_than_last_balance(self):
        accounts = {"a1": {"name": "K"}, "a2": {"name": "L"}}
        bks = {
            "t1": bk_(date="2026-02-01", amount=-1000.0, kind="transfer", account="a1"),
            "t2": bk_(date="2026-03-07", amount=-2000.0, kind="transfer", account="a1"),
            "t3": bk_(date="2026-03-08", amount=-500.0, kind="transfer", account="a2"),
        }
        plan = bk.plan_transfer_posting(bks, accounts, {"a1": {"2026-02-15": 5000.0}})
        by = {p["booking"]: p for p in plan}
        self.assertEqual(by["t1"]["action"], "enthalten")          # Stand vom 15.02. enthält sie schon
        self.assertEqual((by["t2"]["action"], by["t2"]["balance"]), ("verbuchen", 7000.0))
        self.assertEqual(by["t3"]["action"], "uebersprungen")      # kein Stand vorhanden


class DefaultRulesSwitchTests(unittest.TestCase):
    def test_default_rules_can_be_switched_off(self):
        b = bk_(counterparty="EDEKA Markt", amount=-20.0)
        try:
            self.assertEqual(bk.classify(b, {}, {}, {})["category_name"], "Lebensmittel")
            bk.set_default_rules_enabled(False)
            res = bk.classify(b, {}, {}, {})
            self.assertEqual((res["category_name"], res["rule"]), ("Sonstige Ausgaben", "keine Regel"))
            rules = {"r": {"pattern": "edeka", "category": "c_x", "sign": "out", "archived": False}}  # eigene Regeln gelten weiter
            self.assertEqual(bk.classify(b, {}, {}, rules)["rule"] != "keine Regel", True)
        finally:
            bk.set_default_rules_enabled(True)
        self.assertEqual(bk.classify(b, {}, {}, {})["category_name"], "Lebensmittel")


# Sparkasse (Layout mit getrennten Spalten Soll/Haben; Text wie pypdf ihn liefert). Alles erfunden.
SPK_PDF = """Kontoauszug 10/2026
Girokonto 123456, DE02120300000000202051
Datum Erluterung Betrag Soll EUR Betrag Haben EUR
 Kontostand am 30.09.2026, Auszug Nr.    9                100,00
01.10.2026 Lastschrift
Muster Wohnungsbau Miete Oktober
             -500,00
02.10.2026 Zahlungseingang
Muster GmbH Gehalt Oktober
4711-1
            2.000,50
05.10.2026 06.10.2026 Kartenzahlung
DORFLADEN//Musterstadt/DE
2026-10-05T08:45:19 Karte2 2027-12
              -12,34
12.10.2026, 12.34 UHR kein Datumskopf
Seite 1 von 2
 Kontostand am 31.10.2026 um 20:03 Uhr               1.588,16
Der Kontostand kann Betrge mit spterer Wertstellung enthalten.
"""


class SparkasseLayout(unittest.TestCase):
    def test_soll_haben_layout(self):
        res = bs.build_import([("spk.pdf", SPK_PDF)])
        self.assertEqual(res["problems"], [])
        r = res["statements"][0]
        self.assertEqual((r["layout"], r["anzahl"], r["anfangssaldo"], r["endsaldo"], r["saldo_ok"]), ("sparkasse", 3, 100.0, 1588.16, True))
        b = res["payload"]["bookings"]
        self.assertEqual([x["amount"] for x in b], [-500.0, 2000.5, -12.34])
        self.assertEqual((b[2]["date"], b[2]["valuta"], b[2]["type"]), ("2026-10-05", "2026-10-06", "Kartenzahlung"))
        self.assertIn("4711-1", b[1]["purpose"])
        self.assertNotIn("Seite 1 von 2", b[2]["purpose"])
        self.assertEqual(b[0]["counterparty"], "")  # Sparkasse trennt Gegenseite und Zweck im PDF nicht

    def test_saldo_wird_geprueft(self):
        res = bs.build_import([("spk.pdf", SPK_PDF.replace("1.588,16", "1.588,17"))])
        self.assertIsNone(res["payload"])
        self.assertTrue(any("Saldo weicht" in p for p in res["problems"]))

    def test_betrag_mit_nachgestelltem_vorzeichen(self):
        # Schreibweise "500,00-" / "2.000,50+" (nur nach Screenshots bekannt, nicht an einem echten PDF geprüft)
        text = SPK_PDF.replace("-500,00", "500,00-").replace("2.000,50", "2.000,50+").replace("-12,34", "12,34-")
        res = bs.build_import([("spk.pdf", text)])
        self.assertEqual(res["problems"], [])
        self.assertEqual([x["amount"] for x in res["payload"]["bookings"]], [-500.0, 2000.5, -12.34])

    def test_vr_wird_weiter_erkannt(self):
        self.assertEqual(bs.build_import([("jan.pdf", RAW)])["statements"][0]["layout"], "vr")
        self.assertEqual(bs.parse_any("Kontostand am 30.09.2026, Auszug Nr. 9 1,00")[0], "sparkasse")
        self.assertIsNone(bs.parse_any("irgendein Text")[0])


class SigFooterTests(unittest.TestCase):
    """T-067: Der Marker "Kontonummer" im Muster von booking_sig schneidet den PDF-Fuß ab; alte Signaturen werden weiter erkannt."""
    FOOT = "Rechnung 4711 Kontonummer 123456 Bu-Tag Wert Vorgang"

    def test_footer_is_cut_and_old_variant_differs(self):
        b = bk_(purpose="Rechnung 4711 Kontonummer 123456", counterparty="Shop")
        clean = bk_(purpose="Rechnung 4711", counterparty="Shop")
        self.assertEqual(bk.booking_sig(b), bk.booking_sig(clean))
        old = "\x08"
        old_sig = bk._sig(b, bk.SIG_FOOTER_V0)
        self.assertNotEqual(old_sig, bk.booking_sig(b))      # früher blieb der Fuß in der Signatur
        self.assertIn("Kontonummer", old_sig)
        self.assertIn("", bk.SIG_FOOTER_V0)
        self.assertEqual(bk.booking_sig_variants(b), [bk.booking_sig(b), old_sig])
        self.assertEqual(len(bk.booking_sig_variants(clean)), 1)   # ohne Fuß sind beide Fassungen gleich

    def test_pdf_and_csv_same_booking_is_duplicate(self):
        pdf = bk_(key="pdf1", source="bank", purpose="Rechnung 4711 Kontonummer 123456 Bu-Tag", counterparty="Shop", amount=-12.5)
        csv = bk_(key="csv1", purpose="Rechnung 4711", counterparty="Shop", amount=-12.5)
        plan = bk.plan_import({"p": pdf}, [csv], {}, {}, {}, lambda n: None)
        self.assertEqual((len(plan["add"]), plan["stats"].get("duplikate")), (0, 1))

    def test_deleted_with_old_signature_stays_deleted(self):
        nb = bk_(key="neu1", purpose="Rechnung 4711 Kontonummer 123456", counterparty="Shop", amount=-12.5)
        gone_old = [{"key": "andere", "sig": bk._sig(nb, bk.SIG_FOOTER_V0), "date": nb["date"]}]
        plan = bk.plan_import({}, [nb], {}, {}, {}, lambda n: None, gone_old)
        self.assertEqual((len(plan["add"]), plan["stats"].get("geloescht_uebersprungen")), (0, 1))

    def test_deleted_with_new_signature_stays_deleted_and_counts_once(self):
        a = bk_(key="n1", purpose="Rechnung 4711", counterparty="Shop", amount=-12.5)
        b = bk_(key="n2", purpose="Rechnung 4711", counterparty="Shop", amount=-12.5)
        gone = [{"key": "x", "sig": bk.booking_sig(a), "date": a["date"]}]
        plan = bk.plan_import({}, [a, b], {}, {}, {}, lambda n: None, gone)
        self.assertEqual((len(plan["add"]), plan["stats"].get("geloescht_uebersprungen")), (1, 1))  # nur einer war gelöscht

    def test_no_control_characters_in_sources(self):
        allowed = {10, 13, 9}
        for f in base.glob("*.py"):
            bad = sorted({hex(ord(c)) for c in f.read_text(encoding="utf-8") if ord(c) < 32 and ord(c) not in allowed})
            self.assertEqual(bad, [], f.name)

    def test_other_booking_not_swallowed(self):
        nb = bk_(key="neu2", purpose="Rechnung 9999", counterparty="Shop", amount=-12.5)
        gone = [{"key": "x", "sig": bk._sig(bk_(purpose="Rechnung 4711 Kontonummer 1", counterparty="Shop", amount=-12.5), bk.SIG_FOOTER_V0), "date": nb["date"]}]
        self.assertEqual(len(bk.plan_import({}, [nb], {}, {}, {}, lambda n: None, gone)["add"]), 1)


class MehrfachLeerzeichenTests(unittest.TestCase):
    """T-101: Auszüge, bei denen Felder durch mehrere Leerzeichen getrennt sind (erfundene Texte)."""

    @staticmethod
    def wide(text):
        import re
        text = re.sub(r"(neuer|alter) Kontostand vom", r"\1   Kontostand   vom", text)
        text = re.sub(r"(vom \d{2}\.\d{2}\.\d{4}) ([\d.]+,\d{2}) ([SH])", r"\1      \2    \3", text)
        text = re.sub(r"(?m)^(\d{2}\.\d{2}\.) (\d{2}\.\d{2}\.) (.+?) ([\d.]+,\d{2}) ([SH])$", r"\1  \2   \3   \4  \5", text)
        return re.sub(r"(?m)^([\d.]+,\d{2}) ([SH])$", r"\1   \2", text)

    def test_wide_spacing_reconciles(self):
        raw = self.wide(RAW)
        self.assertNotEqual(raw, RAW)
        st = bs.parse_statement(raw)
        self.assertEqual((st.opening, st.closing, len(st.bookings)), (1000.0, 3947.8, 4))
        self.assertEqual(st.check(), 0.0)
        self.assertEqual([b["amount"] for b in st.bookings], [b["amount"] for b in bs.parse_statement(RAW).bookings])

    def test_wide_spacing_imports_and_chains(self):
        res = bs.build_import([("feb.pdf", self.wide(RAW2)), ("jan.pdf", self.wide(RAW))])
        self.assertEqual(res["problems"], [])
        self.assertEqual(res["skipped"], [])
        self.assertTrue(all(r["saldo_ok"] and r["anschluss_ok"] for r in res["statements"]))

    def test_missing_closing_balance_is_named(self):
        raw = RAW.replace("neuer Kontostand vom 30.01.2026 3.947,80 H", "")
        res = bs.build_import([("x.pdf", raw)])
        self.assertIsNone(res["payload"])
        self.assertEqual(res["skipped"][0]["grund"], "Endsaldo nicht gefunden")


class KettenJeKontoTests(unittest.TestCase):
    """T-104: Anschlussprüfung je Konto (erfundene Auszüge zweier Konten in einem Import)."""

    A = "IBAN: DE02 1203 0000 0000 2020 51 BIC: BYLADEM1001\n"
    B = "IBAN: DE89 3704 0044 0532 0130 00 BIC: COBADEFF\n"

    @staticmethod
    def with_iban(text, iban):
        return text.replace("alter Kontostand vom", iban + "alter Kontostand vom", 1)

    def test_own_iban_is_read(self):
        self.assertEqual(bs.parse_statement(self.with_iban(RAW, self.A)).iban, "DE02120300000000202051")
        self.assertEqual(bs.parse_statement(RAW).iban, "")

    def test_two_accounts_in_any_order(self):
        files = [("b_jan.pdf", self.with_iban(RAW, self.B)), ("a_feb.pdf", self.with_iban(RAW2, self.A)),
                 ("a_jan.pdf", self.with_iban(RAW, self.A)), ("b_feb.pdf", self.with_iban(RAW2, self.B))]
        res = bs.build_import(files)
        self.assertEqual(res["problems"], [])
        by = {r["datei"]: r for r in res["statements"]}
        self.assertEqual(by["a_jan.pdf"]["own_iban"], "DE02120300000000202051")
        self.assertEqual(by["b_feb.pdf"]["own_iban"], "DE89370400440532013000")
        self.assertTrue(all(r["anschluss_ok"] for r in res["statements"]))
        self.assertEqual({b["own_iban"] for b in res["payload"]["bookings"] if b["datei"] == "b_jan.pdf"}, {"DE89370400440532013000"})

    def test_gap_in_one_chain_is_named_and_other_chain_untouched(self):
        raw_b = self.with_iban(RAW, self.B)
        a_bad = self.with_iban(RAW2, self.A)  # Konto A hat keinen Januar: Februar schließt nicht an den (fehlenden) Vorgänger an
        res = bs.build_import([("a_feb.pdf", a_bad), ("b_jan.pdf", raw_b)])
        self.assertEqual(res["problems"], [])  # jede Kette für sich beginnt am ersten Auszug, keine Lücke erkennbar
        res = bs.build_import([("a_jan.pdf", self.with_iban(RAW, self.A)), ("a_feb.pdf", a_bad.replace("3.947,80 H", "3.900,00 H", 1)), ("b_jan.pdf", raw_b)])
        self.assertTrue(any("a_feb.pdf" in p for p in res["problems"]))
        self.assertFalse(any("b_jan.pdf" in p for p in res["problems"]))

    def test_without_iban_balances_link_chains(self):
        res = bs.build_import([("x.pdf", RAW2), ("y.pdf", RAW)])
        self.assertEqual(res["problems"], [])


if __name__ == "__main__":
    unittest.main()
