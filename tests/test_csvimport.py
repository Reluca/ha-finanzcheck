"""Tests für den CSV-Import (mit erfundenen Beispieldaten). Start: python -X utf8 -I tests/test_csvimport.py"""

import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc9")
pkg.__path__ = [str(base)]
sys.modules["fc9"] = pkg
for name in ("rhythm", "bankstatement", "csvimport", "bookings"):
    spec = importlib.util.spec_from_file_location(f"fc9.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc9.{name}"] = mod
    spec.loader.exec_module(mod)
cv, bk = sys.modules["fc9.csvimport"], sys.modules["fc9.bookings"]

# Sparkasse-ähnlich: Semikolon, Windows-1252, Betrag mit Vorzeichen, Datum zweistellig
SPK = (
    "Auftragskonto;Buchungstag;Valutadatum;Buchungstext;Verwendungszweck;Beguenstigter/Zahlungspflichtiger;Kontonummer/IBAN;BIC (SWIFT-Code);Betrag;Waehrung;Info\r\n"
    "DE02120300000000202051;02.01.26;02.01.26;KARTENZAHLUNG;Einkauf Märkte;Der Dorfladen;DE89370400440532013000;COBADEFFXXX;-13,70;EUR;Umsatz gebucht\r\n"
    "DE02120300000000202051;15.01.26;15.01.26;GEHALT;Gehalt Januar;Muster GmbH;DE02500105170137075030;INGDDEFFXXX;3.000,00;EUR;Umsatz gebucht\r\n"
    "DE02120300000000202051;20.01.26;21.01.26;LASTSCHRIFT;Strom Januar Vertrag 12345;Stadtwerke;;;-1.234,56;EUR;Umsatz gebucht\r\n"
).encode("cp1252")

# Mit Vorspann (Hinweiszeilen), getrennte Soll/Haben-Spalten, Datum ISO
DEB = (
    '"Konto";"Girokonto"\n"Zeitraum";"01.02.2026 - 28.02.2026"\n\n'
    '"Buchungsdatum";"Wertstellung";"Status";"Zahlungspflichtiger";"Zahlungsempfänger";"Verwendungszweck";"Umsatztyp";"IBAN";"Soll";"Haben"\n'
    '"2026-02-03";"2026-02-03";"Gebucht";"Ich";"Bäckerei Müller";"Brötchen";"Ausgang";"DE02120300000000202051";"4,20";""\n'
    '"2026-02-05";"2026-02-05";"Gebucht";"Muster GmbH";"Ich";"Lohn";"Eingang";"DE02500105170137075030";"";"2500,00"\n'
    '"Kontostand";"";"";"";"";"";"";"";"";"1.234,00"\n'
).encode("utf-8-sig")

# Englisch: Komma, 1,234.56, Vorzeichen-Spalte
EN = (
    "Date,Description,Amount,Debit/Credit,Payee\n"
    "2026-03-01,Coffee,\"3.50\",Debit,Cafe\n"
    "2026-03-02,Refund,\"1,234.56\",Credit,Shop\n"
).encode("utf-8")


class Zahlen(unittest.TestCase):
    def test_betraege(self):
        for text, want in [
            ("-13,70", -13.7), ("3.000,00", 3000.0), ("-1.234,56", -1234.56), ("1,234.56", 1234.56), ("1234.56", 1234.56),
            ("12,34-", -12.34), ("12,34 EUR", 12.34), ("+5,00", 5.0), ("1.234", 1234.0), ("(7,50)", -7.5), ("0,5", 0.5),
            ("1'234.50", 1234.5), ("1.234.567,89", 1234567.89),
        ]:
            self.assertEqual(cv.parse_amount(text), want, text)
        for bad in ("", "abc", "--", "12,3,4x"):
            self.assertIsNone(cv.parse_amount(bad), bad)

    def test_datum(self):
        self.assertEqual(cv.parse_date("02.01.26"), "2026-01-02")
        self.assertEqual(cv.parse_date("31.01.2026"), "2026-01-31")
        self.assertEqual(cv.parse_date("2026-01-31 12:30:00"), "2026-01-31")
        self.assertEqual(cv.parse_date("31/01/2026"), "2026-01-31")
        self.assertEqual(cv.parse_date("01/31/2026", "mdy"), "2026-01-31")
        self.assertIsNone(cv.parse_date("31.02.2026"))
        self.assertIsNone(cv.parse_date("Kontostand"))


