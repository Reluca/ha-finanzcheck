"""Test von Importprotokoll, Rückgängig und gemerkten gelöschten Umsätzen (Aufgaben T-003 und T-036).

Start: python -X utf8 -I tests/test_importlog.py
Prüft mit erfundenen Umsätzen und dem echten FinanzStore (Attrappen für Home Assistant): Gründe für übersprungene Umsätze,
Importkennung, Protokolleintrag, Rückgängig (Probelauf und Anwenden, manuelle Einträge kommen zurück), gelöschte Bank-Umsätze
werden beim nächsten Import nicht wieder angelegt, aber nach "Vergessen" schon, Rückgängig zählt nicht als Löschen.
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


def nb(key, day="2026-11-10", amount=-12.5, cp="Edeka", purpose="Einkauf"):
    return {"key": key, "date": day, "valuta": day, "amount": amount, "counterparty": cp, "purpose": purpose, "type": "Lastschrift"}


def plan(store, new):
    return bk.plan_import(store.bookings, new, {}, {}, {}, lambda n: f"cat:{n}", store.deleted_bookings())


def run_import(store, new, now="2026-12-03T10:00"):
    p = plan(store, new)
    store.apply_import(p["add"], p["remove"], p["stats"], p["skipped"], now)
    return p


def new_store():
    s = FinanzStore(MagicMock())
    s._store = MagicMock()
    return s


class Protocol(unittest.TestCase):
    def test_import_gets_id_and_log_entry(self):
        s = new_store()
        run_import(s, [nb("k1"), nb("k2", amount=-3.0)])
        self.assertEqual(len(s.bookings), 2)
        log = s.import_log()
        self.assertEqual(len(log), 1)
        iid = log[0]["id"]
        self.assertTrue(all(b["import_id"] == iid for b in s.bookings.values()))
        self.assertEqual((log[0]["added"], log[0]["time"]), (2, "2026-12-03T10:00"))

    def test_skip_reasons(self):
        s = new_store()
        run_import(s, [nb("k1")])
        p = plan(s, [nb("k1"), nb("k3", amount=-1.0)])  # gleiche Kennung + neuer Umsatz
        self.assertEqual([x["reason"] for x in p["skipped"]], ["bereits vorhanden (gleiche Kennung)"])
        self.assertEqual((p["stats"]["duplikate_kennung"], p["stats"]["neu"]), (1, 1))
        q = plan(s, [nb("k9")])  # gleicher Umsatz mit anderer Kennung (z. B. anderes Exportformat)
        self.assertEqual([x["reason"] for x in q["skipped"]], ["bereits vorhanden (gleicher Umsatz)"])
        self.assertEqual((q["stats"]["duplikate"], q["stats"]["duplikate_umsatz"], len(q["add"])), (1, 1, 0))

    def test_skipped_are_logged_and_capped(self):
        s = new_store()
        run_import(s, [nb(f"k{i}", amount=-float(i + 1)) for i in range(40)])
        run_import(s, [nb(f"k{i}", amount=-float(i + 1)) for i in range(40)], now="2026-12-03T11:00")
        second = s.import_log()[-1]
        self.assertEqual(second["added"], 0)
        self.assertEqual(second["stats"]["duplikate"], 40)
        self.assertEqual(len(second["skipped"]), 30)  # Protokoll bleibt klein
        self.assertEqual(set(second["skipped"][0]), {"date", "amount", "text", "reason"})

    def test_log_is_limited(self):
        s = new_store()
        for i in range(s.IMPORT_LOG_MAX + 5):
            run_import(s, [nb(f"k{i}", amount=-float(i + 1))])
        self.assertEqual(len(s.import_log()), s.IMPORT_LOG_MAX)

    def test_manual_entries_are_matched_and_kept_in_log(self):
        s = new_store()
        s.bookings["m1"] = {"source": "manual", "date": "2026-11-12", "amount": -12.5, "counterparty": "Edeka (bar)", "note": "bar bezahlt", "category": "c1"}
        p = run_import(s, [nb("k1")])
        self.assertEqual(p["stats"]["manuell_zugeordnet"], 1)
        self.assertNotIn("m1", s.bookings)
        self.assertIn("m1", s.import_log()[-1]["merged"])


class Quelldateien(unittest.TestCase):
    """T-055: Das Protokoll nennt die Dateien eines Imports (nur Name, Format, Layout, Zeitraum, Anzahl)."""

    def test_import_files_aus_der_importdatei(self):
        stm = [
            {"datei": "C:\\Users\\x\\Auszug_10.pdf", "von": "2026-10-01", "bis": "2026-10-31", "anzahl": 12, "layout": "sparkasse"},
            {"datei": "/home/u/umsatz.csv", "von": "2026-11-01", "bis": "2026-11-30", "anzahl": 4, "format": "csv"},
            {"datei": "alt.pdf", "anzahl": "x"},  # alter Eintrag ohne Layout, Anzahl unbrauchbar
            {"datei": ""}, {"anzahl": 3}, "kaputt",
        ]
        f = bk.import_files(stm)
        self.assertEqual([x["name"] for x in f], ["Auszug_10.pdf", "umsatz.csv", "alt.pdf"])  # ohne Pfad
        self.assertEqual((f[0]["format"], f[0]["layout"], f[0]["anzahl"]), ("pdf", "sparkasse", 12))
        self.assertEqual((f[1]["format"], f[1]["von"], f[1]["bis"]), ("csv", "2026-11-01", "2026-11-30"))
        self.assertEqual((f[2]["format"], f[2]["anzahl"]), ("", None))
        self.assertEqual(bk.import_files(None), [])
        self.assertEqual(len(bk.import_files([{"datei": f"d{i}.csv"} for i in range(30)])), 20)

    def test_protokoll_speichert_dateien(self):
        s = new_store()
        p = plan(s, [nb("k1")])
        files = bk.import_files([{"datei": "a.csv", "format": "csv", "anzahl": 1}])
        s.apply_import(p["add"], p["remove"], p["stats"], p["skipped"], "2026-12-04T10:00", files)
        self.assertEqual(s.import_log()[0]["files"][0]["name"], "a.csv")
        run_import(s, [nb("k2", amount=-1.0)])  # Import ohne Dateiangabe (z. B. älterer Aufrufer)
        self.assertEqual(s.import_log()[1]["files"], [])
        for bid, b in s.bookings.items():
            self.assertEqual(b["source"], "bank")  # "source" ist die Herkunft (Bank/Hand), kein Dateiname
            self.assertFalse({"file", "files", "datei"} & set(b))  # Dateiname steht nur im Protokoll, nicht an den Umsätzen

    def test_panel_daten_und_verdrahtung(self):
        src = (base / "__init__.py").read_text(encoding="utf-8")
        self.assertIn('bk.import_files(payload.get("statements"))', src)
        self.assertIn('"undone", "files")', (base / "paneldata.py").read_text(encoding="utf-8"))


class Undo(unittest.TestCase):
    def test_preview_changes_nothing(self):
        s = new_store()
        run_import(s, [nb("k1"), nb("k2", amount=-3.0)])
        iid = s.import_log()[-1]["id"]
        before = {k: dict(v) for k, v in s.bookings.items()}
        info = s.undo_import(iid, dry_run=True)
        self.assertEqual(info["entfernt"], 2)
        self.assertEqual(s.bookings, before)
        self.assertFalse(s.import_log()[-1].get("undone"))

    def test_undo_removes_exactly_this_import(self):
        s = new_store()
        run_import(s, [nb("k1")])
        first_ids = set(s.bookings)
        run_import(s, [nb("k2", amount=-3.0), nb("k3", amount=-4.0)])
        s.bookings["m9"] = {"source": "manual", "date": "2026-11-01", "amount": -1.0}
        second = s.import_log()[-1]["id"]
        info = s.undo_import(second, dry_run=False)
        self.assertEqual(info["entfernt"], 2)
        self.assertEqual(set(s.bookings), first_ids | {"m9"})
        self.assertTrue(s.import_log()[-1]["undone"])

    def test_undo_restores_merged_manual_entries(self):
        s = new_store()
        manual = {"source": "manual", "date": "2026-11-12", "amount": -12.5, "counterparty": "Edeka (bar)", "note": "bar", "category": "c1"}
        s.bookings["m1"] = dict(manual)
        run_import(s, [nb("k1")])
        info = s.undo_import(s.import_log()[-1]["id"], dry_run=False)
        self.assertEqual((info["entfernt"], info["manuell_wiederhergestellt"]), (1, 1))
        self.assertEqual(s.bookings, {"m1": manual})

    def test_counts_edited_and_posted(self):
        s = new_store()
        run_import(s, [nb("k1"), nb("k2", amount=-3.0)])
        first = next(iter(s.bookings))
        s.bookings[first]["locked"] = True
        s.bookings[first]["posted"] = True
        info = s.undo_import(s.import_log()[-1]["id"], dry_run=True)
        self.assertEqual((info["bearbeitet"], info["verbucht"]), (1, 1))

    def test_unknown_and_twice(self):
        s = new_store()
        run_import(s, [nb("k1")])
        with self.assertRaises(KeyError):
            s.undo_import("gibtsnicht", dry_run=False)
        iid = s.import_log()[-1]["id"]
        s.undo_import(iid, dry_run=False)
        with self.assertRaises(KeyError):
            s.undo_import(iid, dry_run=False)
        self.assertEqual(s.bookings, {})

    def test_reimport_after_undo_works(self):
        s = new_store()
        run_import(s, [nb("k1")])
        s.undo_import(s.import_log()[-1]["id"], dry_run=False)
        self.assertEqual(s.deleted_bookings(), [])  # Rückgängig ist kein Löschen
        p = run_import(s, [nb("k1")])
        self.assertEqual(len(p["add"]), 1)
        self.assertEqual(len(s.bookings), 1)


class DeletedMemory(unittest.TestCase):
    def test_deleted_bank_booking_is_not_recreated(self):
        s = new_store()
        run_import(s, [nb("k1"), nb("k2", amount=-3.0)])
        gone = next(i for i, b in s.bookings.items() if b["key"] == "k1")
        s.delete_booking(gone)
        self.assertEqual(len(s.deleted_bookings()), 1)
        p = plan(s, [nb("k1"), nb("k2", amount=-3.0)])
        self.assertEqual(len(p["add"]), 0)
        self.assertEqual(p["stats"].get("geloescht_uebersprungen"), 1)
        self.assertEqual([x["reason"] for x in p["skipped"] if "gelöscht" in x["reason"]], ["von dir gelöscht"])

    def test_deleted_is_recognised_by_signature_with_new_key(self):
        s = new_store()
        run_import(s, [nb("k1")])
        s.delete_booking(next(iter(s.bookings)))
        p = plan(s, [nb("anderer-schluessel")])  # gleiche Daten, andere Kennung (anderes Exportformat)
        self.assertEqual(len(p["add"]), 0)
        self.assertEqual(p["stats"]["geloescht_uebersprungen"], 1)

    def test_only_one_of_two_identical_is_blocked(self):
        s = new_store()
        run_import(s, [nb("k1"), nb("k2")])  # zwei gleiche Umsätze am selben Tag (gleicher Betrag, gleiche Gegenseite)
        self.assertEqual(len(s.bookings), 2)
        s.delete_booking(next(iter(s.bookings)))
        s.bookings.clear()
        p = plan(s, [nb("x1"), nb("x2")])
        self.assertEqual((len(p["add"]), p["stats"]["geloescht_uebersprungen"]), (1, 1))

    def test_plan_does_not_change_remembered_deletions(self):
        s = new_store()
        run_import(s, [nb("k1")])
        s.delete_booking(next(iter(s.bookings)))
        for _ in range(3):
            plan(s, [nb("k1")])
        self.assertEqual(len(s.deleted_bookings()), 1)

    def test_manual_booking_delete_is_not_remembered(self):
        s = new_store()
        s.bookings["m1"] = {"source": "manual", "date": "2026-11-01", "amount": -1.0}
        s.delete_booking("m1")
        self.assertEqual(s.deleted_bookings(), [])

    def test_forget_brings_them_back(self):
        s = new_store()
        run_import(s, [nb("k1")])
        s.delete_booking(next(iter(s.bookings)))
        self.assertEqual(s.forget_deleted(), 1)
        self.assertEqual(s.forget_deleted(), 0)
        self.assertEqual(len(plan(s, [nb("k1")])["add"]), 1)

    def test_memory_is_limited(self):
        s = new_store()
        s.DELETED_MAX = 3
        for i in range(6):
            s.bookings[f"b{i}"] = {"source": "bank", "key": f"k{i}", "date": "2026-11-01", "amount": -float(i + 1), "counterparty": "x", "purpose": "y"}
            s.delete_booking(f"b{i}")
        self.assertEqual([d["key"] for d in s.deleted_bookings()], ["k3", "k4", "k5"])


class Wiring(unittest.TestCase):
    def test_handlers_use_log_and_memory(self):
        src = (base / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("store.deleted_bookings())", src)  # Import berücksichtigt gelöschte Umsätze
        self.assertIn('plan["stats"], plan["skipped"]', src)  # Protokoll wird geschrieben
        for name in ("undo_import", "forget_deleted_bookings"):
            self.assertIn(f'"{name}": (', src)
            self.assertRegex((base / "services.yaml").read_text(encoding="utf-8"), rf"(?m)^{name}:")


if __name__ == "__main__":
    unittest.main()
