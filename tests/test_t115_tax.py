"""Steuerjahr (T-115) und Anteil absetzbar (T-116).

Start: python -X utf8 -I tests/test_t115_tax.py
Prüft mit erfundenen Daten: Steuerarten (Vorbelegung, Anlegen, Umbenennen, Löschen), Zuordnung zu Posten/Kategorie, Einzelmarkierung und ihr Vorrang,
Einzelmarkierung bleibt bei "Regeln neu anwenden", Auswertung je Jahr (Summen = Einzelbuchungen, Umbuchungen und Einnahmen zählen nicht, Aufteilung),
Anteil in Prozent mit Rundung je Buchung, Hinweise, CSV und PDF mit denselben Zahlen, Übernahme der alten Markierung (T-039), Export/Wiederherstellung, Verdrahtung.
"""

import importlib.util
import json
import pathlib
import re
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
pkg = types.ModuleType("fci115")
pkg.__path__ = [str(base)]
sys.modules["fci115"] = pkg
for name in ("const", "migrations", "rhythm", "bookings", "taxyear", "taxpdf", "store", "dataexport", "restore"):
    spec = importlib.util.spec_from_file_location(f"fci115.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fci115.{name}"] = mod
    spec.loader.exec_module(mod)
bk = sys.modules["fci115.bookings"]
tx = sys.modules["fci115.taxyear"]
pdf = sys.modules["fci115.taxpdf"]
FinanzStore = sys.modules["fci115.store"].FinanzStore
dataexport = sys.modules["fci115.dataexport"]
restore = sys.modules["fci115.restore"]

CATS = {"c_vers": {"name": "Versicherungen"}, "c_tel": {"name": "Telefon"}, "c_food": {"name": "Lebensmittel"}, "c_gift": {"name": "Spenden"}}
ITEMS = {"i_tel": {"name": "Internet"}, "i_bav": {"name": "Rentenvertrag"}}
ACCS = {"a1": {"name": "Girokonto"}}


def new_store():
    s = FinanzStore(MagicMock())
    s._store = MagicMock()
    s.categories = {k: dict(v, direction="expense") for k, v in CATS.items()}
    s.items = {k: dict(v, category="c_vers", direction="expense") for k, v in ITEMS.items()}
    s.accounts = dict(ACCS)
    return s


def bkg(date, amount, **kw):
    x = {"date": date, "valuta": date, "amount": amount, "type": "Lastschrift", "counterparty": "Gegenseite", "purpose": "", "iban": None, "key": f"k{date}{amount}",
         "kind": "normal", "category": None, "item": None}
    x.update(kw)
    return x


def rep(bookings, tax, year=2026, lang="de"):
    return tx.report(bookings, CATS, ITEMS, ACCS, tax, year, lang)


class Steuerarten(unittest.TestCase):
    def test_vorbelegung_deutsch_englisch(self):
        de, en = tx.ordered_types(None, "de"), tx.ordered_types(None, "en")
        self.assertEqual(len(de), 11)
        self.assertEqual([t["id"] for t in de], [t["id"] for t in en])
        self.assertEqual(de[0]["name"], "Kranken- und Pflegeversicherung")
        self.assertEqual(en[0]["name"], "Health and long-term care insurance")
        self.assertEqual(de[-1]["id"], tx.OTHER)

    def test_anlegen_umbenennen_eindeutig(self):
        s = new_store()
        tid = s.tax_save_type(None, "  Eigene   Art ")
        self.assertEqual(s.tax["types"][tid]["name"], "Eigene Art")
        self.assertEqual(len(s.tax["types"]), 12)  # Vorbelegung wurde mit gespeichert
        s.tax_save_type(tid, "Andere Art")
        self.assertEqual(s.tax["types"][tid]["name"], "Andere Art")
        with self.assertRaises(ValueError):
            s.tax_save_type(None, "spenden")  # gibt es schon (Groß/Klein egal)
        with self.assertRaises(ValueError):
            s.tax_save_type(None, "   ")
        s.tax_save_type("donation", "Spenden und Beiträge")  # Vorbelegung ist änderbar
        self.assertEqual(tx.types_of(s.tax)["donation"]["name"], "Spenden und Beiträge")
        with self.assertRaises(KeyError):
            s.tax_save_type("gibtsnicht", "x")

    def test_loeschen_nur_ungenutzt(self):
        s = new_store()
        s.bookings = {"b1": bkg("2026-03-01", -10.0)}
        s.tax_set_link("category", "c_gift", "donation")
        with self.assertRaises(ValueError):
            s.tax_delete_type("donation")
        s.tax_set_link("category", "c_gift", None)
        s.set_booking_tax("b1", "type", "church")
        with self.assertRaises(ValueError):
            s.tax_delete_type("church")
        s.set_booking_tax("b1", "auto")
        s.tax_delete_type("church")
        self.assertNotIn("church", s.tax["types"])
        with self.assertRaises(KeyError):
            s.tax_delete_type("church")


