"""Test von Schemaversion und Migrationsrahmen (Aufgabe T-041).

Start: python -X utf8 -I tests/test_migrations.py
Prüft die reine Logik (migrations.py) und das Zusammenspiel mit dem echten FinanzStore (Attrappen für Home Assistant):
alter Bestand ohne Schemaversion, Beispielmigration, fehlgeschlagener Schritt, zu neue Version, Sicherung vor der Migration.
"""

import asyncio
import copy
import importlib.util
import io
import json
import pathlib
import sys
import tempfile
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
pkg = types.ModuleType("fcm")
pkg.__path__ = [str(base)]
sys.modules["fcm"] = pkg
for name in ("const", "migrations", "rhythm", "bookings", "store"):
    spec = importlib.util.spec_from_file_location(f"fcm.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fcm.{name}"] = mod
    spec.loader.exec_module(mod)
mg = sys.modules["fcm.migrations"]
FinanzStore = sys.modules["fcm.store"].FinanzStore

OLD = {"categories": {"c1": {"name": "Miete", "direction": "expense"}}, "items": {}, "settings": {"language": "de"}}


def _rename_direction(data):
    """Beispiel: Feld 'direction' heißt künftig 'kind'."""
    for c in data.get("categories", {}).values():
        c["kind"] = c.pop("direction")
    return data


def _fail(data):
    raise RuntimeError("kaputt")


class Logic(unittest.TestCase):
    def test_version_of(self):
        self.assertEqual(mg.version_of({}), 1)
        self.assertEqual(mg.version_of({"schema_version": 3}), 3)
        for bad in (0, -1, "2", None, True, 1.5):
            self.assertEqual(mg.version_of({"schema_version": bad}), 1, bad)

    def test_current_version_is_one_and_old_data_is_lifted(self):
        self.assertEqual(mg.SCHEMA_VERSION, 1)
        new, start = mg.migrate(OLD)
        self.assertEqual(start, 1)
        self.assertEqual(new["schema_version"], 1)
        self.assertEqual(new["categories"], OLD["categories"])
        self.assertNotIn("schema_version", OLD)  # Original unverändert

    def test_no_backup_needed_without_steps(self):
        self.assertFalse(mg.needs_migration(OLD))
        self.assertTrue(mg.needs_migration(OLD, target=2))

    def test_example_migration_runs(self):
        original = copy.deepcopy(OLD)
        new, start = mg.migrate(OLD, {1: _rename_direction}, target=2)
        self.assertEqual(start, 1)
        self.assertEqual(new["schema_version"], 2)
        self.assertEqual(new["categories"]["c1"], {"name": "Miete", "kind": "expense"})
        self.assertEqual(OLD, original)

    def test_steps_run_in_order(self):
        order = []

        def step(n):
            def f(d):
                order.append(n)
                return d

            return f

        steps = {1: step(1), 2: step(2), 3: step(3)}
        new, _ = mg.migrate({"schema_version": 1}, steps, target=4)
        self.assertEqual(order, [1, 2, 3])
        self.assertEqual(new["schema_version"], 4)
        order.clear()
        mg.migrate({"schema_version": 3}, steps, target=4)
        self.assertEqual(order, [3])  # nur die fehlenden Schritte

    def test_failed_step_leaves_data_unchanged(self):
        def broken(d):
            d["categories"].clear()  # verändert die Arbeitskopie, bevor der Fehler kommt
            raise ValueError("kaputt")

        original = copy.deepcopy(OLD)
        with self.assertRaises(mg.MigrationError) as ctx:
            mg.migrate(OLD, {1: broken}, target=2)
        self.assertEqual(ctx.exception.step, 1)
        self.assertEqual(OLD, original)

    def test_missing_step_and_bad_result(self):
        with self.assertRaises(mg.MigrationError):
            mg.migrate(OLD, {}, target=2)
        with self.assertRaises(mg.MigrationError):
            mg.migrate(OLD, {1: lambda d: None}, target=2)

    def test_too_new_is_rejected(self):
        data = {"schema_version": 5, "categories": {}}
        with self.assertRaises(mg.SchemaTooNew) as ctx:
            mg.migrate(data)
        self.assertEqual((ctx.exception.found, ctx.exception.known), (5, 1))
        self.assertEqual(data, {"schema_version": 5, "categories": {}})


class FakeHass:
    async def async_add_executor_job(self, func, *args):
        return func(*args)


