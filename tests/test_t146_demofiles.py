"""T-146: Beispieldateien zu den Demo-Daten (erfundene PDFs unter testdaten/demo) werden von den Importen ohne Fehler gelesen.

Start: python -X utf8 -I tests/test_t146_demofiles.py
Die Dateien entstehen per Skript (testdaten/demo/make_demo_dateien.py) aus den Demo-Daten mit Stand 8.12.2026. Der Test erzeugt sie noch einmal im
Speicher und vergleicht mit den abgelegten Dateien, prüft dann die beiden Importe (Wertpapierabrechnung, Kontoauszug) gegen die Demo-Daten.
"""

import importlib.util
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEMO = ROOT / "testdaten" / "demo"
if not (DEMO / "make_demo_dateien.py").exists():  # in der Veröffentlichungskopie liegen die Beispieldateien nicht
    raise unittest.SkipTest("testdaten/demo nicht vorhanden (nur im Entwicklungsordner)")
spec = importlib.util.spec_from_file_location("make_demo_dateien", DEMO / "make_demo_dateien.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)
STORE, MODS = gen.load()
DEPOT_FILES = sorted(p for p in DEMO.glob("Wertpapierabrechnung*.pdf"))
BANK_FILES = sorted(p for p in DEMO.glob("Kontoauszug*.pdf"))


class FilesAreCurrent(unittest.TestCase):
    def test_files_exist_and_match_the_script(self):
        wanted = {**gen.depot_documents(STORE, MODS), **gen.statements(STORE, MODS)}
        self.assertEqual({p.name for p in DEPOT_FILES + BANK_FILES}, set(wanted))
        for name, lines in wanted.items():
            self.assertEqual((DEMO / name).read_bytes(), gen.build_pdf(lines, name.replace(".pdf", "")), f"{name} ist nicht aktuell (Skript erneut ausführen)")

    def test_only_invented_content(self):
        for p in DEPOT_FILES + BANK_FILES:
            text = MODS["bankstatement"].pdf_text(p.read_bytes())
            self.assertNotRegex(text, r"@")
            for iban in re.findall(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}\s?[A-Z0-9]{0,4}\b", text):
                self.assertTrue(iban.replace(" ", "").startswith("DE00000000000000000"), iban)  # nur die ungültige Demo-IBAN
            self.assertIn("Demo", text)


class SecuritiesStatement(unittest.TestCase):
    def setUp(self):
        dp = MODS["depotpdf"]
        self.res = dp.build_import([(p.name, dp.pdf_text(p.read_bytes())) for p in DEPOT_FILES])
        self.plan = dp.plan_import(STORE.depots, STORE.positions, STORE.transactions, self.res["payload"])

    def test_read_without_errors(self):
        self.assertEqual((self.res["skipped"], self.res["doppelt"], self.res["problems"]), ([], [], []))
        self.assertEqual([d["buchungen"] for d in self.res["documents"]], [3, 2])

    def test_matches_the_demo_depot(self):
        st = self.plan["stats"]
        self.assertEqual((st["neu"], st["vorhanden"], st["depot_unbekannt"], st["position_fehlt"], st["positionen_neu"]), (3, 2, 0, 0, 0))  # kein Depot, keine Position fehlt
        self.assertEqual(self.plan["hinweise"], [])
        by = {(r["name"], r["date"]): r["status"] for r in self.plan["rows"]}
        self.assertEqual(by[("Demo Anleihen-Fonds", "2026-06-18")], "vorhanden")  # Wiederanlage steht schon in den Demo-Daten
        self.assertEqual(by[("Demo Geldmarkt-Fonds", "2026-10-02")], "vorhanden")  # Verkauf mit abweichendem Datum
        self.assertEqual(by[("Demo Rohstoff-Fonds", "2026-10-16")], "neu")

    def test_holdings_agree_after_import(self):
        self.assertEqual(len(self.plan["abgleich"]), 3)
        self.assertTrue(all(a["ok"] for a in self.plan["abgleich"]), self.plan["abgleich"])
        self.assertEqual({a["laut_abrechnung"] for a in self.plan["abgleich"]}, {31.1, 20.0, 11.0})


class AccountStatements(unittest.TestCase):
    def setUp(self):
        bs = MODS["bankstatement"]
        self.res = bs.build_import([(p.name, bs.pdf_text(p.read_bytes())) for p in BANK_FILES])

    def test_read_without_errors_and_balances_agree(self):
        self.assertEqual((self.res["problems"], self.res["skipped"]), ([], []))
        self.assertTrue(all(s["saldo_ok"] for s in self.res["statements"]))
        self.assertEqual({s["layout"] for s in self.res["statements"]}, {"sparkasse"})
        giro = next(v for v in STORE.accounts.values() if v["name"] == "Demo-Girokonto")
        self.assertEqual({s["own_iban"] for s in self.res["statements"]}, {giro["number"].replace(" ", "")})  # gehört zum Demo-Girokonto

    def test_gap_in_the_chain(self):
        gaps = self.res["luecken"]
        self.assertEqual(len(gaps), 1)
        self.assertEqual((gaps[0]["von"], gaps[0]["bis"], gaps[0]["datei"]), ("2026-08-29", "2026-09-30", "Kontoauszug 2026-10 (Demo).pdf"))
        flags = {s["datei"]: s["anschluss_ok"] for s in self.res["statements"]}
        self.assertEqual(list(flags.values()), [True, True, False])
        self.assertTrue(any("Lücke" in h for h in self.res["hinweise"]))

    def test_statements_overlap_the_demo_bookings(self):
        bk = MODS["bookings"]
        plan = bk.plan_import(STORE.bookings, self.res["payload"]["bookings"], STORE.items, STORE.accounts, STORE.rules, STORE.category_by_name)
        self.assertGreater(plan["stats"]["duplikate"], 50)  # fast alles kennt FinanzCheck schon (aus den Demo-Daten)


if __name__ == "__main__":
    unittest.main(verbosity=1)
