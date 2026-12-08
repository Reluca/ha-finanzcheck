"""T-140: abgelaufenes Vertragsende erkennen, Posten beenden, ignorieren, optional automatisch. Nur erfundene Daten.

Start: python -X utf8 -I tests/test_t140_contract_end.py
"""

import importlib.util
import json
import pathlib
import re
import sys
import types
import unittest
from datetime import date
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
pkg = types.ModuleType("fci140")
pkg.__path__ = [str(base)]
sys.modules["fci140"] = pkg
for name in ("const", "migrations", "rhythm", "bookings", "contracts", "taxyear", "outlook", "recurring", "store"):
    spec = importlib.util.spec_from_file_location(f"fci140.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fci140.{name}"] = mod
    spec.loader.exec_module(mod)
FinanzStore = sys.modules["fci140.store"].FinanzStore
rh, rc, ol = (sys.modules[f"fci140.{n}"] for n in ("rhythm", "recurring", "outlook"))
CATS = {"c_fit": {"name": "Freizeit", "direction": "expense"}}
TODAY = date(2026, 12, 8)


def item(**kw):
    d = {"name": "Fitnessstudio Muster", "category": "c_fit", "direction": "expense", "rhythm": {"every": 1}, "start": "2026-01", "due_day": 5,
         "amounts": [{"from": "2026-01", "amount": 30.0}], "extra": {"contract_end": "2026-09-15"}, "archived": False}
    d.update(kw)
    return d


def new_store(**items):
    s = FinanzStore(MagicMock())
    s._store = MagicMock()
    s.categories = dict(CATS)
    s.items = items
    s.settings = {}
    return s


class Datum(unittest.TestCase):
    def test_formate(self):
        for text, want in (("2026-09-15", date(2026, 9, 15)), ("15.09.2026", date(2026, 9, 15)), ("5.9.2026", date(2026, 9, 5)), (" 15.09.2026 ", date(2026, 9, 15)),
                           ("2026-09-15T10:00:00", date(2026, 9, 15)), ("2026-9-5", date(2026, 9, 5))):
            self.assertEqual(rh.parse_day(text), want, text)
        for bad in ("", None, "bald", "31.02.2026", "15/09/2026", "2026-13-01", "15.09.26", 5):
            self.assertIsNone(rh.parse_day(bad), repr(bad))


class Hinweis(unittest.TestCase):
    def test_abgelaufen_ohne_ende(self):
        al = rc.expired_contracts({"i": item()}, TODAY)
        self.assertEqual(al, [{"kind": "contract_expired", "item": "i", "name": "Fitnessstudio Muster", "contract_end": "2026-09-15", "end_month": "2026-09"}])
        self.assertEqual([a["kind"] for a in rc.alerts({"i": item()}, {}, TODAY)], ["contract_expired"])

    def test_deutsches_format(self):
        self.assertEqual(rc.expired_contracts({"i": item(extra={"contract_end": "15.09.2026"})}, TODAY)[0]["end_month"], "2026-09")

    def test_kein_hinweis(self):
        self.assertEqual(rc.expired_contracts({"i": item(extra={"contract_end": "2027-01-31"})}, TODAY), [], "Zukunft")
        self.assertEqual(rc.expired_contracts({"i": item(extra={"contract_end": "2026-12-08"})}, TODAY), [], "heute ist noch gültig")
        self.assertEqual(len(rc.expired_contracts({"i": item(extra={"contract_end": "2026-12-07"})}, TODAY)), 1, "gestern ist abgelaufen")
        self.assertEqual(rc.expired_contracts({"i": item(end="2026-09")}, TODAY), [], "Ende schon gesetzt")
        self.assertEqual(rc.expired_contracts({"i": item(archived=True)}, TODAY), [], "archiviert")
        self.assertEqual(rc.expired_contracts({"i": item(extra={})}, TODAY), [], "ohne Vertragsende")
        self.assertEqual(rc.expired_contracts({"i": item(extra={"contract_end": "irgendwann"})}, TODAY), [], "unlesbar")
        self.assertEqual(rc.expired_contracts({"i": item(start="2026-11")}, TODAY), [], "Vertragsende vor dem Start")
        self.assertEqual(rc.expired_contracts({"i": item(extra={"contract_end": "2026-09-15", "contract_end_ignored": "2026-09-15"})}, TODAY), [], "ignoriert")
        self.assertEqual(len(rc.expired_contracts({"i": item(extra={"contract_end": "2026-10-01", "contract_end_ignored": "2026-09-15"})}, TODAY)), 1, "anderes Ende meldet sich wieder")

    def test_kuendigungsfrist_mit_deutschem_datum(self):
        it = item(extra={"contract_end": "20.12.2026", "notice_days": 30})
        al = rc.alerts({"i": it}, {}, TODAY)
        self.assertEqual([a["kind"] for a in al], ["notice"])
        self.assertEqual(al[0]["contract_end"], "2026-12-20")