class Zuordnung(unittest.TestCase):
    def test_posten_und_kategorie_markieren_alle_umsaetze(self):
        s = new_store()
        s.bookings = {"b1": bkg("2026-01-05", -50.0, item="i_bav", category="c_vers"), "b2": bkg("2026-02-05", -20.0, category="c_gift"),
                      "b3": bkg("2026-02-06", -7.0, category="c_food")}
        s.tax_set_link("item", "i_bav", "retirement")
        s.tax_set_link("category", "c_gift", "donation")
        r = rep(s.bookings, s.tax)
        self.assertEqual({g["id"]: g["gross"] for g in r["types"]}, {"retirement": 50.0, "donation": 20.0})
        # künftiger Umsatz ist sofort markiert
        s.bookings["b4"] = bkg("2026-09-01", -50.0, item="i_bav", category="c_vers")
        self.assertEqual(rep(s.bookings, s.tax)["gross"], 120.0)
        # Aufheben entfernt die Markierung wieder
        s.tax_set_link("item", "i_bav", None)
        r = rep(s.bookings, s.tax)
        self.assertEqual([g["id"] for g in r["types"]], ["donation"])

    def test_vorrang(self):
        s = new_store()
        b = bkg("2026-01-05", -100.0, item="i_bav", category="c_vers")
        s.bookings = {"b": b}
        s.tax_set_link("category", "c_vers", "health")
        self.assertEqual(rep(s.bookings, s.tax)["types"][0]["id"], "health")
        s.tax_set_link("item", "i_bav", "retirement")  # Posten schlägt Kategorie
        self.assertEqual(rep(s.bookings, s.tax)["types"][0]["id"], "retirement")
        s.set_booking_tax("b", "type", "advice")  # Einzelmarkierung schlägt Zuordnung
        self.assertEqual(rep(s.bookings, s.tax)["types"][0]["id"], "advice")
        s.set_booking_tax("b", "off")  # von Hand entfernt: keine Steuerart trotz Zuordnung
        self.assertEqual(rep(s.bookings, s.tax)["count"], 0)
        s.set_booking_tax("b", "auto")  # zurück zur Zuordnung
        self.assertEqual(rep(s.bookings, s.tax)["types"][0]["id"], "retirement")

    def test_unbekanntes_und_ungueltiges(self):
        s = new_store()
        with self.assertRaises(KeyError):
            s.tax_set_link("item", "gibtsnicht", "health")
        with self.assertRaises(KeyError):
            s.tax_set_link("category", "gibtsnicht", "health")
        with self.assertRaises(KeyError):
            s.tax_set_link("category", "c_gift", "gibtsnicht")
        with self.assertRaises(ValueError):
            s.tax_set_link("category", "c_gift", "donation", 120)
        with self.assertRaises(ValueError):
            s.tax_set_link("category", "c_gift", "donation", -1)
        with self.assertRaises(ValueError):
            s.tax_set_link("category", "c_gift", "donation", "viel")
        s.bookings = {"b": bkg("2026-01-05", -5.0)}
        with self.assertRaises(KeyError):
            s.set_booking_tax("x", "off")
        with self.assertRaises(KeyError):
            s.set_booking_tax("b", "type", "gibtsnicht")
        with self.assertRaises(ValueError):
            s.set_booking_tax("b", "auto", share=101)
        s.bookings["t"] = bkg("2026-01-05", -5.0, kind="transfer")
        with self.assertRaises(ValueError):
            s.set_booking_tax("t", "type", "health")

    def test_einzelmarkierung_bleibt_bei_regeln_neu_anwenden(self):
        s = new_store()
        s.bookings = {"b": bkg("2026-03-03", -40.0, counterparty="Steuerberater Meier", purpose="Rechnung")}
        s.set_booking_tax("b", "type", "advice", 50, "Ordner 3")
        before = {k: s.bookings["b"][k] for k in ("tax_type", "tax_share", "tax_note")}
        bk.reclassify(s.bookings, {}, {}, {"r": {"pattern": "meier", "category": "c_vers", "sign": "out", "archived": False}}, lambda n: "c_vers")
        self.assertEqual(s.bookings["b"]["category"], "c_vers")  # Regel hat gegriffen
        self.assertEqual({k: s.bookings["b"][k] for k in before}, before)
        self.assertEqual(rep(s.bookings, s.tax)["types"][0]["id"], "advice")

    def test_kategorie_loeschen_und_zusammenfuehren(self):
        s = new_store()
        s.categories["c_gift2"] = {"name": "Spenden 2", "direction": "expense"}
        s.tax_set_link("category", "c_gift", "donation", 80)
        s.merge_categories("c_gift", "c_gift2", dry_run=False)
        self.assertEqual(s.tax["links"]["category:c_gift2"], {"type": "donation", "share": 80.0})
        self.assertNotIn("category:c_gift", s.tax["links"])
        s.delete_category("c_gift2")
        self.assertEqual(s.tax["links"], {})
        # Zuordnung zu verschwundenem Posten wird nicht angezeigt
        s.tax_set_link("item", "i_tel", "work")
        del s.items["i_tel"]
        self.assertEqual(tx.setup(s.tax, s.categories, s.items)["links"], [])


