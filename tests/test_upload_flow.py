"""Test des Upload-Endpunkts (CSV und PDF-Weiche) mit Attrappen für Home Assistant und aiohttp.

Start: python -X utf8 -I tests/test_upload_flow.py
Prüft den Server-Teil von panel.py (UploadView.post) ohne echtes Home Assistant: Vorschau schreibt nichts, Import schreibt die
Datei und merkt das Profil, gemischte Auswahl, Zugriffsrechte, ungültige Zuordnung.
"""

import asyncio
import importlib.util
import json
import pathlib
import sys
import tempfile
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
        if name.split(".")[0] in ("homeassistant", "voluptuous", "aiohttp"):
            return importlib.util.spec_from_loader(name, self)
        return None

    def create_module(self, spec):
        m = _Stub(spec.name)
        m.__path__ = []
        return m

    def exec_module(self, module):
        pass


sys.meta_path.insert(0, _Finder())
http_mod = importlib.import_module("homeassistant.helpers.http")
http_mod.HomeAssistantView = type("HomeAssistantView", (), {"json": lambda self, data, status=200: (data, int(status))})
http_mod.KEY_HASS = "hass"
importlib.import_module("homeassistant.exceptions").Unauthorized = type("Unauthorized", (Exception,), {})
importlib.import_module("homeassistant.exceptions").HomeAssistantError = type("HomeAssistantError", (Exception,), {})
core = importlib.import_module("homeassistant.core")
core.HomeAssistant = object

pkg = types.ModuleType("fcu")
pkg.__path__ = [str(base)]
sys.modules["fcu"] = pkg
for name in ("const", "rhythm", "bankstatement", "csvimport", "bookings", "dataexport", "depotpdf", "paneldata", "panel"):
    spec = importlib.util.spec_from_file_location(f"fcu.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fcu.{name}"] = mod
    spec.loader.exec_module(mod)
panel = sys.modules["fcu.panel"]

CSV = ("Buchungstag;Betrag;Verwendungszweck;Name\n02.01.2026;-13,70;Einkauf;Laden\n15.01.2026;3.000,00;Gehalt;Firma\n").encode("utf-8")
PDF = b"%PDF-1.7 fake"


class FakePart:
    def __init__(self, name, filename=None, data=b""):
        self.name, self.filename, self._data = name, filename, data

    async def read(self, decode=False):
        return self._data

    async def text(self):
        return self._data.decode("utf-8")


class FakeReader:
    def __init__(self, parts):
        self._parts = list(parts)

    async def next(self):
        return self._parts.pop(0) if self._parts else None


class FakeRequest:
    def __init__(self, hass, user, parts):
        self.app = {"hass": hass}
        self._user, self._parts = user, parts

    def get(self, key):
        return self._user if key == "hass_user" else None

    async def multipart(self):
        return FakeReader(self._parts)


class FakeStore:
    def __init__(self):
        self.csv_profiles, self.saved, self.last_statement = [], [], None

    def save_csv_profile(self, header, fields, options, columns=None, name=None, today=None):
        self.saved.append((header, fields, options))
        self.csv_profiles = [{"header": header, "fields": fields, "options": options}]


class FakeHass:
    def __init__(self, tmp, options=None):
        self.tmp = tmp
        store = FakeStore()
        self.store = store
        entry = types.SimpleNamespace(options=options or {}, runtime_data=types.SimpleNamespace(store=store))
        self.config_entries = types.SimpleNamespace(async_entries=lambda domain: [entry])
        self.config = types.SimpleNamespace(path=lambda *p: str(pathlib.Path(tmp, *p)))

    async def async_add_executor_job(self, fn, *args):
        return fn(*args)


ADMIN = types.SimpleNamespace(is_admin=True, id="adm")
OTHER = types.SimpleNamespace(is_admin=False, id="other")


def post(hass, user, parts):
    return asyncio.run(panel.UploadView().post(FakeRequest(hass, user, parts)))


def file_part(name, data):
    return FakePart("file", name, data)


