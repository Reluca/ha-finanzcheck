"""T-136: Wertpapierabrechnungen (PDF) lesen, abgleichen und importieren (ERFUNDENE Texte im Layout des unterstützten Anbieters).

Start: python -X utf8 -I tests/test_t136_depotpdf.py
Die Texte entsprechen dem, was pypdf im Layout-Modus liefert (Zeilen wie im Druckbild). Namen, Nummern, Beträge und Fonds sind erfunden;
die ISINs sind öffentliche Beispiel-ISINs.
"""

import importlib.util
import pathlib
import sys
import types
import unittest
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
pkg = types.ModuleType("fc136")
pkg.__path__ = [str(base)]
sys.modules["fc136"] = pkg
for name in ("const", "migrations", "rhythm", "bookings", "store", "depotpdf"):
    spec = importlib.util.spec_from_file_location(f"fc136.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc136.{name}"] = mod
    spec.loader.exec_module(mod)
dp = sys.modules["fc136.depotpdf"]
FinanzStore = sys.modules["fc136.store"].FinanzStore

ISIN_A, ISIN_B, ISIN_C = "DE0005140008", "US0378331005", "FR0000120271"
HEAD = """Gern berät Sie:
Beispielbank eG
UnionDepot:         11112222
Depotinhaber:
Max Muster
12. März 2026
Abrechnung Nr. {nr}
"""
TABLE_HEAD = """Buchungs-/         Umsatzart                    Betrag/EUR        Ausgabe-         Preis/EUR          Anteile
Preisdatum                                                aufschlag %
"""
TAIL = """Fortsetzung auf Seite 2
UnionDepot:      11112222         XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
Depotinhaber:                     XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
Steuerübersicht per 12.03.2026
Freistellungsauftrag   gültig bis auf Widerruf
erteilter Freistellungsauftrag in EUR:      1.000,00
Depotübersicht zum 12.03.2026
1111222201     Strategie Beispiel                       1.234,56 EUR
Beispiel Welt Fonds                              10,000      100,00     EUR
Gesamt-Depotwert      1.234,56 EUR
"""

# Gruppenabrechnung: zwei Fonds in einem Unterdepot, Anlage mit Fondsname und zwei Datumszeilen
GROUP = HEAD.format(nr=1) + f"""Unterdepot-Nr.:         1111222201
Fonds:          Beispiel Welt Fonds                                       ISIN: {ISIN_A}
                Beispiel Anleihen Fonds                                   ISIN: {ISIN_B}
Hinweis:        Strategie Beispiel
""" + TABLE_HEAD + """                Vortrag   Beispiel Welt Fonds                                                                          0,000
                Vortrag   Beispiel Anleihen Fonds                                                                      2,000
Beispiel Welt Fonds
12.03.2026
11.03.2026      Anlage                                  500,00                                           50,00                    10,000
Handelszeit: 14:37 UTC, Handelsort: OFF-EXCHANGE TRANSACTIONS - LISTED
Beispiel Anleihen Fonds
15.03.2026
12.03.2026      Anlage                                  150,00                                           25,00                     6,000
                Kauf                                    650,00                  0,00
                zu Lasten IBAN DE00 0000 0000 0000 00XX XX
                Bestand  Beispiel Welt Fonds   am 15.03.2026                                                                    10,000
                Bestand  Beispiel Anleihen Fonds  am 15.03.2026                                                                  8,000
""" + TAIL

# Ein Fonds, Wiederanlage mit Steuerangaben und "Vortrag vom ..."
REINVEST = HEAD.format(nr=2) + f"""Unterdepot-Nr.:         1111222202
Fonds:          Beispiel Welt Fonds                                       ISIN: {ISIN_A}
""" + TABLE_HEAD + """Vortrag   vom 24.12.2025                                                                                       100,000
Ausschüttung*1                          557,47
abgeführte Kapitalertragsteuer          -84,46
inklusive Solidaritätszuschlag
abgeführte Kirchensteuer                 -6,40
14.11.2025
13.11.2025      Wiederanlage                            466,61                 0,00                       35,76                    13,048
Bestand   am 14.11.2025                                                                                                         113,048
*1 Diese Abrechnung stellt keine Steuerbescheinigung dar.
Die steuerpflichtigen Erträge betragen 557,47 Euro.
""" + TAIL