class Erkennung(unittest.TestCase):
    def test_sparkasse(self):
        a = cv.analyse(SPK)
        self.assertTrue(a["ok"], a["problems"])
        self.assertEqual((a["encoding"], a["delimiter"], a["header_row"], a["count"]), ("cp1252", ";", 0, 3))
        b = a["bookings"]
        self.assertEqual((b[0]["date"], b[0]["amount"], b[0]["type"], b[0]["counterparty"]), ("2026-01-02", -13.7, "KARTENZAHLUNG", "Der Dorfladen"))
        self.assertEqual(b[0]["iban"], "DE89370400440532013000")
        self.assertEqual((b[1]["amount"], b[1]["purpose"]), (3000.0, "Gehalt Januar"))
        self.assertEqual((b[2]["amount"], b[2]["valuta"], b[2]["iban"]), (-1234.56, "2026-01-21", None))
        self.assertEqual((a["von"], a["bis"], a["summe"]), ("2026-01-02", "2026-01-20", 1751.74))
        self.assertTrue(all(len(x["key"]) == 16 for x in b))

    def test_vorspann_soll_haben(self):
        a = cv.analyse(DEB)
        self.assertTrue(a["ok"], a["problems"])
        self.assertEqual((a["header_row"], a["count"], a["skipped"]), (3, 2, 1))  # Fußzeile "Kontostand" übersprungen
        self.assertEqual([x["amount"] for x in a["bookings"]], [-4.2, 2500.0])
        self.assertEqual(a["bookings"][0]["counterparty"], "Bäckerei Müller")

    def test_englisch_mit_kennzeichen(self):
        a = cv.analyse(EN)
        self.assertTrue(a["ok"], a["problems"])
        self.assertEqual(a["delimiter"], ",")
        self.assertEqual([x["amount"] for x in a["bookings"]], [-3.5, 1234.56])

    def test_ohne_kopfzeile(self):
        a = cv.analyse(b"foo;bar\n1;2\n")
        self.assertFalse(a["ok"])
        self.assertIn("Kopfzeile", a["error"])

    def test_binaer(self):
        self.assertFalse(cv.analyse(b"\x00\x01\x02abc")["ok"])


class Zuordnung(unittest.TestCase):
    def test_manuell_und_vorzeichen(self):
        a = cv.analyse(SPK)
        f = dict(a["fields"])
        f["purpose"] = [4, 5]  # Zweck + Name zusammen
        m = cv.analyse(SPK, {"fields": f, "options": {"invert": True}})
        self.assertEqual(m["mapping_source"], "manuell")
        self.assertEqual(m["bookings"][0]["amount"], 13.7)
        self.assertEqual(m["bookings"][0]["purpose"], "Einkauf Märkte Der Dorfladen")

    def test_fehlende_pflichtspalte(self):
        a = cv.analyse(SPK, {"fields": {"date": 1}})
        self.assertFalse(a["ok"])
        self.assertTrue(any("Betrag" in p for p in a["problems"]))

    def test_profil_gleiche_kopfzeile(self):
        a = cv.analyse(SPK)
        prof = {"header": a["signature"], "fields": {**a["fields"], "amount": a["fields"]["amount"]}, "options": {"invert": True}}
        b = cv.analyse(SPK, None, [prof])
        self.assertEqual(b["mapping_source"], "profil")
        self.assertEqual(b["bookings"][0]["amount"], 13.7)
        other = cv.analyse(EN, None, [prof])
        self.assertEqual(other["mapping_source"], "auto")


class Zusammenfuehren(unittest.TestCase):
    def test_streng_bei_unlesbarem_betrag(self):
        bad = SPK.replace(b"-13,70", b"x13,70")
        r = cv.build_import([("a.csv", bad)])
        self.assertIsNone(r["payload"])
        self.assertTrue(any("Betrag nicht lesbar" in p for p in r["problems"]))

    def test_payload_und_ergaenzen(self):
        r = cv.build_import([("spk.csv", SPK)])
        self.assertEqual((r["new"], r["format"]), (3, "csv"))
        st = r["payload"]["statements"][0]
        self.assertEqual((st["anzahl"], st["saldo_ok"], st["endsaldo"]), (3, None, None))
        # zweite Datei ergänzt, gleiche Datei ersetzt die alte Meldung (kein Doppel)
        r2 = cv.build_import([("deb.csv", DEB), ("spk.csv", SPK)], existing=r["payload"])
        self.assertEqual(len(r2["payload"]["statements"]), 2)
        self.assertEqual(len(r2["payload"]["bookings"]), 5)

    def test_eindeutige_schluessel_bei_gleichen_umsaetzen(self):
        twice = SPK + SPK.split(b"\r\n")[1] + b"\r\n"
        r = cv.build_import([("t.csv", twice)])
        keys = [b["key"] for b in r["payload"]["bookings"]]
        self.assertEqual(len(keys), len(set(keys)))

    def test_import_kette_mit_duplikaterkennung(self):
        r = cv.build_import([("spk.csv", SPK)])
        new = r["payload"]["bookings"]
        plan1 = bk.plan_import({}, new, {}, {}, {}, lambda n: f"name:{n}")
        self.assertEqual(plan1["stats"]["neu"], 3)
        existing = {f"b{i}": rec for i, rec in enumerate(plan1["add"])}
        plan2 = bk.plan_import(existing, new, {}, {}, {}, lambda n: f"name:{n}")
        self.assertEqual(plan2["stats"].get("duplikate"), 3)
        self.assertEqual(plan2["stats"].get("neu", 0), 0)


if __name__ == "__main__":
    unittest.main()
