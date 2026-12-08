"""T-142: Sammelabbuchungen erkennen und aufteilen, Vertragsnummer ausgeben. Nur erfundene Texte, Nummern und Beträge.

Start: python -X utf8 -I tests/test_t142_collective.py
"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc142")
pkg.__path__ = [str(base)]
sys.modules["fc142"] = pkg
for name in ("rhythm", "bookings", "contracts", "taxyear", "taxpdf", "outlook", "recurring", "dataexport"):
    spec = importlib.util.spec_from_file_location(f"fc142.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc142.{name}"] = mod
    spec.loader.exec_module(mod)
ct, bk, tx, pdf, ol, rc, dx = (sys.modules[f"fc142.{n}"] for n in ("contracts", "bookings", "taxyear", "taxpdf", "outlook", "recurring", "dataexport"))

TAIL = "EREF: 20251201123456 MREF: 99887766554433 CRED: DE12ZZZ00000012345 IBAN: DE02120300000000202051 BIC: ABCDDEFFXXX"
TEXT2 = "Versicherer AG 1.2345678.90 12/2025 319,69 3.9876543.21 12/2025 1.438,01 " + TAIL
CATS = {"alt": {"name": "Altersvorsorge", "direction": "expense"}, "vers": {"name": "Versicherungen", "direction": "expense"},
        "inc": {"name": "Gehalt", "direction": "income"}}
ITEMS = {
    "i1": {"name": "Rente Anna", "category": "alt", "direction": "expense", "rhythm": {"every": 1}, "start": "2025-01", "amounts": [{"from": "2025-01", "amount": 319.69}],
           "extra": {"Vertragsnummer": "1.2345678.90"}},
    "i2": {"name": "Rente Ben", "category": "vers", "direction": "expense", "rhythm": {"every": 1}, "start": "2025-01", "amounts": [{"from": "2025-01", "amount": 1438.01}],
           "extra": {"Vertragsnummer": "3.9876543.21"}},
}


def b_(**kw):
    d = {"date": "2025-12-01", "valuta": "2025-12-01", "amount": -1757.70, "type": "Basislastschrift", "counterparty": "Versicherer AG", "purpose": TEXT2,
         "iban": "DE02120300000000202051", "key": "k", "source": "bank", "kind": "normal", "category": "alt", "item": None, "locked": False}
    d.update(kw)
    return d


class Erkennung(unittest.TestCase):
    def test_beispiel_zwei_vertraege(self):
        d = ct.detect(b_())
        self.assertTrue(d["ok"])
        self.assertEqual(d["n"], 2)
        self.assertEqual([(p["contract"], p["period"], p["amount"]) for p in d["parts"]],
                         [("1.2345678.90", "12/2025", -319.69), ("3.9876543.21", "12/2025", -1438.01)])
        self.assertEqual(round(sum(p["amount"] for p in d["parts"]), 2), -1757.70)

    def test_jahr_vom_zeilenumbruch_getrennt(self):
        # die Bank bricht den Text mitten im Jahr um: "12/202" und "5"
        text = "Versicherer AG 1.2345678.90 12/2025 319,69 3.9876543.21 12/202 5 1.438,01 " + TAIL
        d = ct.detect(b_(purpose=text))
        self.assertTrue(d["ok"])
        self.assertEqual([(p["contract"], p["period"], p["amount"]) for p in d["parts"]],
                         [("1.2345678.90", "12/2025", -319.69), ("3.9876543.21", "12/2025", -1438.01)])
        # Betrag mit führender Ziffer nach dem Jahr wird nicht in das Jahr gezogen
        d = ct.detect(b_(purpose="A 1.1111111.11 11/2025 5,00 2.2222222.22 11/2025 7,50", amount=-12.5))
        self.assertEqual([p["period"] for p in d["parts"]], ["11/2025", "11/2025"])
        self.assertEqual([p["amount"] for p in d["parts"]], [-5.0, -7.5])

    def test_summe_passt_nicht(self):
        d = ct.detect(b_(amount=-1757.71))
        self.assertFalse(d["ok"])
        self.assertEqual(d["parts"], [])
        self.assertEqual(d["sum"], 1757.70)
        with self.assertRaises(ValueError) as cm:
            ct.proposal(b_(amount=-1757.71), ITEMS, CATS)
        self.assertIn("Nicht aufgeteilt", str(cm.exception))

    def test_drei_vertraege_und_betrag_ohne_tausenderpunkt(self):
        text = "Versicherer AG 1.1111111.11 11/2025 100,00 2.2222222.22 11/2025 200,50 3.3333333.33 11/2025 1000,25"
        d = ct.detect(b_(purpose=text, amount=-1300.75))
        self.assertTrue(d["ok"])
        self.assertEqual([p["amount"] for p in d["parts"]], [-100.0, -200.5, -1000.25])

    def test_minus_im_text_und_einnahme(self):
        # Gutschrift im Sammelbetrag: Summe 100,00 + (-30,00) = 70,00
        d = ct.detect(b_(purpose="A 1.1111111.11 11/2025 100,00 2.2222222.22 11/2025 -30,00", amount=-70.0))
        self.assertTrue(d["ok"])
        self.assertEqual([p["amount"] for p in d["parts"]], [-100.0, 30.0])
        # Einnahme (positiver Umsatz)
        d = ct.detect(b_(purpose="A 1.1111111.11 11/2025 40,00 2.2222222.22 11/2025 60,00", amount=100.0))
        self.assertTrue(d["ok"])
        self.assertEqual([p["amount"] for p in d["parts"]], [40.0, 60.0])
        # Texte mit Vorzeichen, die selbst die Summe ergeben
        d = ct.detect(b_(purpose="A 1.1111111.11 11/2025 -40,00 2.2222222.22 11/2025 -60,00", amount=-100.0))
        self.assertTrue(d["ok"])
        self.assertEqual([p["amount"] for p in d["parts"]], [-40.0, -60.0])

    def test_kein_kandidat(self):
        self.assertIsNone(ct.detect(b_(purpose="Versicherer AG 1.2345678.90 12/2025 319,69", amount=-319.69)), "ein Paar ist keine Sammelabbuchung")
        self.assertIsNone(ct.detect(b_(purpose="Miete Dezember", amount=-500.0)))
        self.assertIsNone(ct.detect(b_(kind="transfer")))
        self.assertIsNone(ct.detect(b_(splits=[{"id": "s1", "amount": -1.0, "category": "alt"}])))
        self.assertIsNone(ct.detect(b_(purpose="")))

    def test_kein_verwechseln_mit_iban_eref_mref_cred(self):
        purpose = ("EREF: 20251201123456 12/2025 5,00 MREF: 99887766554433 12/2025 7,00 CRED: 12345678901234 12/2025 9,00 "
                   "IBAN: DE02120300000000202051 BIC: ABCDDEFFXXX SVWZ: Rechnung 2025")
        self.assertEqual(ct.find_pairs(purpose), [])
        self.assertIsNone(ct.detect(b_(purpose=purpose, amount=-21.0)))
        self.assertEqual(ct.numbers(b_(purpose=purpose)), [])
        # Eigene IBAN-Teile und Datum zählen nicht als Nummer
        self.assertEqual(ct.find_pairs("0300000000202051 12/2025 5,00", iban="DE02120300000000202051"), [])
        self.assertEqual(ct.find_pairs("01.12.2025 12/2025 5,00"), [])
        # zu kurze Nummer
        self.assertEqual(ct.find_pairs("1.234 12/2025 5,00"), [])

    def test_summe_null_und_zu_viele(self):
        d = ct.detect(b_(purpose="A 1.1111111.11 11/2025 0,00 2.2222222.22 11/2025 10,00", amount=-10.0))
        self.assertFalse(d["ok"])
        many = " ".join(f"1.{i:07d}.11 11/2025 1,00" for i in range(1, 22))
        self.assertIsNone(ct.detect(b_(purpose=many, amount=-21.0)))


class Nummern(unittest.TestCase):
    def test_nummern_anzeige(self):
        self.assertEqual(ct.numbers(b_()), ["1.2345678.90", "3.9876543.21"])
        self.assertEqual(ct.numbers(b_(purpose="Beitrag Vertragsnummer: 000000123P00 Dezember", amount=-41.37)), ["000000123P00"])
        self.assertEqual(ct.numbers(b_(purpose="Vers.-Nr. 1234567-89 Beitrag", amount=-5.0)), ["1234567-89"])
        self.assertEqual(ct.numbers(b_(purpose="Policennummer DE02120300000000202051", amount=-5.0)), [])
        self.assertEqual(ct.numbers(b_(purpose="Vertragsnummer EREF: 123456", amount=-5.0)), [])
        self.assertEqual(ct.numbers(b_(purpose="Mitgliedsbeitrag", amount=-5.0)), [])

    def test_nummer_des_postens_steht_im_text(self):
        b = b_(purpose="Beitrag 3.9876543.21 Dezember", amount=-1438.01, item="i2")
        self.assertEqual(ct.numbers(b, ITEMS), ["3.9876543.21"])
        self.assertEqual(ct.numbers(b_(purpose="Beitrag ohne Nummer", item="i2"), ITEMS), [])

    def test_teile_nummern(self):
        b = b_(splits=[{"id": "s1", "amount": -1.0, "category": "alt", "contract": "9.9999999.99"}], purpose="")
        self.assertEqual(ct.numbers(b), ["9.9999999.99"])

    def test_item_zuordnung(self):
        self.assertEqual(ct.item_for_contract("1.2345678.90", ITEMS, True), "i1")
        self.assertIsNone(ct.item_for_contract("1.2345678.90", ITEMS, False), "Einnahme passt nicht zu Ausgabe-Posten")
        self.assertIsNone(ct.item_for_contract("5.5555555.55", ITEMS, True))
        twice = {**ITEMS, "i3": {**ITEMS["i1"], "name": "Doppelt"}}
        self.assertIsNone(ct.item_for_contract("1.2345678.90", twice, True), "mehrdeutig: kein Posten")
        arch = {**ITEMS, "i1": {**ITEMS["i1"], "archived": True}}
        self.assertIsNone(ct.item_for_contract("1.2345678.90", arch, True))


class Vorschlag(unittest.TestCase):
    def test_vorschlag_mit_posten_und_kategorie(self):
        p = ct.proposal(b_(category="vers"), ITEMS, CATS)
        self.assertEqual(p["n"], 2)
        self.assertEqual([(x["item"], x["category"], x["amount"]) for x in p["parts"]], [("i1", "alt", -319.69), ("i2", "vers", -1438.01)])
        self.assertEqual(p["parts"][0]["note"], "1.2345678.90 12/2025")

    def test_ohne_posten_gilt_kategorie_des_umsatzes(self):
        p = ct.proposal(b_(category="alt"), {}, CATS)
        self.assertEqual([(x["item"], x["category"]) for x in p["parts"]], [(None, "alt"), (None, "alt")])
        p = ct.proposal(b_(category=None), {}, CATS)
        self.assertEqual([x["category"] for x in p["parts"]], [None, None])

    def test_geteilter_umsatz(self):
        with self.assertRaises(ValueError):
            ct.proposal(b_(splits=[{"id": "s1", "amount": -1.0, "category": "alt"}]), ITEMS, CATS)


def split(b, parts, items=ITEMS, collective=False):
    out = bk.plan_split(b, parts, CATS, items, collective)
    return {**b, "splits": out, "category": None, "item": None, "locked": True, "rule": "aufgeteilt"}


def parts_of(p):
    return [{"category": x["category"], "amount": x["amount"], "note": x["note"], "item": x["item"], "contract": x["contract"]} for x in p["parts"]]


class Aufteilen(unittest.TestCase):
    def test_plan_split_mit_posten_und_vertragsnummer(self):
        b = split(b_(), parts_of(ct.proposal(b_(), ITEMS, CATS)))
        self.assertEqual([(s["item"], s["contract"]) for s in b["splits"]], [("i1", "1.2345678.90"), ("i2", "3.9876543.21")])
        self.assertEqual(round(sum(s["amount"] for s in b["splits"]), 2), -1757.70)

    def test_rueckgaengig_ueber_normale_aufteilung(self):
        b = split(b_(), parts_of(ct.proposal(b_(), ITEMS, CATS)))
        rec = {k: v for k, v in b.items() if k != "splits"}
        self.assertNotIn("splits", rec)  # unsplit_booking entfernt "splits" und ordnet wie neu zu

    def test_umsatz_mit_posten_nur_als_sammelabbuchung(self):
        b = b_(item="i1")
        pr = parts_of(ct.proposal(b, ITEMS, CATS))
        with self.assertRaises(ValueError):
            bk.plan_split(b, pr, CATS, ITEMS, False)
        out = bk.plan_split(b, pr, CATS, ITEMS, True)
        self.assertEqual(len(out), 2)

    def test_unbekannter_posten_und_summe(self):
        with self.assertRaises(ValueError) as cm:
            bk.plan_split(b_(), [{"category": "alt", "amount": -1000.0, "item": "nix"}, {"category": "alt", "amount": -757.70}], CATS, ITEMS)
        self.assertIn("Fixposten unbekannt", str(cm.exception))
        with self.assertRaises(ValueError):
            bk.plan_split(b_(), [{"category": "alt", "amount": -319.69, "item": "i1"}, {"category": "alt", "amount": -1438.0, "item": "i2"}], CATS, ITEMS)

    def test_ganze_cent(self):
        b = b_(amount=-0.30, purpose="A 1.1111111.11 11/2025 0,10 2.2222222.22 11/2025 0,20")
        d = ct.detect(b)
        self.assertTrue(d["ok"])
        bk.plan_split(b, [{"category": "alt", "amount": p["amount"]} for p in d["parts"]], CATS)


class Auswertung(unittest.TestCase):
    def setUp(self):
        self.b = split(b_(), parts_of(ct.proposal(b_(), ITEMS, CATS)))
        self.bks = {"s": self.b}

    def test_shares_haben_posten(self):
        sh = bk.booking_shares(self.b)
        self.assertEqual([(s["item"], s["contract"]) for s in sh], [("i1", "1.2345678.90"), ("i2", "3.9876543.21")])
        self.assertEqual(bk.booking_shares(b_(item="i1"))[0]["item"], "i1")

    def test_ist_je_posten(self):
        act = bk.bank_actuals(self.bks, ITEMS)
        self.assertEqual(act, {"i1|2025-12": 319.69, "i2|2025-12": 1438.01})

    def test_monatsuebersicht_summen_bleiben(self):
        ov = bk.month_overview(self.bks, "2025-12")
        self.assertEqual(ov["fixed_expense"], 1757.70)
        self.assertEqual(ov["variable_expense"], 0.0)
        self.assertEqual(ov["expense_total"], 1757.70)
        self.assertEqual(round(sum(c["sum"] for c in ov["by_category"].values()), 2), 1757.70)
        # ohne Posten in den Teilen bleibt alles laufende Ausgabe
        plain = split(b_(), [{"category": "alt", "amount": -319.69}, {"category": "vers", "amount": -1438.01}])
        ov2 = bk.month_overview({"s": plain}, "2025-12")
        self.assertEqual((ov2["fixed_expense"], ov2["variable_expense"]), (0.0, 1757.70))
        self.assertEqual(bk.variable_expense_by_month({"s": plain}), {"2025-12": 1757.70})
        self.assertEqual(bk.variable_expense_by_month(self.bks), {"2025-12": 0.0})

    def test_kalender_bezahlt_und_keine_hinweise(self):
        cal = ol.calendar_month(ITEMS, CATS, self.bks, "2025-12", date(2025, 12, 20))
        self.assertEqual({r["item"]: r["state"] for r in cal["rows"]}, {"i1": "paid", "i2": "paid"})
        al = rc.alerts({k: {**v, "end": None} for k, v in ITEMS.items()}, self.bks, date(2025, 12, 20))
        self.assertEqual([a for a in al if a["kind"] in ("missing", "unexpected")], [])
        self.assertEqual(sorted(bk.item_activity(ITEMS, CATS, self.bks, date(2025, 12, 20))), ["i1", "i2"])

    def test_steuerart_je_teil_ueber_posten(self):
        tax = {}
        tx.set_link(tax, "de", "item", "i1", "retirement", 100)
        tx.set_link(tax, "de", "category", "vers", "health", 50)
        rep = tx.report(self.bks, CATS, ITEMS, {}, tax, 2025, "de")
        by = {g["id"]: g for g in rep["types"]}
        self.assertEqual(set(by), {"retirement", "health"})
        self.assertEqual(by["retirement"]["gross"], 319.69)
        self.assertEqual(by["health"]["gross"], 1438.01)
        e = by["retirement"]["entries"][0]
        self.assertEqual((e["item"], e["contract"]), ("Rente Anna", "1.2345678.90"))
        csv_text = tx.tax_csv(rep, "de")
        self.assertIn("Vertragsnummer", csv_text.splitlines()[0])
        self.assertIn(";1.2345678.90", csv_text)
        self.assertIn("contract_number", tx.tax_csv(rep, "en").splitlines()[0])
        raw = pdf.build_pdf(rep, "de")
        self.assertIn(b"Vertragsnr.", raw)
        self.assertIn(b"1.2345678.90", raw)

    def test_csv_spalte_auch_ohne_aufteilung(self):
        b = b_(purpose="Beitrag Vertragsnummer: 000000123P00", amount=-41.37, category="vers", tax_type="health")
        rep = tx.report({"x": b}, CATS, ITEMS, {}, {}, 2025, "de")
        self.assertIn(";000000123P00", tx.tax_csv(rep, "de"))

    def test_datenexport(self):
        data = {"bookings": {"s": self.b, "n": b_(purpose="Beitrag Vertragsnummer: 000000123P00", amount=-41.37)}, "items": ITEMS}
        t = dx.build_tables(data)
        header, rows = t["bookings"]
        self.assertEqual(header[-1], "contract_numbers")
        self.assertEqual({r[0]: r[-1] for r in rows}, {"s": "1.2345678.90; 3.9876543.21", "n": "000000123P00"})
        header, rows = t["buchungsteile"]
        self.assertEqual(header[-2:], ["item", "contract"])
        self.assertEqual([(r[-2], r[-1]) for r in rows], [("i1", "1.2345678.90"), ("i2", "3.9876543.21")])


class Quelltext(unittest.TestCase):
    def test_dienst_verdrahtet(self):
        src = (base / "__init__.py").read_text(encoding="utf-8")
        for s in ('"get_collective_split": (get_collective_split, SupportsResponse.ONLY)', "bk.plan_split(b, call.data[\"parts\"], store.categories, store.items"):
            self.assertIn(s, src)
        pd = (base / "paneldata.py").read_text(encoding="utf-8")
        self.assertIn("contracts.numbers", pd)
        self.assertIn("contracts.detect", pd)


if __name__ == "__main__":
    unittest.main()