# Sparplan im älteren Layout: Kaufsumme hinter der Preisdatum-Zeile, Anlage ohne Datum; Ausgabeaufschlag in der Zeile
SAVINGS = HEAD.format(nr=3) + f"""Unterdepot-Nr.:         1111222203
Fonds:          Beispiel Welt Fonds                                       ISIN: {ISIN_A}      Verwaltungsvergütung: 1,20 % p. a.
Beispiel Anleihen Fonds                                   ISIN: {ISIN_B}      Verwaltungsvergütung: 0,60 % p. a.
Hinweis:        Altersvorsorgevertrag
- gefördert -
""" + TABLE_HEAD + """Vortrag  Beispiel Welt Fonds  vom 08.01.2026                                                                         37,194
Vortrag  Beispiel Anleihen Fonds  vom 01.11.2021                                                                      0,000
Beispiel Welt Fonds
16.05.2026
15.05.2026      98,18Kauf aus Zulage*1
Anlage                                  98,18                  5,00                       371,78                     0,264
Bestand  Beispiel Welt Fonds  am 16.05.2026                                                                            37,458
Bestand  Beispiel Anleihen Fonds  am 16.05.2026                                                                         0,000
*1  Zulage für das Jahr 2025
""" + TAIL

# Umschichtung zwischen zwei Unterdepots (Verkauf mit negativen Anteilen, Gegenstück als Anlage)
SWITCH = HEAD.format(nr=4) + f"""Unterdepot-Nr.:         1111222204
Fonds:          Beispiel Welt Fonds                                       ISIN: {ISIN_A}
""" + TABLE_HEAD + """Vortrag   vom 24.12.2025                                                                                       10,000
21.09.2026
18.09.2026      Verkauf mit Kauf                       350,00                  35,00                     -10,000
Umschichtungsbetrag                    350,00
zugunsten Unterdepot 1111222205
Bestand   am 21.09.2026                                                                                                          0,000
Unterdepot-Nr.:         1111222205
Fonds:          Beispiel Anleihen Fonds                                   ISIN: __ISIN_B__
""" + TABLE_HEAD + """Vortrag                                                                                                           0,000
21.09.2026
18.09.2026      Kauf mit Verkauf                       350,00
aus Unterdepot 1111222204
Anlage                                  350,00                  0,00                       50,00                     7,000
Bestand   am 21.09.2026                                                                                                          7,000
""" + TAIL
SWITCH = SWITCH.replace("__ISIN_B__", ISIN_B)


def fake_store(number="11112222"):
    """Depot mit Unterdepot 01 und der Position für ISIN_A; Rest legt der Import an."""
    depots = {"d1": {"name": "Muster Depot", "number": number, "owners": []}}
    positions = {"p1": {"name": "Beispiel Welt Fonds", "isin": ISIN_A, "depot": "d1", "ud": "01"}}
    return depots, positions, {}