class UploadFlow(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = self._tmp.name
        self.hass = FakeHass(self.tmp)
        self.path = pathlib.Path(self.tmp, "finanzcheck_import", "bookings.json")

    def tearDown(self):
        self._tmp.cleanup()

    def test_vorschau_schreibt_nichts(self):
        data, status = post(self.hass, ADMIN, [file_part("a.csv", CSV), FakePart("preview", data=b"1")])
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"] and data["preview"] and not data["written"])
        self.assertFalse(self.path.exists())
        self.assertEqual(data["analysis"]["count"], 2)
        self.assertEqual(data["analysis"]["fields"]["amount"], 1)
        self.assertIn("amount", data["field_labels"])
        self.assertEqual(self.hass.store.saved, [])

    def test_import_schreibt_datei_und_merkt_profil(self):
        mapping = json.dumps({"fields": {"date": 0, "amount": 1, "purpose": 2, "counterparty": 3}, "options": {"invert": False}}).encode()
        data, status = post(self.hass, ADMIN, [file_part("a.csv", CSV), FakePart("mapping", data=mapping)])
        self.assertEqual((status, data["ok"], data["written"]), (200, True, True))
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual([b["amount"] for b in payload["bookings"]], [-13.7, 3000.0])
        self.assertEqual(payload["statements"][0]["saldo_ok"], None)
        self.assertEqual(len(self.hass.store.saved), 1)

    def test_ungueltige_zuordnung_und_probleme(self):
        data, status = post(self.hass, ADMIN, [file_part("a.csv", CSV), FakePart("mapping", data=b"{kaputt")])
        self.assertEqual(status, 400)
        data, status = post(self.hass, ADMIN, [file_part("a.csv", CSV), FakePart("mapping", data=b'{"fields": {"date": 0}}')])
        self.assertEqual((status, data["ok"]), (422, False))
        self.assertFalse(self.path.exists())
        self.assertTrue(any("Betrag" in p for p in data["problems"]))

    def test_gemischt_und_leer(self):
        data, status = post(self.hass, ADMIN, [file_part("a.csv", CSV), file_part("b.pdf", PDF)])
        self.assertEqual(status, 400)
        self.assertIn("entweder", data["error"])
        data, status = post(self.hass, ADMIN, [])
        self.assertEqual(status, 400)

    def test_zugriff(self):
        data, status = post(self.hass, OTHER, [file_part("a.csv", CSV)])
        self.assertEqual(status, 403)
        allowed = FakeHass(self.tmp, {"allowed_users": ["other"]})
        data, status = post(allowed, OTHER, [file_part("a.csv", CSV), FakePart("preview", data=b"1")])
        self.assertEqual(status, 200)

    def test_zu_gross(self):
        big = b"a;b\n" + b"x" * (10 * 1024 * 1024 + 1)
        data, status = post(self.hass, ADMIN, [file_part("big.csv", big)])
        self.assertEqual(status, 400)

    def test_ergaenzt_vorhandene_importdatei(self):
        post(self.hass, ADMIN, [file_part("a.csv", CSV)])
        csv2 = CSV.replace(b"02.01.2026", b"03.01.2026")
        post(self.hass, ADMIN, [file_part("b.csv", csv2)])
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(len(payload["bookings"]), 3)  # die Gehaltszeile ist identisch und wird nicht doppelt
        self.assertEqual(len(payload["statements"]), 2)


MT940 = (":20:STARTUMS\n:25:12030000/0000202051\n:28C:0\n:60F:C261201EUR1000,00\n:61:2612011201DR10,00NDDTKREF+\n"
         ":86:105?00Lastschrift?20Strom Dezember?32Stadtwerke\n:62F:C261201EUR990,00\n-\n").encode("utf-8")


class AbgebrochenerUpload(unittest.TestCase):
    """T-114: Ein neuer Upload ersetzt die wartende Importdatei; Schließen des Importfensters verwirft sie (DELETE)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = self._tmp.name
        self.hass = FakeHass(self.tmp)
        self.path = pathlib.Path(self.tmp, "finanzcheck_import", "bookings.json")
        self.csv_a = CSV
        self.csv_b = CSV.replace(b"Laden", b"Anderer Laden").replace(b"13,70", b"99,90").replace(b"3.000,00", b"10,00").replace(b"Gehalt", b"Zinsen")

    def tearDown(self):
        self._tmp.cleanup()

    def texts(self):
        return sorted(b["amount"] for b in json.loads(self.path.read_text(encoding="utf-8"))["bookings"])

    def delete(self, user=ADMIN):
        return asyncio.run(panel.UploadView().delete(FakeRequest(self.hass, user, [])))

    def test_neuer_upload_ersetzt_csv(self):
        post(self.hass, ADMIN, [file_part("a.csv", self.csv_a)])
        self.assertEqual(self.texts(), [-13.7, 3000.0])
        post(self.hass, ADMIN, [file_part("b.csv", self.csv_b), FakePart("replace", data=b"1")])
        self.assertEqual(self.texts(), [-99.9, 10.0])  # nur B, nichts von A

    def test_neuer_upload_ersetzt_camt_mt940_und_csv_gegenseitig(self):
        post(self.hass, ADMIN, [file_part("a.sta", MT940), FakePart("replace", data=b"1")])
        self.assertEqual(self.texts(), [-10.0])
        post(self.hass, ADMIN, [file_part("b.csv", self.csv_b), FakePart("replace", data=b"1")])
        self.assertEqual(self.texts(), [-99.9, 10.0])
        post(self.hass, ADMIN, [file_part("a.sta", MT940), FakePart("replace", data=b"1")])
        self.assertEqual(self.texts(), [-10.0])

    def test_mehrere_dateien_in_einem_upload_bleiben(self):
        post(self.hass, ADMIN, [file_part("a.csv", self.csv_a), file_part("b.csv", self.csv_b), FakePart("replace", data=b"1")])
        self.assertEqual(len(json.loads(self.path.read_text(encoding="utf-8"))["statements"]), 2)
        self.assertEqual(self.texts(), [-99.9, -13.7, 10.0, 3000.0])

    def test_abgelehnter_neuer_upload_verwirft_den_alten(self):
        post(self.hass, ADMIN, [file_part("a.csv", self.csv_a)])
        self.assertTrue(self.path.exists())
        data, status = post(self.hass, ADMIN, [file_part("x.csv", b"Spalte\nnichts"), FakePart("mapping", data=b'{"fields": {"date": 0}}'), FakePart("replace", data=b"1")])
        self.assertEqual(status, 422)
        self.assertFalse(self.path.exists())

    def test_vorschau_mit_replace_ersetzt_nichts_vom_neuen(self):
        post(self.hass, ADMIN, [file_part("a.csv", self.csv_a)])
        data, status = post(self.hass, ADMIN, [file_part("b.csv", self.csv_b), FakePart("preview", data=b"1"), FakePart("replace", data=b"1")])
        self.assertEqual(status, 200)
        self.assertFalse(self.path.exists())  # die wartende Datei des abgebrochenen Vorgangs ist weg, die Vorschau schreibt nichts

    def test_ohne_replace_bleibt_ergaenzen_fuer_skripte(self):
        post(self.hass, ADMIN, [file_part("a.csv", self.csv_a)])
        post(self.hass, ADMIN, [file_part("b.csv", self.csv_b)])
        self.assertEqual(self.texts(), [-99.9, -13.7, 10.0, 3000.0])

    def test_schliessen_verwirft_wartende_datei(self):
        post(self.hass, ADMIN, [file_part("a.csv", self.csv_a), FakePart("replace", data=b"1")])
        self.assertTrue(self.path.exists())
        data, status = self.delete()
        self.assertEqual((status, data["ok"], data["removed"]), (200, True, True))
        self.assertFalse(self.path.exists())
        data, status = self.delete()  # nochmal: nichts da, kein Fehler
        self.assertEqual((status, data["removed"]), (200, False))
        post(self.hass, ADMIN, [file_part("b.csv", self.csv_b), FakePart("replace", data=b"1")])
        self.assertEqual(self.texts(), [-99.9, 10.0])

    def test_loeschen_nur_fuer_berechtigte(self):
        post(self.hass, ADMIN, [file_part("a.csv", self.csv_a)])
        data, status = self.delete(OTHER)
        self.assertEqual(status, 403)
        self.assertTrue(self.path.exists())


class DepotUploadFlow(unittest.TestCase):
    """T-136: POST/DELETE /api/finanzcheck/depot_upload (Wertpapierabrechnungen; PDF-Lesen durch Attrappe ersetzt, erfundene Texte)."""

    GOOD = (
        "UnionDepot: 11112222\nAbrechnung Nr. 1\nUnterdepot-Nr.:   1111222201\nFonds:   Beispiel Welt Fonds   ISIN: DE0005140008\n"
        "Buchungs-/   Umsatzart   Betrag/EUR   Ausgabe-   Preis/EUR   Anteile\nPreisdatum   aufschlag %\nVortrag   0,000\n"
        "12.03.2026\n11.03.2026   Anlage   500,00   50,00   10,000\nBestand   am 12.03.2026   10,000\nSteuerübersicht per 12.03.2026\n"
    )
    BAD = "Quartalsauszug\nDepotübersicht zum 01.01.2026\n"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.hass = FakeHass(self._tmp.name)
        self.path = pathlib.Path(self._tmp.name, "finanzcheck_import", "depot_statements.json")
        self._keep = (panel.depotpdf.pdf_text, panel._ensure_pypdf)
        panel.depotpdf.pdf_text = lambda data: data.decode("utf-8", "replace").split("\n", 1)[-1]  # Attrappe: Text steht hinter der ersten Zeile

        async def ok(hass):
            return None

        panel._ensure_pypdf = ok

    def tearDown(self):
        panel.depotpdf.pdf_text, panel._ensure_pypdf = self._keep
        self._tmp.cleanup()

    def pdf(self, text):
        return b"%PDF-1.7\n" + text.encode("utf-8")

    def post(self, user, parts):
        return asyncio.run(panel.DepotUploadView().post(FakeRequest(self.hass, user, parts)))

    def delete(self, user=ADMIN):
        return asyncio.run(panel.DepotUploadView().delete(FakeRequest(self.hass, user, [])))

    def test_upload_schreibt_datei_und_meldet_unlesbares(self):
        data, status = self.post(ADMIN, [file_part("a.pdf", self.pdf(self.GOOD)), file_part("q.pdf", self.pdf(self.BAD)), file_part("a (1).pdf", self.pdf(self.GOOD))])
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"] and data["written"])
        self.assertEqual([d["datei"] for d in data["documents"]], ["a.pdf"])
        self.assertEqual(data["skipped"][0]["datei"], "q.pdf")
        self.assertEqual(data["doppelt"][0]["datei"], "a (1).pdf")
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(len(payload["documents"]), 1)
        self.assertEqual(payload["documents"][0]["rows"][0]["units"], 10.0)

    def test_nichts_lesbar_schreibt_nichts_und_ersetzt_wartende_datei(self):
        self.post(ADMIN, [file_part("a.pdf", self.pdf(self.GOOD))])
        self.assertTrue(self.path.exists())
        data, status = self.post(ADMIN, [file_part("q.pdf", self.pdf(self.BAD))])
        self.assertEqual(status, 422)
        self.assertFalse(data["ok"])
        self.assertFalse(self.path.exists())  # der neue Upload hat die wartende Datei ersetzt, nichts Altes bleibt liegen

    def test_nur_pdf_und_berechtigung(self):
        data, status = self.post(ADMIN, [file_part("a.csv", CSV)])
        self.assertEqual(status, 400)
        data, status = self.post(OTHER, [file_part("a.pdf", self.pdf(self.GOOD))])
        self.assertEqual(status, 403)
        self.assertFalse(self.path.exists())

    def test_schliessen_verwirft_wartende_datei(self):
        self.post(ADMIN, [file_part("a.pdf", self.pdf(self.GOOD))])
        data, status = self.delete()
        self.assertEqual((status, data["ok"], data["removed"]), (200, True, True))
        self.assertFalse(self.path.exists())
        self.assertEqual(self.delete(OTHER)[1], 403)


class ExportDownload(unittest.TestCase):
    """GET /api/finanzcheck/export: nur freigegebene Benutzer, liefert das ZIP mit Dateinamen."""

    def setUp(self):
        import datetime as dtm
        import io
        import zipfile

        self._zipfile, self._io = zipfile, io
        self._tmp = tempfile.TemporaryDirectory()
        self.hass = FakeHass(self._tmp.name)
        self.hass.store.export_dict = lambda: {"bookings": {"b1": {"amount": -1.5}}}
        self._keep = panel.dt_util
        panel.dt_util = types.SimpleNamespace(now=lambda: dtm.datetime(2026, 12, 2, 10, 0, 0))
        web = importlib.import_module("aiohttp").web
        web.Response = lambda **kw: kw
        self.get = lambda user: asyncio.run(panel.ExportView().get(FakeRequest(self.hass, user, [])))

    def tearDown(self):
        panel.dt_util = self._keep
        self._tmp.cleanup()

    def test_not_allowed_user_gets_403(self):
        body, status = self.get(OTHER)
        self.assertEqual(status, 403)
        self.assertFalse(body["ok"])

    def test_admin_gets_zip(self):
        res = self.get(ADMIN)
        self.assertEqual(res["content_type"], "application/zip")
        self.assertIn('filename="finanzcheck_export_2026-12-02.zip"', res["headers"]["Content-Disposition"])
        self.assertEqual(res["headers"]["Cache-Control"], "no-store")
        zf = self._zipfile.ZipFile(self._io.BytesIO(res["body"]))
        self.assertIn("finanzcheck.json", zf.namelist())
        self.assertEqual(json.loads(zf.read("finanzcheck.json"))["data"], {"bookings": {"b1": {"amount": -1.5}}})


if __name__ == "__main__":
    unittest.main()
