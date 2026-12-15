"""Test der Wiederherstellung aus dem Export (Aufgabe T-042).

Start: python -X utf8 -I tests/test_restore.py
Prüft mit erfundenen Daten: Rundlauf Export -> Einlesen, Ablehnung unbrauchbarer Dateien (kein ZIP, fremdes ZIP, fremdes Format,
neuere Exportversion, neuere Schemaversion, kaputte Struktur), Gegenüberstellung der Anzahlen und `FinanzStore.restore_all`
(ersetzt alles, Rücknahme bei Fehlern, nichts bei nicht geladenen Daten).
"""

import copy
import importlib.util
import io
import json
import pathlib
import sys
import types
import unittest
import zipfile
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
pkg = types.ModuleType("fcr")
pkg.__path__ = [str(base)]
sys.modules["fcr"] = pkg
for name in ("const", "migrations", "dataexport", "restore", "rhythm", "bookings", "store"):
    spec = importlib.util.spec_from_file_location(f"fcr.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fcr.{name}"] = mod
    spec.loader.exec_module(mod)
rs, dx, mg = sys.modules["fcr.restore"], sys.modules["fcr.dataexport"], sys.modules["fcr.migrations"]
FinanzStore = sys.modules["fcr.store"].FinanzStore

DATA = {
    "schema_version": 1,
    "categories": {"c1": {"name": "Lebensmittel", "direction": "expense"}},
    "items": {"i1": {"name": "Miete", "category": "c1", "amount": 650.0, "months": [1, 2, 3]}},
    "actuals": {"i1|2026-10": 650.0, "i1|2026-11": 655.5},
    "positions": {"p1": {"name": "Welt-ETF", "isin": "IE0000000001", "depot": "d1"}},
    "prices": {"p1": {"2026-11-27": 100.5, "2026-11-28": 101.25}},
    "price_live": {},
    "transactions": {"t1": {"position": "p1", "date": "2026-11-01", "side": "buy", "units": 2.5, "price": 99.0}},
    "plans": {},
    "depots": {"d1": {"name": "Depot A"}},
    "settings": {"language": "de", "online_prices": False},
    "bookings": {"b1": {"date": "2026-11-20", "amount": -12.5, "description": "Einkauf; Ä Ö Ü ß", "category": "c1"}},
    "rules": {"r1": {"pattern": "edeka", "category": "c1"}},
    "accounts": {"a1": {"name": "Giro"}},
    "balances": {"a1": {"2026-11-20": 1000.0}},
    "amazon": {},
}


def make_zip(payload=None, **doc_overrides) -> bytes:
    """Export wie `build_zip`, aber mit änderbaren Kopffeldern."""
    raw = dx.build_zip(copy.deepcopy(DATA if payload is None else payload), "2026-12-01T10:00:00", "0.16.0")
    if not doc_overrides:
        return raw
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        doc = json.loads(zf.read("finanzcheck.json"))
    doc.update(doc_overrides)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as zf:
        zf.writestr("finanzcheck.json", json.dumps(doc))
    return out.getvalue()


class Reading(unittest.TestCase):
    def test_roundtrip(self):
        r = rs.read_export(make_zip())
        self.assertEqual(r["data"], DATA)
        self.assertEqual(r["exported"], "2026-12-01T10:00:00")
        self.assertEqual(r["app_version"], "0.16.0")
        self.assertEqual(r["schema_from"], 1)
        self.assertEqual(r["ignored"], [])

    def test_old_export_without_schema_version(self):
        data = {k: v for k, v in DATA.items() if k != "schema_version"}
        r = rs.read_export(make_zip(data))
        self.assertEqual(r["data"]["schema_version"], 1)
        self.assertEqual(r["data"]["bookings"], DATA["bookings"])

    def test_unknown_keys_are_ignored_and_listed(self):
        r = rs.read_export(make_zip({**DATA, "zukunft": {"x": 1}}))
        self.assertNotIn("zukunft", r["data"])
        self.assertEqual(r["ignored"], ["zukunft"])

    def test_rejects_not_a_zip(self):
        for raw in (b"", b"hallo", b"%PDF-1.4 ..."):
            with self.assertRaises(rs.RestoreError):
                rs.read_export(raw)

    def test_rejects_foreign_zip(self):
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as zf:
            zf.writestr("andere.txt", "x")
        with self.assertRaises(rs.RestoreError) as ctx:
            rs.read_export(out.getvalue())
        self.assertIn("finanzcheck.json", str(ctx.exception))

    def test_rejects_broken_json_and_wrong_format(self):
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as zf:
            zf.writestr("finanzcheck.json", "{kaputt")
        with self.assertRaises(rs.RestoreError):
            rs.read_export(out.getvalue())
        with self.assertRaises(rs.RestoreError):
            rs.read_export(make_zip(format="anderes-programm"))
        with self.assertRaises(rs.RestoreError):
            rs.read_export(make_zip(version="x"))

    def test_rejects_newer_export_format(self):
        with self.assertRaises(rs.RestoreError) as ctx:
            rs.read_export(make_zip(version=dx.FORMAT_VERSION + 1))
        self.assertIn("aktualisieren", str(ctx.exception))

    def test_rejects_newer_schema(self):
        with self.assertRaises(rs.RestoreError) as ctx:
            rs.read_export(make_zip({**DATA, "schema_version": mg.SCHEMA_VERSION + 1}))
        self.assertIn("Schemaversion", str(ctx.exception))

    def test_rejects_bad_structure(self):
        for data in (
            {"categories": []},  # Liste statt Wörterbuch
            {"bookings": {"b1": "kein Objekt"}},  # Eintrag ist kein Objekt
            {"zukunft": {}},  # keine bekannten Daten
            {},
        ):
            with self.assertRaises(rs.RestoreError, msg=str(data)):
                rs.read_export(make_zip(data))
        with self.assertRaises(rs.RestoreError):
            rs.read_export(make_zip(data="text"))

    def test_rejects_oversized_json(self):
        old = rs.MAX_JSON_BYTES
        rs.MAX_JSON_BYTES = 10
        try:
            with self.assertRaises(rs.RestoreError):
                rs.read_export(make_zip())
        finally:
            rs.MAX_JSON_BYTES = old