class ParserTests(unittest.TestCase):
    def test_group_statement(self):
        d = dp.parse_document(GROUP)
        self.assertEqual((d["depot"], d["nr"], d["date"]), ("11112222", "1", "2026-03-12"))
        self.assertEqual(len(d["rows"]), 2)
        a, b = d["rows"]
        self.assertEqual((a["ud"], a["isin"], a["name"], a["units"], a["price"], a["amount"]), ("01", ISIN_A, "Beispiel Welt Fonds", 10.0, 50.0, 500.0))
        self.assertEqual((a["date"], a["price_date"], a["side"], a["note"]), ("2026-03-12", "2026-03-11", "buy", "Kauf"))
        self.assertEqual((b["isin"], b["date"], b["price_date"], b["units"]), (ISIN_B, "2026-03-15", "2026-03-12", 6.0))
        self.assertEqual({(x["isin"], x["units"]) for x in d["bestand"]}, {(ISIN_A, 10.0), (ISIN_B, 8.0)})

    def test_reinvestment_with_tax_info(self):
        r = dp.parse_document(REINVEST)["rows"][0]
        self.assertEqual((r["art"], r["side"], r["units"], r["price"], r["amount"], r["surcharge"]), ("Wiederanlage", "buy", 13.048, 35.76, 466.61, 0.0))
        self.assertEqual((r["date"], r["price_date"]), ("2025-11-14", "2025-11-13"))
        ti = r["tax_info"]
        self.assertEqual((ti["ausschuettung"], ti["kapitalertragsteuer"], ti["kirchensteuer"], ti["steuerpflichtig"], ti["steuern"]), (557.47, 84.46, 6.40, 557.47, 90.86))
        self.assertIn("Wiederanlage", r["note"])

    def test_savings_plan_layout_and_surcharge(self):
        d = dp.parse_document(SAVINGS)
        r = d["rows"][0]
        self.assertEqual((r["name"], r["units"], r["price"], r["surcharge"], r["date"], r["price_date"]), ("Beispiel Welt Fonds", 0.264, 371.78, 5.0, "2026-05-16", "2026-05-15"))
        self.assertEqual(len(d["rows"]), 1)

    def test_switch_between_sub_depots(self):
        d = dp.parse_document(SWITCH)
        sell, buy = d["rows"]
        self.assertEqual((sell["ud"], sell["side"], sell["units"], sell["price"]), ("04", "sell", 10.0, 35.0))
        self.assertIn("Verkauf mit Kauf", sell["note"])
        self.assertEqual((buy["ud"], buy["side"], buy["units"], buy["isin"]), ("05", "buy", 7.0, ISIN_B))
        self.assertIn("Kauf mit Verkauf", buy["note"])

    def test_rejections(self):
        with self.assertRaises(dp.DepotPdfError) as cm:
            dp.parse_document("Quartalsauszug 3. Quartal\nDepotübersicht zum 30.09.2026\nUnionDepot: 11112222\n")
        self.assertIn("Auszug", str(cm.exception))
        with self.assertRaises(dp.DepotPdfError):
            dp.parse_document("Irgendein anderer Brief\nohne Tabelle\n")
        with self.assertRaises(dp.DepotPdfError):
            dp.parse_document("")
        bad = GROUP.replace("Anlage                                  500,00", "Rückgabe                                500,00")
        with self.assertRaises(dp.DepotPdfError) as cm:
            dp.parse_document(bad)
        self.assertIn("Rückgabe", str(cm.exception))
        # Bestand passt nicht zu Vortrag und Buchungen: nichts wird gelesen
        wrong = GROUP.replace("am 15.03.2026                                                                    10,000", "am 15.03.2026                                                                    11,000")
        with self.assertRaises(dp.DepotPdfError) as cm:
            dp.parse_document(wrong)
        self.assertIn("Bestand", str(cm.exception))
        # Unterdepot gehört nicht zur Depotnummer
        with self.assertRaises(dp.DepotPdfError):
            dp.parse_document(GROUP.replace("1111222201", "9999999901"))

    def test_unrecognised_row_is_not_skipped(self):
        bad = GROUP.replace("Handelszeit: 14:37 UTC, Handelsort: OFF-EXCHANGE TRANSACTIONS - LISTED", "99,00   11,00   22,00   33,00")
        with self.assertRaises(dp.DepotPdfError) as cm:
            dp.parse_document(bad)
        self.assertIn("nicht erkannt", str(cm.exception))


