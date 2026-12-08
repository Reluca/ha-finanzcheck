"""Posten-Zuordnung über Namenswörter nur mit passendem Betrag (Aufgabe T-118).

Start: python -X utf8 -I tests/test_t118_item_amount.py
"""

import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc118")
pkg.__path__ = [str(base)]
sys.modules["fc118"] = pkg
for name in ("const", "migrations", "rhythm", "bookings"):
    spec = importlib.util.spec_from_file_location(f"fc118.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc118.{name}"] = mod
    spec.loader.exec_module(mod)
bk = sys.modules["fc118.bookings"]


def b(**kw):
    x = {"date": "2026-03-10", "valuta": "2026-03-10", "amount": 125.0, "type": "Gutschrift", "counterparty": "", "purpose": "", "iban": None, "key": "k"}
    x.update(kw)
    return x


def item(name, *amounts, direction="income", contract=None, **kw):
    it = {"name": name, "direction": direction, "category": "c", "extra": {}, "amounts": [{"from": f, "amount": a} for f, a in amounts]}
    if contract:
        it["extra"] = {"Vertragsnummer": contract}
    it.update(kw)
    return it


ITEMS = {"i_nk": item("Nebenkosten Musterfrau Beispiel", ("2026-01", 125.0))}
TEXT = dict(counterparty="Musterversicherung AG", purpose="Erstattung fuer MUSTERFRAU, BEISPIEL Rechnung 4711")


class NamensWoerter(unittest.TestCase):
    def test_betrag_passt_nicht_kein_posten(self):
        self.assertIsNone(bk.match_item(b(**TEXT, amount=567.85), ITEMS))

    def test_betrag_passt_posten(self):
        self.assertEqual(bk.match_item(b(**TEXT, amount=125.0), ITEMS), "i_nk")
        self.assertEqual(bk.match_item(b(**TEXT, amount=130.0), ITEMS), "i_nk")  # innerhalb 15 %
        self.assertIsNone(bk.match_item(b(**TEXT, amount=150.0), ITEMS))  # 20 % darüber

    def test_vollstaendiger_postenname_ohne_betragspruefung(self):
        it = {"i_s": item("Nebenkosten Musterfrau Beispiel", ("2026-01", 125.0))}
        self.assertEqual(bk.match_item(b(counterparty="Amt", purpose="Nebenkosten Musterfrau Beispiel Nachzahlung", amount=567.85), it), "i_s")

    def test_vertragsnummer_ohne_betragspruefung(self):
        it = {"i_v": item("Strom Abschlag", ("2026-01", 80.0), direction="expense", contract="VN-998877")}
        self.assertEqual(bk._contract_numbers(it["i_v"]), ["vn998877"])
        self.assertEqual(bk.match_item(b(counterparty="Stadtwerke", purpose="Abrechnung VN 998877 Nachzahlung", amount=-640.0), it), "i_v")

    def test_gleichstark_bleibt_nicht_eindeutig(self):
        two = {"i_a": item("Nebenkosten Musterfrau Beispiel", ("2026-01", 125.0)), "i_b": item("Beitrag Musterfrau Beispiel", ("2026-01", 125.0))}
        self.assertIsNone(bk.match_item(b(**TEXT, amount=125.0), two))

    def test_schwankende_betraege_ueber_planhistorie(self):
        # Beitragsänderung: Plan 125 bis Februar, 140 ab März; Umsatz im Februar mit dem neuen Betrag bleibt zuordenbar
        it = {"i_h": item("Nebenkosten Musterfrau Beispiel", ("2026-01", 125.0), ("2026-03", 140.0))}
        self.assertEqual(bk.match_item(b(**TEXT, date="2026-02-27", amount=140.0), it), "i_h")
        self.assertIsNone(bk.match_item(b(**TEXT, date="2026-02-27", amount=300.0), it))

    def test_wortanfang_mit_betrag_wie_bisher(self):
        it = {"i_solar": item("Solarenergie produziert", ("2026-01", 65.0))}
        self.assertEqual(bk.match_item(b(counterparty="Stadtwerke", purpose="SOLAR-VERGUETUNG", amount=65.0), it), "i_solar")
        self.assertIsNone(bk.match_item(b(counterparty="Stadtwerke", purpose="SOLAR-VERGUETUNG", amount=400.0), it))

    def test_klassifizierung_faellt_auf_standardregel_zurueck(self):
        c = bk.classify(b(**TEXT, amount=567.85), ITEMS, {}, {})
        self.assertIsNone(c["item"])
        self.assertEqual(c["category_name"], "Erstattungen")  # Standardregel "erstattung"
        self.assertEqual(bk.classify(b(**TEXT, amount=125.0), ITEMS, {}, {})["item"], "i_nk")


if __name__ == "__main__":
    unittest.main()