class Comparing(unittest.TestCase):
    def test_counts(self):
        rows = {r["key"]: r for r in rs.compare({"bookings": {"a": {}}, "prices": {"p": {"d1": 1}}}, DATA)}
        self.assertEqual((rows["bookings"]["now"], rows["bookings"]["export"]), (1, 1))
        self.assertEqual((rows["prices"]["now"], rows["prices"]["export"]), (1, 2))  # einzelne Kurse, nicht Positionen
        self.assertEqual((rows["categories"]["now"], rows["categories"]["export"]), (0, 1))
        self.assertEqual(rows["balances"]["export"], 1)
        self.assertEqual([r["key"] for r in rs.compare({}, {})], list(rs.COLLECTIONS))

    def test_every_store_collection_is_covered(self):
        s = FinanzStore(MagicMock())
        keys = set(s._as_dict()) - {"schema_version"}
        self.assertEqual(keys, set(rs.COLLECTIONS), "neue Sammlung im Speicher: in restore.COLLECTIONS ergänzen")


class Applying(unittest.TestCase):
    def new_store(self):
        s = FinanzStore(MagicMock())
        s.bookings = {"alt": {"description": "alt"}}
        s.settings = {"language": "en"}
        s.items = {"x": {"name": "Alt"}}
        s._store = MagicMock()
        return s

    def test_replaces_everything(self):
        s = self.new_store()
        s.restore_all(rs.read_export(make_zip())["data"])
        self.assertEqual(s.bookings, DATA["bookings"])
        self.assertEqual(s.items, DATA["items"])
        self.assertEqual(s.settings, DATA["settings"])
        self.assertEqual(s.prices, DATA["prices"])
        self.assertEqual({k: v for k, v in s.export_dict().items() if k != "schema_version"}, {k: v for k, v in DATA.items() if k != "schema_version"})
        s._store.async_delay_save.assert_called()

    def test_missing_collection_is_emptied_and_data_is_copied(self):
        s = self.new_store()
        src = {"categories": {"c1": {"name": "N"}}}
        s.restore_all(src)
        self.assertEqual(s.bookings, {})
        s.categories["c1"]["name"] = "geändert"
        self.assertEqual(src["categories"]["c1"]["name"], "N")  # keine gemeinsame Referenz

    def test_rolls_back_on_error(self):
        s = self.new_store()
        before = copy.deepcopy(s._as_dict())

        def boom():
            raise RuntimeError("Speichern kaputt")

        s._save = boom
        with self.assertRaises(RuntimeError):
            s.restore_all(rs.read_export(make_zip())["data"])
        self.assertEqual(s._as_dict(), before)

    def test_blocked_store_refuses(self):
        s = self.new_store()
        s.blocked = "zu neue Daten"
        with self.assertRaises(RuntimeError):
            s.restore_all(DATA)
        self.assertEqual(s.bookings, {"alt": {"description": "alt"}})


class Wiring(unittest.TestCase):
    def test_view_is_registered_and_checks_user(self):
        src = (base / "panel.py").read_text(encoding="utf-8")
        self.assertIn("hass.http.register_view(RestoreView())", src)
        view = src[src.index("class RestoreView") : src.index("async def async_register")]
        self.assertIn("user_allowed(", view)
        # erst Sicherung des jetzigen Stands, dann Ersetzen
        self.assertLess(view.index("build_zip"), view.index("restore_all"))
        # ohne apply=1 wird nichts verändert
        self.assertLess(view.index("if not apply"), view.index("restore_all"))


if __name__ == "__main__":
    unittest.main()