class BuildImportTests(unittest.TestCase):
    def test_copy_of_same_file_is_read_once(self):
        r = dp.build_import([("a.pdf", GROUP), ("a (1).pdf", GROUP), ("b.pdf", REINVEST)])
        self.assertEqual([d["datei"] for d in r["documents"]], ["a.pdf", "b.pdf"])
        self.assertEqual(r["doppelt"], [{"datei": "a (1).pdf", "gleich": "a.pdf"}])
        self.assertEqual(len(r["payload"]["documents"]), 2)

    def test_unreadable_files_are_reported_and_others_pass(self):
        r = dp.build_import([("auszug.pdf", "Quartalsauszug\nDepotübersicht zum 01.01.2026\n"), ("a.pdf", GROUP)])
        self.assertEqual(len(r["documents"]), 1)
        self.assertEqual(r["skipped"][0]["datei"], "auszug.pdf")
        self.assertIsNotNone(r["payload"])
        only_bad = dp.build_import([("auszug.pdf", "Quartalsauszug\nDepotübersicht zum 01.01.2026\n")])
        self.assertIsNone(only_bad["payload"])
        self.assertTrue(only_bad["problems"])

    def test_digest_ignores_spacing(self):
        self.assertEqual(dp.digest(GROUP), dp.digest(GROUP.replace("   ", "     ")))


