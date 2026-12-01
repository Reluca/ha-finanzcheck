"""Tests Währung (aus Home Assistant) und Versionskonsistenz. Start: python -X utf8 -I tests/test_currency.py"""

import asyncio
import importlib.util
import json
import pathlib
import sys
import types
import unittest
from types import SimpleNamespace

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fcc")
pkg.__path__ = [str(base)]
sys.modules["fcc"] = pkg
for name in ("const", "prices"):
    spec = importlib.util.spec_from_file_location(f"fcc.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fcc.{name}"] = mod
    spec.loader.exec_module(mod)
const, prices = sys.modules["fcc.const"], sys.modules["fcc.prices"]


class CurrencyTest(unittest.TestCase):
    def test_currency_from_home_assistant(self):
        self.assertEqual(const.currency(SimpleNamespace(config=SimpleNamespace(currency="chf"))), "CHF")
        self.assertEqual(const.currency(SimpleNamespace(config=SimpleNamespace(currency="EUR"))), "EUR")

    def test_currency_default(self):
        self.assertEqual(const.currency(SimpleNamespace(config=SimpleNamespace(currency=None))), "EUR")
        self.assertEqual(const.currency(SimpleNamespace(config=SimpleNamespace())), "EUR")
        self.assertEqual(const.currency(SimpleNamespace()), "EUR")

    def test_price_provider_filters_by_currency(self):
        class Fake(prices.YahooProvider):
            def __init__(self, cur):
                super().__init__(None)
                self.cur = cur

            async def async_history(self, symbol, range_):
                return {"2026-11-27": 10.0}, self.cur, None

        run = asyncio.run
        self.assertIsNotNone(run(Fake("EUR")._try("X.DE", "1mo")))  # Standard EUR
        self.assertIsNone(run(Fake("USD")._try("X", "1mo")))
        self.assertIsNotNone(run(Fake("USD")._try("X", "1mo", "USD")))
        self.assertIsNotNone(run(Fake("usd")._try("X", "1mo", "USD")))
        self.assertIsNone(run(Fake("EUR")._try("X", "1mo", "USD")))
        self.assertIsNone(run(Fake(None)._try("X", "1mo")))

    def test_panel_version_follows_manifest(self):
        manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(const.PANEL_VERSION, manifest["version"], "PANEL_VERSION muss die Manifest-Version sein (Browser-Cache)")


if __name__ == "__main__":
    unittest.main()
