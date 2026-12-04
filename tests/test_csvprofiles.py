"""Test der CSV-Profilverwaltung und der Zeilenliste im CSV-Dialog (T-001, T-002). Start: python -X utf8 -I tests/test_csvprofiles.py"""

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
for name in ("const", "migrations", "rhythm", "bookings", "bankstatement", "csvimport", "store", "paneldata"):
    spec = importlib.util.spec_from_file_location(f"fci.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fci.{name}"] = mod
    spec.loader.exec_module(mod)
cv = sys.modules["fci.csvimport"]
st = sys.modules["fci.store"]
FinanzStore = sys.modules["fci.store"].FinanzStore




def new_store():
    s = FinanzStore(MagicMock())
    s._store = MagicMock()
    return s


HEAD1, HEAD2 = ["datum", "betrag", "zweck"], ["buchungstag", "betrag"]


class Profile(unittest.TestCase):
    def test_speichern_mit_name_spalten_und_nutzung(self):
        s = new_store()
        s.save_csv_profile(HEAD1, {"date": 0}, {}, ["Datum", "Betrag", "Zweck"], "Umsatz_Oktober", "2026-12-04")
        p = s.csv_profiles[0]
        self.assertEqual((p["name"], p["columns"], p["used"]), ("Umsatz_Oktober", ["Datum", "Betrag", "Zweck"], "2026-12-04"))
        s.rename_csv_profile(st.csv_profile_id(HEAD1), "  Meine Bank  ")
        s.save_csv_profile(HEAD1, {"date": 0, "amount": 1}, {}, None, "Umsatz_November", "2026-12-05")  # gleicher Kopf: Name bleibt
        p = s.csv_profiles[0]
        self.assertEqual((p["name"], p["used"], p["fields"]), ("Meine Bank", "2026-12-05", {"date": 0, "amount": 1}))
        self.assertEqual(p["columns"], ["Datum", "Betrag", "Zweck"])
        self.assertEqual(len(s.csv_profiles), 1)

    def test_loeschen_und_unbekannt(self):
        s = new_store()
        s.save_csv_profile(HEAD1, {}, {})
        s.save_csv_profile(HEAD2, {}, {})
        s.delete_csv_profile(st.csv_profile_id(HEAD1))
        self.assertEqual([p["header"] for p in s.csv_profiles], [HEAD2])
        for fn in (lambda: s.delete_csv_profile("nope"), lambda: s.rename_csv_profile("nope", "x")):
            with self.assertRaises(KeyError):
                fn()

    def test_hoechstens_zehn(self):
        s = new_store()
        for i in range(12):
            s.save_csv_profile([f"h{i}"], {}, {})
        self.assertEqual(len(s.csv_profiles), 10)
        self.assertEqual(s.csv_profiles[0]["header"], ["h11"])

    def test_alte_profile_ohne_name_funktionieren(self):
        s = new_store()
        s.settings["csv_profiles"] = [{"header": HEAD1, "fields": {"date": 0}, "options": {}}]  # Stand vor dieser Version
        pid = st.csv_profile_id(HEAD1)
        s.rename_csv_profile(pid, "Alt")
        self.assertEqual(s.csv_profiles[0]["name"], "Alt")

    def test_kennung_in_den_panel_daten_gleich(self):
        pd = sys.modules["fci.paneldata"]
        import inspect
        self.assertIn('hashlib.sha1("|".join(p.get("header", [])).encode("utf-8")).hexdigest()[:8]', inspect.getsource(pd))
        self.assertEqual(st.csv_profile_id(["a", "b"]), __import__("hashlib").sha1(b"a|b").hexdigest()[:8])

    def test_dienste_sind_verdrahtet(self):
        src = (base / "__init__.py").read_text(encoding="utf-8")
        for name in ("rename_csv_profile", "delete_csv_profile"):
            self.assertIn(f'"{name}": (', src)
            self.assertRegex((base / "services.yaml").read_text(encoding="utf-8"), rf"(?m)^{name}:")


class Zeilenliste(unittest.TestCase):
    def test_liste_aller_umsaetze(self):
        csv = ("Buchungstag;Betrag;Verwendungszweck;Name\n" + "".join(f"{d:02d}.11.2026;-{d},50;Zweck {d};Laden\n" for d in range(1, 28))).encode("utf-8")
        a = cv.analyse(csv)
        self.assertEqual((a["count"], len(a["listing"])), (27, 27))
        self.assertEqual(a["listing"][0], ["2026-11-01", -1.5, "Laden · Zweck 1"])

    def test_liste_ist_begrenzt(self):
        n = cv.LISTING_MAX + 20
        csv = ("Buchungstag;Betrag\n" + "".join("01.11.2026;-1,00\n" for _ in range(n))).encode("utf-8")
        a = cv.analyse(csv)
        self.assertEqual((a["count"], len(a["listing"])), (n, cv.LISTING_MAX))
        # ... und taucht im Ergebnis des Imports (Analyse für den Dialog) auf, aber nicht in der Importdatei
        r = cv.build_import([("a.csv", csv)])
        self.assertEqual(len(r["analysis"]["listing"]), cv.LISTING_MAX)


if __name__ == "__main__":
    unittest.main()