class PlanTests(unittest.TestCase):
    def payload(self, *texts):
        return dp.build_import([(f"f{i}.pdf", t) for i, t in enumerate(texts)])["payload"]

    def test_assignment_and_new_positions(self):
        depots, positions, tx = fake_store()
        plan = dp.plan_import(depots, positions, tx, self.payload(GROUP))
        self.assertEqual(plan["stats"]["neu"], 2)
        self.assertEqual(plan["stats"]["positionen_neu"], 1)
        by_isin = {r["isin"]: r for r in plan["rows"]}
        self.assertEqual(by_isin[ISIN_A]["position"], "p1")
        self.assertTrue(by_isin[ISIN_B]["position_new"])
        self.assertEqual(plan["new_positions"][0]["ud"], "01")
        # ohne Anlegen wird die Buchung übersprungen und gemeldet
        plan = dp.plan_import(depots, positions, tx, self.payload(GROUP), create_positions=False)
        self.assertEqual((plan["stats"]["neu"], plan["stats"]["position_fehlt"]), (1, 1))
        self.assertTrue(plan["hinweise"])

    def test_unknown_depot_imports_nothing(self):
        depots, positions, tx = fake_store(number="99999999")
        plan = dp.plan_import(depots, positions, tx, self.payload(GROUP))
        self.assertEqual((plan["stats"]["neu"], plan["stats"]["depot_unbekannt"]), (0, 2))
        self.assertEqual(plan["add"], [])
        self.assertIn("11112222", plan["hinweise"][0])

    def test_duplicates(self):
        depots, positions, tx = fake_store()
        # gleicher Schlüssel wie der bisherige Import (slot)
        slot = dp._slot("Muster Depot", "01", ISIN_A, "2026-03-12", "buy", 10.0)
        tx["t1"] = {"position": "p1", "date": "2026-03-12", "side": "buy", "units": 10.0, "price": 50.0, "slot": slot}
        plan = dp.plan_import(depots, positions, tx, self.payload(GROUP))
        self.assertEqual((plan["stats"]["vorhanden"], plan["stats"]["neu"]), (1, 1))
        # bereits per Tabelle erfasst, mit anderem Datum (3 Tage später) und ohne Schlüssel
        tx["t1"] = {"position": "p1", "date": "2026-03-15", "side": "buy", "units": 10.0, "price": 50.0, "slot": None}
        plan = dp.plan_import(depots, positions, tx, self.payload(GROUP))
        row = next(r for r in plan["rows"] if r["isin"] == ISIN_A)
        self.assertEqual(row["status"], "vorhanden")
        self.assertIn("3 Tage", row["reason"])
        # anderer Anteilswert: kein Treffer
        tx["t1"]["units"] = 9.0
        self.assertEqual(dp.plan_import(depots, positions, tx, self.payload(GROUP))["stats"]["neu"], 2)
        # weit entfernt: kein Treffer
        tx["t1"].update(units=10.0, date="2026-06-15")
        self.assertEqual(dp.plan_import(depots, positions, tx, self.payload(GROUP))["stats"]["neu"], 2)

    def test_same_row_in_two_files_counts_once(self):
        depots, positions, tx = fake_store()
        other = GROUP.replace("Abrechnung Nr. 1", "Abrechnung Nr. 9")  # anderer Text, gleiche Buchungen
        plan = dp.plan_import(depots, positions, tx, self.payload(GROUP, other))
        self.assertEqual((plan["stats"]["neu"], plan["stats"]["doppelt"]), (2, 2))

    def test_reinvestment_sale_and_tax_are_kept(self):
        depots, positions, tx = fake_store()
        depots["d1"]["number"] = "11112222"
        positions["p2"] = {"name": "Beispiel Welt Fonds", "isin": ISIN_A, "depot": "d1", "ud": "02"}
        plan = dp.plan_import(depots, positions, tx, self.payload(REINVEST))
        self.assertEqual((plan["stats"]["wiederanlagen"], plan["stats"]["neu"]), (1, 1))
        a = plan["add"][0]
        self.assertEqual((a["side"], a["units"], a["price"], a["fees"], a["tax"]), ("buy", 13.048, 35.76, 0.0, 90.86))
        self.assertIn("Ausschüttung", a["note"])
        positions["p4"] = {"name": "Welt 04", "isin": ISIN_A, "depot": "d1", "ud": "04"}
        plan = dp.plan_import(depots, positions, tx, self.payload(SWITCH))
        self.assertEqual((plan["stats"]["verkaeufe"], plan["stats"]["neu"]), (1, 2))
        sell = next(x for x in plan["add"] if x["side"] == "sell")
        self.assertEqual((sell["units"], sell["price"], sell["slot"].split("|")[5]), (10.0, 35.0, "sell"))

    def test_surcharge_stays_in_price_not_in_fees(self):
        depots, positions, tx = fake_store()
        plan = dp.plan_import(depots, positions, tx, self.payload(SAVINGS))
        a = plan["add"][0]
        self.assertEqual(a["fees"], 0.0)  # der Preis ist der Ausgabepreis, enthält den Aufschlag schon
        row = plan["rows"][0]
        self.assertAlmostEqual(row["fee_included"], 4.68, places=2)
        self.assertIn("Ausgabeaufschlag", a["note"])

    def test_holdings_comparison(self):
        depots, positions, tx = fake_store()
        plan = dp.plan_import(depots, positions, tx, self.payload(GROUP))
        ab = {a["isin"]: a for a in plan["abgleich"]}
        # ISIN_A: Vortrag 0 + Kauf 10 -> stimmt; ISIN_B: Vortrag 2 fehlt in FinanzCheck -> Abweichung
        self.assertTrue(ab[ISIN_A]["ok"])
        self.assertFalse(ab[ISIN_B]["ok"])
        self.assertEqual((ab[ISIN_B]["laut_abrechnung"], ab[ISIN_B]["in_finanzcheck"]), (8.0, 6.0))
        # nach einem vorhandenen Anfangsbestand von 2 Stück stimmt auch dieser
        positions["p3"] = {"name": "Beispiel Anleihen Fonds", "isin": ISIN_B, "depot": "d1", "ud": "01"}
        tx["t0"] = {"position": "p3", "date": "2026-01-01", "side": "buy", "units": 2.0, "price": 20.0}
        plan = dp.plan_import(depots, positions, tx, self.payload(GROUP))
        self.assertTrue(all(a["ok"] for a in plan["abgleich"]))


