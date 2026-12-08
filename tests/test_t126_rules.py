"""Standardregeln ohne Wortteil-Treffer und Umbuchungen ohne Standardkategorie (Aufgabe T-126).

Start: python -X utf8 -I tests/test_t126_rules.py
"""

import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fci126")
pkg.__path__ = [str(base)]
sys.modules["fci126"] = pkg
for name in ("const", "migrations", "rhythm", "bookings"):
    spec = importlib.util.spec_from_file_location(f"fci126.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fci126.{name}"] = mod
    spec.loader.exec_module(mod)
bk = sys.modules["fci126.bookings"]


def b(**kw):
    x = {"date": "2026-03-10", "valuta": "2026-03-10", "amount": -10.0, "type": "Basislastschrift", "counterparty": "", "purpose": "", "iban": None, "key": "k"}
    x.update(kw)
    return x


def cat(text, amount=-10.0, typ="Basislastschrift"):
    c = bk.classify(b(counterparty=text, amount=amount, type=typ), {}, {}, {})
    return c["category_name"]


class Wortteile(unittest.TestCase):
    def test_buch_nur_als_wort(self):
        for text in ("Umbuchung Konto", "Abbuchung Beitrag", "Rueckbuchung Lastschrift", "Rückbuchung", "Dauerauftrag Umbuchung Sparen", "Nachbuchung"):
            self.assertNotEqual(cat(text), "Kleidung und Haushalt", text)
        for text in ("Buchhandlung Meier", "Thalia Buch", "Kauf Bücher", "Buecher Online", "Fachbuchhandlung Nord", "Buchladen am Markt"):
            self.assertEqual(cat(text), "Kleidung und Haushalt", text)

    def test_weitere_wortteile(self):
        faelle = {
            "Normalbetrag Abrechnung": "Lebensmittel",  # norma
            "Nettoauszahlung Lohn": "Lebensmittel",  # netto
            "Bürgermeister Spende": "Restaurant und Freizeit",  # burger
            "Bürgeramt Gebühr": "Restaurant und Freizeit",
            "Hamburger Sparkasse": "Restaurant und Freizeit",
            "Wenn sonst nichts": "Lebensmittel",  # denn s
            "Hausschuhe": None,
        }
        for text, falsch in faelle.items():
            if falsch:
                self.assertNotEqual(cat(text), falsch, text)
        self.assertEqual(cat("Bürgeramt Gebühr"), "Steuern und Abgaben")
        self.assertEqual(cat("Unterverband Beitrag"), "Sonstige Ausgaben")

    def test_treffer_bleiben(self):
        faelle = {
            "EDEKA Markt": "Lebensmittel", "Aldi Sued": "Lebensmittel", "Rewe Center": "Lebensmittel", "Norma Filiale": "Lebensmittel",
            "Netto Marken-Discount": "Lebensmittel", "Penny Markt": "Lebensmittel", "Denns Biomarkt": "Lebensmittel",
            "Toom Baumarkt": "Baumarkt und Garten", "Ikea Deutschland": "Baumarkt und Garten",
            "Pizzeria Roma": "Restaurant und Freizeit", "Kino Center": "Restaurant und Freizeit", "Cheese Burger Laden": "Restaurant und Freizeit",
            "Burgers Haus": "Restaurant und Freizeit", "Doener Haus": "Restaurant und Freizeit", "Döner Haus": "Restaurant und Freizeit",
            "M-net Telekom": "Kommunikation und Abos", "Möbel Meier": "Kleidung und Haushalt", "Moebel Meier": "Kleidung und Haushalt",
            "Blumen Schmidt": "Kleidung und Haushalt", "Schuhe Mueller": "Kleidung und Haushalt", "Schuhhaus Nord": "Kleidung und Haushalt",
            "Blüten Laden": "Kleidung und Haushalt", "Temu Bestellung": "Online-Shopping", "Nexi Payments": "Online-Shopping",
            "Verband Beitrag": "Mitgliedschaften und Beiträge", "Verbandsgemeinde": "Mitgliedschaften und Beiträge",
        }
        for text, soll in faelle.items():
            self.assertEqual(cat(text), soll, text)

    def test_nur_ausgaben_regeln_unveraendert(self):
        self.assertEqual(cat("Buchhandlung", amount=10.0), "Sonstige Einnahmen")


class Umbuchung(unittest.TestCase):
    ACC = {"a1": {"number": "DE02120300000000202051", "archived": False}}

    def test_umbuchung_ohne_standardkategorie(self):
        c = bk.classify(b(counterparty="Umbuchung", purpose="Umbuchung auf Sparkonto", iban="DE02 1203 0000 0000 2020 51"), {}, self.ACC, {})
        self.assertEqual((c["kind"], c["account"], c["rule"]), ("transfer", "a1", "IBAN eigenes Konto"))
        self.assertEqual(c["category_name"], "Private Überweisungen")
        self.assertNotIn("Standard", c["rule"])

    def test_umbuchung_ohne_wortteiltreffer_in_beliebiger_regel(self):
        # Auch ein Treffer einer anderen Standardregel (Supermarkt im Text) ändert bei eigener IBAN nichts
        c = bk.classify(b(counterparty="Edeka Umbuchung", iban="DE02120300000000202051"), {}, self.ACC, {})
        self.assertEqual((c["kind"], c["category_name"]), ("transfer", "Private Überweisungen"))

    def test_nutzerregel_hat_vorrang(self):
        rules = {"r1": {"pattern": "sparplan", "category": "cat:sparen", "archived": False}}
        c = bk.classify(b(purpose="Sparplan Umbuchung", iban="DE02120300000000202051"), {}, self.ACC, rules)
        self.assertEqual((c["kind"], c["category"], c["category_name"]), ("transfer", "cat:sparen", None))

    def test_fremde_iban_bleibt_normal(self):
        c = bk.classify(b(counterparty="Edeka", iban="DE89370400440532013000"), {}, self.ACC, {})
        self.assertEqual((c["kind"], c["category_name"]), ("normal", "Lebensmittel"))

    def test_abbuchung_ist_keine_umbuchung(self):
        c = bk.classify(b(counterparty="Abbuchung Beitrag"), {}, self.ACC, {})
        self.assertEqual((c["kind"], c["category_name"]), ("normal", "Sonstige Ausgaben"))


if __name__ == "__main__":
    unittest.main()