class Auswertung(unittest.TestCase):
    def setUp(self):
        self.s = new_store()
        self.s.tax_set_link("category", "c_gift", "donation")

    def test_summe_stimmt_mit_einzelbuchungen_nur_ausgaben_keine_umbuchung(self):
        self.s.bookings = {
            "a": bkg("2026-01-10", -100.0, category="c_gift"), "b": bkg("2026-12-31", -25.5, category="c_gift"), "c": bkg("2027-01-01", -9.0, category="c_gift"),
            "d": bkg("2025-12-31", -9.0, category="c_gift"), "e": bkg("2026-05-01", 30.0, category="c_gift"),  # Erstattung: Einnahme zählt nicht
            "f": bkg("2026-05-02", -500.0, category="c_gift", kind="transfer"), "g": bkg("2026-05-03", -3.0, category="c_food"),
        }
        r = rep(self.s.bookings, self.s.tax)
        g = r["types"][0]
        self.assertEqual((g["count"], g["gross"], g["deductible"], r["gross"], r["count"]), (2, 125.5, 125.5, 125.5, 2))
        self.assertEqual(round(sum(e["gross"] for e in g["entries"]), 2), g["gross"])
        self.assertEqual([e["date"] for e in g["entries"]], ["2026-01-10", "2026-12-31"])  # Buchungsdatum maßgeblich

    def test_anteil_rundung_je_buchung_summen_stimmen(self):
        self.s.tax_set_link("item", "i_tel", "work", 50)
        self.s.bookings = {"a": bkg("2026-01-01", -33.33, item="i_tel"), "b": bkg("2026-02-01", -33.33, item="i_tel"), "c": bkg("2026-03-01", -0.03, item="i_tel"),
                           "d": bkg("2026-04-01", -19.99, item="i_tel")}
        r = rep(self.s.bookings, self.s.tax)
        g = r["types"][0]
        # 16,665 -> 16,67 je Buchung (kaufmännisch), 0,015 -> 0,02, 9,995 -> 10,00
        self.assertEqual([e["deductible"] for e in g["entries"]], [16.67, 16.67, 0.02, 10.0])
        self.assertEqual(g["gross"], 86.68)
        self.assertEqual(g["deductible"], 43.36)  # Summe der gerundeten Werte, nicht gerundete Summe (43,34)
        self.assertEqual(round(sum(e["deductible"] for e in g["entries"]), 2), g["deductible"])
        self.assertEqual(r["deductible"], g["deductible"])
        self.assertEqual(g["share"], round(4336 / 8668 * 100, 2))

    def test_brutto_bleibt_sichtbar_und_einzelwert_hat_vorrang(self):
        self.s.tax_set_link("item", "i_tel", "work", 50)
        self.s.bookings = {"a": bkg("2026-01-01", -80.0, item="i_tel"), "b": bkg("2026-02-01", -80.0, item="i_tel", tax_share=25.0),
                           "c": bkg("2026-03-01", -80.0, item="i_tel", tax_share=0.0), "d": bkg("2026-04-01", -80.0, item="i_tel", tax_share=100.0)}
        g = rep(self.s.bookings, self.s.tax)["types"][0]
        self.assertEqual([(e["gross"], e["share"], e["deductible"]) for e in g["entries"]], [(80.0, 50.0, 40.0), (80.0, 25.0, 20.0), (80.0, 0.0, 0.0), (80.0, 100.0, 80.0)])
        self.assertEqual((g["gross"], g["deductible"]), (320.0, 140.0))
        self.assertEqual([e["share_own"] for e in g["entries"]], [False, True, True, True])

    def test_einzelmarkierung_ohne_zuordnung_anteil(self):
        self.s.bookings = {"a": bkg("2026-01-01", -10.0, tax_type="health", tax_share=30)}
        e = rep(self.s.bookings, self.s.tax)["types"][0]["entries"][0]
        self.assertEqual((e["source"], e["share"], e["deductible"]), ("manual", 30.0, 3.0))

    def test_aufgeteilter_umsatz_je_teil(self):
        self.s.bookings = {"a": bkg("2026-03-01", -100.0, category=None, splits=[{"id": "s1", "amount": -60.0, "category": "c_gift"}, {"id": "s2", "amount": -40.0, "category": "c_food"}])}
        g = rep(self.s.bookings, self.s.tax)["types"][0]
        self.assertEqual((g["count"], g["gross"]), (1, 60.0))  # nur der Teil mit Steuerart
        self.s.set_booking_tax("a", "type", "health")  # Einzelmarkierung gilt für alle Teile
        g = rep(self.s.bookings, self.s.tax)["types"][0]
        self.assertEqual((g["count"], g["gross"]), (2, 100.0))
        self.assertEqual([e["part"] for e in g["entries"]], [0, 1])

    def test_hinweis_kandidaten(self):
        self.s.bookings = {
            "a": bkg("2026-02-01", -80.0, counterparty="Steuerberatung Muster GmbH"),  # Kandidat advice
            "b": bkg("2026-02-02", -12.0, counterparty="Haftpflichtversicherung"),  # Kandidat provision
            "c": bkg("2026-02-03", -5.0, counterparty="Kirchensteuer Amt", tax_off=True),  # von Hand entfernt: kein Vorschlag
            "d": bkg("2026-02-04", -6.0, counterparty="Spendenverein", category="c_gift"),  # schon markiert
            "e": bkg("2026-02-05", -7.0, counterparty="Supermarkt"), "f": bkg("2026-02-06", 99.0, counterparty="Steuerberater Erstattung"),
            "g": bkg("2025-02-06", -9.0, counterparty="Steuerberater alt"),
        }
        r = rep(self.s.bookings, self.s.tax)
        self.assertEqual([(c["booking"], c["suggest"]) for c in r["candidates"]], [("a", "advice"), ("b", "provision")])
        self.assertEqual(r["candidates_total"], 2)

    def test_hinweis_posten_ohne_zahlung(self):
        self.s.tax_set_link("item", "i_bav", "retirement")
        self.s.tax_set_link("item", "i_tel", "work")
        self.s.bookings = {"a": bkg("2025-03-01", -60.0, item="i_bav"), "b": bkg("2025-04-01", -60.0, item="i_bav"), "c": bkg("2025-05-01", -20.0, item="i_tel"),
                           "d": bkg("2026-05-01", -21.0, item="i_tel")}
        r = rep(self.s.bookings, self.s.tax)
        self.assertEqual([(m["name"], m["gross"], m["last_date"]) for m in r["missing"]], [("Rentenvertrag", 120.0, "2025-04-01")])
        self.assertEqual(rep(self.s.bookings, self.s.tax, 2027)["missing"][0]["name"], "Internet")

    def test_englisch(self):
        self.s.bookings = {"a": bkg("2026-01-10", -100.0, category="c_gift")}
        self.assertEqual(rep(self.s.bookings, {"links": self.s.tax["links"]}, lang="en")["types"][0]["name"], "Donations")