class StoreTests(unittest.TestCase):
    def new_store(self):
        s = FinanzStore(MagicMock())
        s._store = MagicMock()
        s.depots = {"d1": {"name": "Muster Depot", "number": "11112222", "owners": []}}
        s.positions = {"p1": {"name": "Beispiel Welt Fonds", "isin": ISIN_A, "depot": "d1", "ud": "01", "archived": False}}
        return s

    def run_import(self, s, *texts):
        payload = dp.build_import([(f"f{i}.pdf", t) for i, t in enumerate(texts)])["payload"]
        plan = dp.plan_import(s.depots, s.positions, s.transactions, payload)
        iid = s.apply_depot_import(plan["add"], plan["new_positions"], plan["stats"], "2026-12-08T10:00", [{"name": "f0.pdf", "format": "pdf", "layout": "depot", "anzahl": 2}])
        return plan, iid

    def test_import_second_run_is_idempotent_and_undo_restores(self):
        s = self.new_store()
        plan, iid = self.run_import(s, GROUP)
        self.assertEqual(len(s.transactions), 2)
        self.assertEqual(len(s.positions), 2)
        newpos = [pid for pid, p in s.positions.items() if p.get("import_id") == iid]
        self.assertEqual(len(newpos), 1)
        self.assertTrue(all(t["import_id"] == iid and t["fees"] == 0.0 for t in s.transactions.values()))
        entry = s.import_log()[-1]
        self.assertEqual((entry["kind"], entry["added"]), ("depot", 2))
        # zweiter Import derselben Abrechnung legt nichts doppelt an
        plan2 = dp.plan_import(s.depots, s.positions, s.transactions, dp.build_import([("a.pdf", GROUP)])["payload"])
        self.assertEqual((plan2["stats"]["neu"], plan2["stats"]["vorhanden"]), (0, 2))
        # Rückgängig: Vorschau ändert nichts, danach sind Buchungen und neue Position weg
        info = s.undo_import(iid, True)
        self.assertEqual((info["entfernt"], info["positionen_entfernt"]), (2, 1))
        self.assertEqual(len(s.transactions), 2)
        s.undo_import(iid, False)
        self.assertEqual((len(s.transactions), len(s.positions)), (0, 1))
        self.assertIn("undone", s.import_log()[-1])
        with self.assertRaises(KeyError):
            s.undo_import(iid, False)

    def test_undo_keeps_position_that_is_used_elsewhere(self):
        s = self.new_store()
        plan, iid = self.run_import(s, GROUP)
        newpid = next(pid for pid, p in s.positions.items() if p.get("import_id") == iid)
        s.transactions["manual"] = {"position": newpid, "date": "2026-04-01", "side": "buy", "units": 1.0, "price": 10.0}
        info = s.undo_import(iid, False)
        self.assertEqual((info["positionen_entfernt"], info["positionen_behalten"]), (0, 1))
        self.assertIn(newpid, s.positions)
        self.assertEqual(list(s.transactions), ["manual"])

    def test_tax_and_note_are_stored(self):
        s = self.new_store()
        s.positions["p2"] = {"name": "Welt 02", "isin": ISIN_A, "depot": "d1", "ud": "02", "archived": False}
        self.run_import(s, REINVEST)
        t = next(iter(s.transactions.values()))
        self.assertEqual((t["tax"], t["side"], t["status"]), (90.86, "buy", "confirmed"))
        self.assertIn("Wiederanlage", t["note"])
        self.assertTrue(t["slot"].startswith("import|Muster Depot|02|"))


class Wiring(unittest.TestCase):
    def test_sources_are_wired(self):
        init = (base / "__init__.py").read_text(encoding="utf-8")
        for needle in ('"import_depot_statements": vol.Schema', '"import_depot_statements": (import_depot_statements, SupportsResponse.ONLY)', "depotpdf.plan_import(store.depots"):
            self.assertIn(needle, init)
        self.assertIn('"kind": e.get("kind")', (base / "paneldata.py").read_text(encoding="utf-8"))
        self.assertIn("import_depot_statements:", (base / "services.yaml").read_text(encoding="utf-8"))
        self.assertIn("register_view(DepotUploadView())", (base / "panel.py").read_text(encoding="utf-8"))
        for name in ("strings.json", "translations/de.json", "translations/en.json"):
            self.assertIn('"import_depot_statements"', (base / name).read_text(encoding="utf-8"))
        # Kopien identischer Dateien und echte Abrechnungen gehören nicht ins Repo: die Quelle enthält keine Nummern wie im Testordner
        self.assertNotIn("testdaten", (base / "depotpdf.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
