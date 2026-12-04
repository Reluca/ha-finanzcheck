"""Test des Datenexports (Aufgabe T-016).

Start: python -X utf8 -I tests/test_export.py
Prüft mit erfundenen Daten: Inhalt des ZIP, vollständiger JSON-Export (Rundlauf), CSV je Tabelle (Semikolon, BOM, Anführungszeichen,
Zeilenumbrüche, verschachtelte Werte), Aufteilung von Ist-Beträgen/Kursen/Kontoständen und dass jede Sammlung des Speichers erfasst ist.
"""

import csv
import importlib.util
import io
import json
import pathlib
import re
import sys
import unittest
import zipfile

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
spec = importlib.util.spec_from_file_location("fc_export", base / "dataexport.py")
dx = importlib.util.module_from_spec(spec)
sys.modules["fc_export"] = dx
spec.loader.exec_module(dx)

DATA = {
    "categories": {"c1": {"name": "Lebensmittel", "direction": "expense", "icon": "mdi:cart"}},
    "items": {"i1": {"name": "Miete", "category": "c1", "amount": 650.0, "months": [1, 2, 3], "automatic": True}},
    "actuals": {"i1|2026-10": 650.0, "i1|2026-11": 655.5},
    "positions": {"p1": {"name": "Welt-ETF", "isin": "IE0000000001", "depot": "d1", "archived": False}},
    "prices": {"p1": {"2026-11-27": 100.5, "2026-11-28": 101.25}},
    "price_live": {"p1": {"day": "2026-11-28", "time": "12:00"}},
    "transactions": {"t1": {"position": "p1", "date": "2026-11-01", "side": "buy", "units": 2.5, "price": 99.0}},
    "plans": {},
    "depots": {"d1": {"name": "Depot A", "owners": ["Anna", "Ben"]}},
    "settings": {"language": "de", "online_prices": False, "csv_profiles": [{"header": ["a", "b"], "fields": {"date": 0}}]},
    "bookings": {
        "b1": {"date": "2026-11-20", "amount": -123.56, "description": 'Einkauf "Edeka"; Obst\nund Gemüse', "category": "c1", "source": "manual"},
        "b2": {"date": "2026-11-21", "amount": 2500.0, "description": "Gehalt", "iban": "DE00 0000 0000 0000 0000 00"},
    },
    "rules": {"r1": {"pattern": "edeka|rewe", "category": "c1", "fallback": True}},
    "accounts": {"a1": {"name": "Giro", "kind": "Girokonto"}},
    "balances": {"a1": {"2026-11-30": 1234.5}},
}


def _open(zbytes):
    return zipfile.ZipFile(io.BytesIO(zbytes))


def _csv_rows(zf, name):
    raw = zf.read(f"csv/{name}.csv")
    assert raw.startswith(b"\xef\xbb\xbf"), "BOM fehlt"
    return list(csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), delimiter=";"))


class Export(unittest.TestCase):
    def setUp(self):
        self.zf = _open(dx.build_zip(DATA, "2026-12-02T10:00:00+01:00", "0.16.0"))

    def test_files(self):
        names = set(self.zf.namelist())
        self.assertIn("finanzcheck.json", names)
        self.assertIn("LIESMICH.txt", names)
        for table in (*dx.OBJECT_TABLES, "actuals", "prices", "balances"):
            self.assertIn(f"csv/{table}.csv", names)

    def test_json_roundtrip_is_complete(self):
        doc = json.loads(self.zf.read("finanzcheck.json"))
        self.assertEqual(doc["format"], dx.FORMAT)
        self.assertEqual(doc["version"], dx.FORMAT_VERSION)
        self.assertEqual(doc["app_version"], "0.16.0")
        self.assertEqual(doc["data"], DATA)

    def test_every_store_collection_is_covered(self):
        """Eine neue Sammlung im Speicher darf nicht unbemerkt im Export fehlen."""
        src = (base / "store.py").read_text(encoding="utf-8")
        block = src[src.index("def _as_dict"):]
        keys = set(re.findall(r'"(\w+)": self\.', block[: block.index("}")]))
        covered = set(dx.OBJECT_TABLES) | {"actuals", "prices", "balances", "settings", "price_live"}
        self.assertEqual(keys - covered, set(), "Sammlung nicht im Export")

    def test_object_table_with_special_characters(self):
        rows = _csv_rows(self.zf, "bookings")
        header = rows[0]
        self.assertEqual(header[0], "id")
        b1 = dict(zip(header, rows[1]))
        self.assertEqual(rows[1][0], "b1")
        self.assertEqual(b1["description"], 'Einkauf "Edeka"; Obst\nund Gemüse')
        self.assertEqual(b1["amount"], "-123.56")
        b2 = dict(zip(header, rows[2]))
        self.assertEqual(b2["iban"], "DE00 0000 0000 0000 0000 00")
        self.assertEqual(b2["category"], "")  # fehlendes Feld bleibt leer

    def test_nested_and_bool_values(self):
        items = dict(zip(*(_csv_rows(self.zf, "items")[i] for i in (0, 1))))
        self.assertEqual(json.loads(items["months"]), [1, 2, 3])
        self.assertEqual(items["automatic"], "true")
        pos = dict(zip(*(_csv_rows(self.zf, "positions")[i] for i in (0, 1))))
        self.assertEqual(pos["archived"], "false")
        depot = dict(zip(*(_csv_rows(self.zf, "depots")[i] for i in (0, 1))))
        self.assertEqual(json.loads(depot["owners"]), ["Anna", "Ben"])

    def test_actuals_prices_balances_are_split(self):
        self.assertEqual(_csv_rows(self.zf, "actuals"), [["item", "month", "amount"], ["i1", "2026-10", "650.0"], ["i1", "2026-11", "655.5"]])
        self.assertEqual(
            _csv_rows(self.zf, "prices"),
            [["position", "date", "price"], ["p1", "2026-11-27", "100.5"], ["p1", "2026-11-28", "101.25"]],
        )
        self.assertEqual(_csv_rows(self.zf, "balances"), [["account", "date", "balance"], ["a1", "2026-11-30", "1234.5"]])

    def test_empty_store_gives_valid_export(self):
        zf = _open(dx.build_zip({}, "2026-12-02T10:00:00+01:00", "0.16.0"))
        self.assertEqual(json.loads(zf.read("finanzcheck.json"))["data"], {})
        self.assertEqual(_csv_rows(zf, "bookings"), [["id"]])
        self.assertEqual(_csv_rows(zf, "prices"), [["position", "date", "price"]])

    def test_file_name(self):
        self.assertEqual(dx.file_name("2026-12-02"), "finanzcheck_export_2026-12-02.zip")

    def test_readme_does_not_contain_data(self):
        text = self.zf.read("LIESMICH.txt").decode("utf-8")
        self.assertIn("NICHT verschlüsselt", text)
        self.assertNotIn("Edeka", text)


if __name__ == "__main__":
    unittest.main()
