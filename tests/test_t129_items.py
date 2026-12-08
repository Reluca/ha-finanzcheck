"""Posten "mit Zuordnung" (Aufgabe T-129): abgeleitet aus Umsätzen, Start und "Ist automatisch".

Start: python -X utf8 -I tests/test_t129_items.py
"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fci129")
pkg.__path__ = [str(base)]
sys.modules["fci129"] = pkg
for name in ("const", "migrations", "rhythm", "bookings"):
    spec = importlib.util.spec_from_file_location(f"fci129.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fci129.{name}"] = mod
    spec.loader.exec_module(mod)
bk = sys.modules["fci129.bookings"]

TODAY = date(2026, 12, 8)
CATS = {"c1": {"name": "Wohnen"}, "c2": {"name": "Gehalt", "auto_actual": True}}


def item(cat="c1", **kw):
    return {"name": "x", "category": cat, "start": "2026-01", **kw}


def b(d, iid, **kw):
    return {"date": d, "amount": -10.0, "item": iid, **kw}


class Aktiv(unittest.TestCase):
    def run_(self, items, bks, today=TODAY):
        return set(bk.item_activity(items, CATS, bks, today))

    def test_umsatz_im_letzten_jahr(self):
        items = {"neu": item(), "alt": item(), "grenze": item(), "keiner": item()}
        bks = {"1": b("2026-11-01", "neu"), "2": b("2025-11-30", "alt"), "3": b("2025-12-08", "grenze")}
        self.assertEqual(self.run_(items, bks), {"neu", "grenze"})

    def test_aeltere_zuordnung_reicht_nicht(self):
        self.assertEqual(self.run_({"a": item()}, {"1": b("2025-12-07", "a")}), set())

    def test_geplant_laufender_und_naechster_monat(self):
        items = {"jetzt": item(start="2026-12"), "bald": item(start="2027-01"), "spaeter": item(start="2027-02"), "frueher": item(start="2026-11"), "ohne": {"name": "o", "category": "c1"}}
        self.assertEqual(self.run_(items, {}), {"jetzt", "bald"})

    def test_jahreswechsel(self):
        self.assertEqual(self.run_({"a": item(start="2027-01"), "b": item(start="2026-12")}, {}, date(2026, 12, 31)), {"a", "b"})
        self.assertEqual(self.run_({"a": item(start="2026-02"), "b": item(start="2026-01")}, {}, date(2026, 1, 31)), {"a", "b"})

    def test_ist_automatisch_am_posten_oder_der_kategorie(self):
        items = {"kat": item("c2"), "posten_aus": item("c2", auto_actual=False), "posten_an": item("c1", auto_actual=True), "normal": item()}
        self.assertEqual(self.run_(items, {}), {"kat", "posten_an"})

    def test_aufgeteilter_umsatz_und_ohne_posten_zaehlen_nicht(self):
        bks = {"1": b("2026-11-01", "a", splits=[{"amount": -5.0, "category": "c1"}]), "2": b("2026-11-02", None)}
        self.assertEqual(self.run_({"a": item()}, bks), set())

    def test_zuordnen_und_loeschen_wandert(self):
        items = {"a": item()}
        bks = {}
        self.assertEqual(self.run_(items, bks), set())
        bks["1"] = b("2026-12-01", "a")
        self.assertEqual(self.run_(items, bks), {"a"})
        del bks["1"]
        self.assertEqual(self.run_(items, bks), set())

    def test_29_februar(self):
        self.assertEqual(self.run_({"a": item()}, {"1": b("2023-03-01", "a")}, date(2024, 2, 29)), {"a"})
        self.assertEqual(self.run_({"a": item()}, {"1": b("2023-02-27", "a")}, date(2024, 2, 29)), set())

    def test_in_paneldaten(self):
        src = (base / "paneldata.py").read_text(encoding="utf-8")
        self.assertIn('"items_active": bookings.item_activity(', src)


if __name__ == "__main__":
    unittest.main()