class FakeStorage:
    """Ersatz für homeassistant.helpers.storage.Store: liest eine echte Datei, merkt sich Speichervorgänge."""

    def __init__(self, path: pathlib.Path):
        self.path = str(path)
        self.saved = []

    async def async_load(self):
        p = pathlib.Path(self.path)
        return json.loads(p.read_text(encoding="utf-8"))["data"] if p.exists() else None

    def async_delay_save(self, data_func, delay):
        self.saved.append(data_func())


def _store_for(path: pathlib.Path) -> FinanzStore:
    s = FinanzStore(FakeHass())
    s._store = FakeStorage(path)
    return s


def _write(path: pathlib.Path, data: dict) -> str:
    text = json.dumps({"version": 1, "key": "finanzcheck.data", "data": data})
    path.write_text(text, encoding="utf-8")
    return text


class WithStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "finanzcheck.data"
        self._target = mg.SCHEMA_VERSION
        self._steps = dict(mg.MIGRATIONS)

    def tearDown(self):
        mg.SCHEMA_VERSION = self._target
        mg.MIGRATIONS.clear()
        mg.MIGRATIONS.update(self._steps)
        self.tmp.cleanup()

    def test_old_data_loads_and_is_saved_with_version(self):
        _write(self.path, OLD)
        s = _store_for(self.path)
        asyncio.run(s.async_load())
        self.assertIsNone(s.blocked)
        self.assertEqual(s.categories, OLD["categories"])
        s._save()
        self.assertEqual(s._store.saved[-1]["schema_version"], 1)
        self.assertEqual(s.export_dict()["schema_version"], 1)

    def test_empty_install_gets_version(self):
        s = _store_for(self.path)
        asyncio.run(s.async_load())
        self.assertIsNone(s.blocked)
        self.assertEqual(s.export_dict()["schema_version"], 1)

    def test_too_new_blocks_load_and_save_and_file_stays(self):
        text = _write(self.path, {**OLD, "schema_version": 9})
        s = _store_for(self.path)
        asyncio.run(s.async_load())
        self.assertIn("Schemaversion 9", s.blocked)
        self.assertEqual(s.categories, {})
        s._save()
        self.assertEqual(s._store.saved, [])  # nichts geschrieben
        self.assertEqual(self.path.read_text(encoding="utf-8"), text)  # Datei unverändert
        self.assertEqual(list(pathlib.Path(self.tmp.name).iterdir()), [self.path])  # keine Sicherung angelegt

    def test_backup_is_made_before_migration(self):
        text = _write(self.path, OLD)
        mg.SCHEMA_VERSION = 2
        mg.MIGRATIONS[1] = _rename_direction
        s = _store_for(self.path)
        asyncio.run(s.async_load())
        self.assertIsNone(s.blocked)
        self.assertEqual(s.categories["c1"], {"name": "Miete", "kind": "expense"})
        backup = pathlib.Path(f"{self.path}.bak_schema1")
        self.assertTrue(backup.exists())
        self.assertEqual(backup.read_text(encoding="utf-8"), text)
        self.assertEqual(self.path.read_text(encoding="utf-8"), text)  # Hauptdatei wird erst beim Speichern ersetzt

    def test_failed_migration_blocks_and_keeps_file(self):
        text = _write(self.path, OLD)
        mg.SCHEMA_VERSION = 2
        mg.MIGRATIONS[1] = _fail
        s = _store_for(self.path)
        asyncio.run(s.async_load())
        self.assertIn("fehlgeschlagen", s.blocked)
        s._save()
        self.assertEqual(s._store.saved, [])
        self.assertEqual(self.path.read_text(encoding="utf-8"), text)
        self.assertTrue(pathlib.Path(f"{self.path}.bak_schema1").exists())


class Wiring(unittest.TestCase):
    def test_setup_stops_when_blocked(self):
        src = (base / "__init__.py").read_text(encoding="utf-8")
        load = src.index("await store.async_load()")
        self.assertIn("if store.blocked:", src[load : load + 200])
        self.assertIn("ConfigEntryError", src[load : load + 200])

    def test_export_carries_schema_version(self):
        spec = importlib.util.spec_from_file_location("fcm_export", base / "dataexport.py")
        dx = importlib.util.module_from_spec(spec)
        sys.modules["fcm_export"] = dx
        spec.loader.exec_module(dx)
        data = {"schema_version": 1, "categories": {}}
        with zipfile.ZipFile(io.BytesIO(dx.build_zip(data, "2026-12-03T10:00:00", "0.16.0"))) as zf:
            doc = json.loads(zf.read("finanzcheck.json"))
        self.assertEqual(doc["schema_version"], 1)
        self.assertEqual(doc["data"]["schema_version"], 1)


if __name__ == "__main__":
    unittest.main()