class Export(unittest.TestCase):
    def setUp(self):
        s = self.s = new_store()
        s.tax_set_link("item", "i_tel", "work", 50)
        s.bookings = {"a": bkg("2026-01-01", -33.33, item="i_tel", counterparty="=Anbieter", purpose="Internet; Januar", own_account="a1", tax_note="Ordner 2"),
                      "b": bkg("2026-02-01", -19.99, item="i_tel", counterparty="Anbieter", tax_share=100.0), "c": bkg("2026-03-01", -7.0, category="c_gift")}
        s.tax_set_link("category", "c_gift", "donation")
        self.rep = rep(s.bookings, s.tax)

    def test_csv_gleiche_zahlen(self):
        text = tx.tax_csv(self.rep, "de")
        lines = text.strip().split("\r\n")
        self.assertEqual(lines[0], ";".join(tx.CSV_HEADERS["de"]))
        self.assertEqual(len(lines) - 1, self.rep["count"])
        import csv
        import io
        rows = list(csv.reader(io.StringIO(text), delimiter=";"))[1:]
        self.assertEqual(round(sum(float(r[8]) for r in rows), 2), self.rep["gross"])
        self.assertEqual(round(sum(float(r[10]) for r in rows), 2), self.rep["deductible"])
        work = [r for r in rows if r[0] == "Werbungskosten und Arbeitsmittel"]
        self.assertEqual([(r[8], r[9], r[10]) for r in work], [("33.33", "50", "16.67"), ("19.99", "100", "19.99")])
        self.assertEqual(work[0][11], "Ordner 2")
        self.assertEqual(work[0][4], "'=Anbieter")  # kein Formelstart
        self.assertEqual(work[0][3], "Girokonto")
        self.assertEqual(work[0][1], "2026")
        en = tx.tax_csv(self.rep, "en").split("\r\n")[0]
        self.assertEqual(en, ";".join(tx.CSV_HEADERS["en"]))

    def test_pdf_gleiche_zahlen_und_seiten(self):
        raw = pdf.build_pdf(self.rep, "de", "EUR")
        self.assertTrue(raw.startswith(b"%PDF-1.4") and raw.rstrip().endswith(b"%%EOF"))
        text = raw.decode("cp1252", errors="replace")
        self.assertIn("Steuerjahr 2026", text)
        de = lambda v: f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")  # noqa: E731
        self.assertIn(de(self.rep["gross"]), text)
        self.assertIn(de(self.rep["deductible"]), text)
        for g in self.rep["types"]:
            self.assertIn(g["name"], text)
        self.assertIn("Beleghinweis", text)
        self.assertIn("Ordner 2", text)
        try:
            import pypdf
        except ImportError:
            return
        import io
        rd = pypdf.PdfReader(io.BytesIO(raw))
        self.assertEqual(len(rd.pages), 1 + len(self.rep["types"]))  # Übersicht + je Steuerart eine Seite
        full = "\n".join(p.extract_text() for p in rd.pages)
        for g in self.rep["types"]:
            self.assertIn(f"{g['gross']:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), full)
            self.assertIn(f"{g['deductible']:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), full)
        self.assertIn(f"{self.rep['deductible']:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), rd.pages[0].extract_text())

    def test_pdf_viele_buchungen_mehrere_seiten_und_leer(self):
        s = new_store()
        s.tax_set_link("category", "c_gift", "donation")
        s.bookings = {f"b{i}": bkg(f"2026-{(i % 12) + 1:02d}-{(i % 27) + 1:02d}", -1.0 - i / 100, category="c_gift", counterparty="Verein ä ö ü ß €") for i in range(100)}
        r = rep(s.bookings, s.tax)
        raw = pdf.build_pdf(r, "en", "EUR")
        try:
            import io
            import pypdf
            rd = pypdf.PdfReader(io.BytesIO(raw))
            self.assertGreaterEqual(len(rd.pages), 4)
            full = "\n".join(p.extract_text() for p in rd.pages)
            self.assertIn("(continued)", full)
            self.assertIn(f"{r['gross']:,.2f}", full)
        except ImportError:
            pass
        empty = pdf.build_pdf(rep({}, {}), "de")
        self.assertIn(b"Keine Buchungen", empty)

    def test_export_tabellen_und_roundtrip(self):
        s = self.s
        s.tax_save_type(None, "Eigene Art")
        s.set_booking_tax("c", "type", "church", 60, "Beleg im Ordner")
        data = s.export_dict()
        tables = dataexport.build_tables(data)
        self.assertIn("steuerarten", tables)
        self.assertIn("steuerzuordnungen", tables)
        self.assertIn(["item", "i_tel", "work", 50.0], tables["steuerzuordnungen"][1])
        head, rows = tables["bookings"]
        for k in ("tax_type", "tax_share", "tax_note"):
            self.assertIn(k, head)
        raw = dataexport.build_zip(data, "2026-12-08T10:00:00", "0.19.x")
        back = restore.read_export(raw)["data"]
        self.assertEqual(back["settings"]["tax"], s.settings["tax"])
        self.assertEqual({k: back["bookings"]["c"][k] for k in ("tax_type", "tax_share", "tax_note")}, {"tax_type": "church", "tax_share": 60.0, "tax_note": "Beleg im Ordner"})
        # Wiederherstellen: Auswertung ist identisch
        s2 = new_store()
        s2.restore_all(back)
        self.assertEqual(rep(s2.bookings, s2.tax)["types"], rep(s.bookings, s.tax)["types"])


class AlteMarkierung(unittest.TestCase):
    def test_tax_relevant_wird_sonstiges(self):
        s = new_store()
        s.bookings = {"a": bkg("2026-01-10", -200.0, tax_relevant=True), "b": bkg("2026-01-11", -5.0, tax_relevant=False), "c": bkg("2026-01-12", -9.0),
                      "d": bkg("2026-01-13", -7.0, tax_relevant=True, tax_type="health")}
        s._upgrade_tax()
        self.assertFalse(any("tax_relevant" in b for b in s.bookings.values()))
        self.assertEqual((s.bookings["a"]["tax_type"], s.bookings["d"]["tax_type"]), (tx.OTHER, "health"))
        r = rep(s.bookings, s.tax)
        self.assertEqual({g["id"]: g["gross"] for g in r["types"]}, {tx.OTHER: 200.0, "health": 7.0})
        s._upgrade_tax()  # zweimal ist harmlos
        self.assertEqual(rep(s.bookings, s.tax)["gross"], 207.0)

    def test_auch_wenn_sonstiges_geloescht_war(self):
        s = new_store()
        s.tax_save_type(None, "x")
        del s.settings["tax"]["types"][tx.OTHER]
        s.bookings = {"a": bkg("2026-01-10", -200.0, tax_relevant=True)}
        s._upgrade_tax()
        self.assertEqual(rep(s.bookings, s.tax)["types"][0]["name"], "Sonstiges")

    def test_wiederherstellung_aus_altem_export(self):
        s = new_store()
        s.restore_all({"bookings": {"a": bkg("2026-01-10", -200.0, tax_relevant=True)}, "settings": {}})
        self.assertEqual(s.bookings["a"]["tax_type"], tx.OTHER)
        self.assertNotIn("tax_relevant", s.bookings["a"])

    def test_kurzdienst_set_tax_relevant_quelle(self):
        init = (base / "__init__.py").read_text(encoding="utf-8")
        self.assertNotIn('b["tax_relevant"]', init)
        self.assertNotIn("def tax_csv", (base / "yearreport.py").read_text(encoding="utf-8"))


class Verdrahtung(unittest.TestCase):
    SVC = ("get_tax_report", "save_tax_type", "delete_tax_type", "set_tax_link", "set_booking_tax", "export_tax_year", "set_tax_relevant")

    def test_dienste(self):
        init = (base / "__init__.py").read_text(encoding="utf-8")
        yaml = (base / "services.yaml").read_text(encoding="utf-8")
        for n in self.SVC:
            self.assertIn(f'"{n}": (', init, n)
            self.assertIn(f'"{n}": vol.Schema', init, n)
            self.assertRegex(yaml, rf"(?m)^{n}:", n)
            for f in ("strings.json", "translations/en.json", "translations/de.json"):
                self.assertIn(n, json.loads((base / f).read_text(encoding="utf-8"))["services"], (f, n))

    def test_paneldata_und_panel(self):
        pdta = (base / "paneldata.py").read_text(encoding="utf-8")
        self.assertIn('"tax": taxyear.setup(', pdta)
        self.assertIn("tax_eff", pdta)
        js = (base / "frontend" / "panel.js").read_text(encoding="utf-8")
        for k in ("tab_tax", "get_tax_report", "export_tax_year", "set_booking_tax", "set_tax_link", "save_tax_type", "delete_tax_type"):
            self.assertTrue(k in js, k)
        self.assertNotIn("set_tax_relevant", js)  # nur noch ein Konzept in der Oberfläche


if __name__ == "__main__":
    unittest.main()