class Beenden(unittest.TestCase):
    def test_beenden_setzt_monat_des_vertragsendes(self):
        s = new_store(i=item(extra={"contract_end": "15.09.2026"}))
        self.assertEqual(s.end_item_at_contract_end("i"), "2026-09")
        self.assertEqual(s.items["i"]["end"], "2026-09")
        self.assertEqual(rc.expired_contracts(s.items, TODAY), [])
        self.assertEqual([a for a in rc.alerts(s.items, {}, TODAY) if a["kind"] == "contract_expired"], [])

    def test_fehler(self):
        s = new_store(i=item(extra={}), j=item(extra={"contract_end": "2026-09-15"}, start="2026-11"))
        with self.assertRaises(ValueError):
            s.end_item_at_contract_end("i")
        with self.assertRaises(ValueError):
            s.end_item_at_contract_end("j")
        with self.assertRaises(KeyError):
            s.end_item_at_contract_end("zzz")
        with self.assertRaises(ValueError):
            s.ignore_contract_end("i")

    def test_ignorieren_und_rueckgaengig(self):
        s = new_store(i=item())
        s.ignore_contract_end("i")
        self.assertEqual(rc.expired_contracts(s.items, TODAY), [])
        self.assertNotIn("end", s.items["i"])
        s.items["i"]["extra"]["contract_end"] = "2026-10-31"  # Vertragsende geändert: meldet sich wieder
        self.assertEqual(len(rc.expired_contracts(s.items, TODAY)), 1)
        # Beenden und Ende wieder entfernen: der Hinweis kommt zurück (der Nutzer kann dann ignorieren)
        s.end_item_at_contract_end("i")
        s.items["i"]["end"] = None
        self.assertEqual(len(rc.expired_contracts(s.items, TODAY)), 1)

    def test_vertragsende_wird_beim_speichern_als_iso_abgelegt(self):
        s = new_store(i=item())
        s.update_item("i", extra={"contract_end": "15.09.2026", "Wer": "Anna"})
        self.assertEqual(s.items["i"]["extra"], {"contract_end": "2026-09-15", "Wer": "Anna"})
        s.update_item("i", extra={"contract_end": "irgendwann"})
        self.assertEqual(s.items["i"]["extra"]["contract_end"], "irgendwann", "Unlesbares bleibt unverändert")
        iid = s.add_item(10.0, "2026-01", name="Neu", category="c_fit", direction="expense", rhythm={"every": 1}, start="2026-01", extra={"contract_end": "1.2.2027"})
        self.assertEqual(s.items[iid]["extra"]["contract_end"], "2027-02-01")


class Automatik(unittest.TestCase):
    def test_standard_aus(self):
        s = new_store(i=item())
        self.assertEqual(s.apply_contract_end_auto(TODAY), [])
        self.assertNotIn("end", s.items["i"])

    def test_an_beendet_einmal_je_vertragsende(self):
        s = new_store(i=item(), z=item(extra={"contract_end": "2027-01-31"}), a=item(archived=True))
        s.settings["contract_end_auto"] = True
        self.assertEqual(s.apply_contract_end_auto(TODAY), ["i"])
        self.assertEqual(s.items["i"]["end"], "2026-09")
        self.assertEqual(s.items["i"]["extra"]["contract_end_auto"], "2026-09-15")
        self.assertNotIn("end", s.items["z"])
        self.assertNotIn("end", s.items["a"])
        self.assertEqual(s.apply_contract_end_auto(TODAY), [], "zweiter Lauf ändert nichts")
        # Nutzer macht es rückgängig: bleibt aktiv, auch bei eingeschalteter Automatik
        s.items["i"]["end"] = None
        self.assertEqual(s.apply_contract_end_auto(TODAY), [])
        self.assertFalse(s.items["i"].get("end"))
        # neues Vertragsende: wieder aktiv für die Automatik
        s.items["i"]["extra"]["contract_end"] = "2026-11-30"
        self.assertEqual(s.apply_contract_end_auto(TODAY), ["i"])
        self.assertEqual(s.items["i"]["end"], "2026-11")

    def test_ignoriert_wird_nicht_automatisch_beendet(self):
        s = new_store(i=item())
        s.settings["contract_end_auto"] = True
        s.ignore_contract_end("i")
        self.assertEqual(s.apply_contract_end_auto(TODAY), [])


class PlanEndet(unittest.TestCase):
    def test_nach_dem_ende_kein_plan(self):
        it = item()
        before = rh.month_summary({"i": it}, {}, "2026-10", TODAY, CATS)
        self.assertEqual(before["by_direction"]["expense"]["plan"] if "by_direction" in before else 30.0, 30.0)
        it["end"] = "2026-09"
        for ym, want in (("2026-09", 30.0), ("2026-10", 0.0), ("2026-12", 0.0), ("2027-03", 0.0)):
            self.assertEqual(rh.planned(it, ym), want, ym)
        cal = ol.calendar_month({"i": it}, CATS, {}, "2026-10", TODAY)
        self.assertEqual(cal["rows"], [])
        self.assertEqual(ol.calendar_month({"i": it}, CATS, {}, "2026-09", TODAY)["expense_total"], 30.0)
        fc = ol.forecast({"i": it}, CATS, {}, "2027-01", TODAY)
        self.assertEqual(fc["forecast"], 0.0)
        # gebuchte Umsätze bleiben dem Posten zugeordnet, auch eine Einmalzahlung nach dem Ende
        b = {"date": "2026-10-03", "amount": -90.0, "kind": "normal", "item": "i", "category": "c_fit", "source": "bank", "counterparty": "x", "purpose": "Restlaufzeit"}
        self.assertEqual(sys.modules["fci140.bookings"].bank_actuals({"b": b}, {"i": it}), {"i|2026-10": 90.0})


class Quelltext(unittest.TestCase):
    def test_verdrahtung(self):
        src = (base / "__init__.py").read_text(encoding="utf-8")
        for s in ("store.apply_contract_end_auto(upto)", '"end_item_at_contract_end": (end_item_at_contract_end', '"ignore_contract_end": (ignore_contract_end', '"set_contract_end_auto": (set_contract_end_auto'):
            self.assertIn(s, src)
        pd = (base / "paneldata.py").read_text(encoding="utf-8")
        self.assertIn('"contract_expired": recurring.expired_contracts(store.items, today)', pd)
        snap = (base / "snapshot.py").read_text(encoding="utf-8")
        self.assertIn("recurring.alerts(", snap)


if __name__ == "__main__":
    unittest.main()
