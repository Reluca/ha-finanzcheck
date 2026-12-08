"""Test der robusteren Dublettenerkennung (Aufgabe T-059).

Start: python -X utf8 -I tests/test_dupes.py
Prüft mit erfundenen Umsätzen: derselbe Umsatz aus zwei Exportvarianten (andere Schreibweise, Referenz nur in einer Datei, Gegenseite im
Zweck) gilt als sichere Dublette; ähnliche Umsätze (Datum wenige Tage versetzt, Text teilweise gleich) werden importiert, aber als
"mögliche Dublette" ausgewiesen; verschiedene Umsätze und zwei echte gleiche Umsätze am selben Tag bleiben unberührt.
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
pkg = types.ModuleType("fci")
pkg.__path__ = [str(base)]
sys.modules["fci"] = pkg
for name in ("const", "migrations", "rhythm", "bookings", "store"):
    spec = importlib.util.spec_from_file_location(f"fci.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fci.{name}"] = mod
    spec.loader.exec_module(mod)
bk = sys.modules["fci.bookings"]
FinanzStore = sys.modules["fci.store"].FinanzStore



def nb(key, day="2026-11-10", amount=-12.5, cp="Edeka", purpose="Einkauf", typ="Lastschrift"):
    return {"key": key, "date": day, "valuta": day, "amount": amount, "counterparty": cp, "purpose": purpose, "type": typ}


def plan(store, new):
    return bk.plan_import(store.bookings, new, {}, {}, {}, lambda n: f"cat:{n}", store.deleted_bookings())


def run_import(store, new, now="2026-12-04T10:00"):
    p = plan(store, new)
    store.apply_import(p["add"], p["remove"], p["stats"], p["skipped"], now, None, p["possible"])
    return p


def new_store():
    s = FinanzStore(MagicMock())
    s._store = MagicMock()
    return s


class Sicher(unittest.TestCase):
    def test_gegenseite_im_zweck_und_referenz_nur_in_einer_datei(self):
        s = new_store()
        run_import(s, [nb("a1", cp="Muster GmbH", purpose="Rechnung 4711 EREF+123456789012", typ="Überweisung")])
        p = plan(s, [nb("b1", cp="", purpose="RECHNUNG 4711 Muster GmbH", typ="Gutschrift")])
        self.assertEqual((len(p["add"]), p["stats"]["duplikate_text"], p["stats"]["duplikate"]), (0, 1, 1))
        self.assertEqual(p["skipped"][0]["reason"], "bereits vorhanden (gleicher Umsatz, Text anders geschrieben)")
        self.assertEqual(p["possible"], [])

    def test_referenz_und_schreibweise(self):
        s = new_store()
        run_import(s, [nb("a1", cp="Vermieter Müller", purpose="Miete Dezember")])
        p = plan(s, [nb("b1", cp="VERMIETER MUELLER", purpose="Miete   Dezember MREF+ABC123456 CRED+DE98ZZZ09999999999")])
        self.assertEqual((len(p["add"]), p["stats"].get("duplikate_text")), (0, 1))

    def test_unveraenderte_wege(self):
        s = new_store()
        run_import(s, [nb("a1")])
        self.assertEqual(plan(s, [nb("a1")])["stats"]["duplikate_kennung"], 1)
        self.assertEqual(plan(s, [nb("zz")])["stats"]["duplikate_umsatz"], 1)


class Moeglich(unittest.TestCase):
    def test_datum_versetzt_wird_importiert_und_ausgewiesen(self):
        s = new_store()
        run_import(s, [nb("a1", day="2026-11-10", cp="Stadtwerke", purpose="Abschlag Strom")])
        p = plan(s, [nb("b1", day="2026-11-12", cp="Stadtwerke", purpose="Abschlag Strom")])
        self.assertEqual((len(p["add"]), p["stats"]["moegliche_dubletten"], p["stats"].get("duplikate", 0)), (1, 1, 0))
        m = p["possible"][0]
        self.assertEqual((m["date"], m["existing_date"], m["text"], m["existing_text"]), ("2026-11-12", "2026-11-10", "Stadtwerke", "Stadtwerke"))

    def test_text_teilweise_gleich(self):
        s = new_store()
        run_import(s, [nb("a1", cp="Edeka Markt Musterstadt", purpose="Kartenzahlung")])
        p = plan(s, [nb("b1", cp="Edeka Musterstadt Berlin", purpose="")])  # 2 von 3 Wörtern gleich: unter der Schwelle für "gleicher Umsatz"
        self.assertEqual((len(p["add"]), p["stats"]["moegliche_dubletten"]), (1, 1))

    def test_export_anderes_format_gleicher_tag_betrag_aehnlicher_text_ist_dublette(self):
        """T-110: Export statt Auszug; Text weicht ab (Referenzen, Zusätze), Tag und Betrag gleich."""
        s = new_store()
        run_import(s, [nb("a1", cp="Edeka Markt Musterstadt", purpose="Kartenzahlung girocard Einkauf")])
        p = plan(s, [nb("b1", cp="Edeka Musterstadt", purpose="Einkauf")])
        self.assertEqual((len(p["add"]), p["stats"]["duplikate_aehnlich"]), (0, 1))
        p = plan(s, [nb("b1", cp="Edeka Musterstadt", purpose="Einkauf"), nb("b2", cp="Edeka Musterstadt", purpose="Einkauf")])
        self.assertEqual((len(p["add"]), p["stats"]["duplikate_aehnlich"]), (1, 1))  # nur ein vorhandener Umsatz, der zweite ist neu

    def test_zu_weit_oder_anderer_text_oder_betrag_ist_neu(self):
        s = new_store()
        run_import(s, [nb("a1", cp="Edeka", purpose="Einkauf")])
        for other in (nb("b1", day="2026-11-14", cp="Edeka", purpose="Einkauf"),   # 4 Tage später
                      nb("b2", cp="Tankstelle", purpose="Diesel"),                   # anderer Text
                      nb("b3", amount=-12.6, cp="Edeka", purpose="Einkauf"),         # anderer Betrag
                      nb("b4", day="2026-12-10", cp="Edeka", purpose="Einkauf")):    # nächster Monat
            p = plan(s, [other])
            self.assertEqual((len(p["add"]), p["possible"]), (1, []), other["key"])
            self.assertNotIn("moegliche_dubletten", p["stats"])

    def test_zwei_echte_gleiche_umsaetze_am_selben_tag(self):
        s = new_store()
        run_import(s, [nb("a1")])
        p = plan(s, [nb("b1"), nb("b2")])  # zwei gleiche Käufe, einer schon vorhanden: genau einer ist neu
        self.assertEqual((len(p["add"]), p["stats"]["duplikate"], p["possible"]), (1, 1, []))
        run_import(s, [nb("c1"), nb("c2")])
        self.assertEqual(len([b for b in s.bookings.values() if b["amount"] == -12.5]), 2)

    def test_vorhandener_umsatz_zaehlt_nur_einmal(self):
        s = new_store()
        run_import(s, [nb("a1", cp="Stadtwerke", purpose="Abschlag Strom")])
        p = plan(s, [nb("b1", day="2026-11-11", cp="Stadtwerke", purpose="Abschlag Strom"), nb("b2", day="2026-11-12", cp="Stadtwerke", purpose="Abschlag Strom")])
        self.assertEqual((len(p["add"]), p["stats"]["moegliche_dubletten"]), (2, 1))

    def test_nur_bank_umsaetze_zaehlen(self):
        s = new_store()
        s.bookings["m1"] = {"source": "manual", "date": "2026-11-10", "amount": -12.5, "counterparty": "Edeka", "purpose": "", "type": "", "key": "m"}
        p = plan(s, [nb("b1", cp="Edeka", purpose="")])
        self.assertEqual(p["possible"], [])
        self.assertEqual(p["stats"]["manuell_zugeordnet"], 1)


class Protokoll(unittest.TestCase):
    def test_mogliche_dubletten_im_protokoll_und_rueckgaengig(self):
        s = new_store()
        run_import(s, [nb("a1", cp="Stadtwerke", purpose="Abschlag Strom")])
        run_import(s, [nb("b1", day="2026-11-12", cp="Stadtwerke", purpose="Abschlag Strom")], now="2026-12-04T11:00")
        log = s.import_log()[-1]
        self.assertEqual((log["added"], log["stats"]["moegliche_dubletten"], len(log["possible"])), (1, 1, 1))
        self.assertEqual(log["possible"][0]["existing_date"], "2026-11-10")
        self.assertEqual(len(s.bookings), 2)  # nichts still verworfen

    def test_protokoll_begrenzt_und_wiederherstellbar(self):
        s = new_store()
        run_import(s, [nb(f"a{i}", day="2026-11-01", amount=-float(i + 1), cp="Shop", purpose="Kauf") for i in range(40)])
        run_import(s, [nb(f"b{i}", day="2026-11-02", amount=-float(i + 1), cp="Shop", purpose="Kauf") for i in range(40)], now="2026-12-04T11:00")
        log = s.import_log()[-1]
        self.assertEqual((log["stats"]["moegliche_dubletten"], len(log["possible"])), (40, 30))

    def test_verdrahtung(self):
        init = (base / "__init__.py").read_text(encoding="utf-8")
        self.assertIn('"moegliche": plan["possible"][:30]', init)
        self.assertIn('plan["skipped"], dt_util.now().isoformat(timespec="minutes"), files, plan["possible"]', init)
        self.assertIn('"files", "possible")', (base / "paneldata.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
