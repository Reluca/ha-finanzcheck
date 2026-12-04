"""Tests zweite Kursquelle (Alpha Vantage, nur Parser und Ablauf mit Attrappen) und CSV-Zusammenfassung.

Start: python -X utf8 -I tests/test_altsource.py
Die Beispielantworten entsprechen dem Format der Alpha-Vantage-Dokumentation (TIME_SERIES_DAILY / SYMBOL_SEARCH, Demo-Schlüssel).
"""

import asyncio
import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fca")
pkg.__path__ = [str(base)]
sys.modules["fca"] = pkg
for name in ("csvimport", "pricecsv", "prices"):
    spec = importlib.util.spec_from_file_location(f"fca.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fca.{name}"] = mod
    spec.loader.exec_module(mod)
pr, pc = sys.modules["fca.prices"], sys.modules["fca.pricecsv"]

DAILY = {
    "Meta Data": {"2. Symbol": "SAP.DEX", "3. Last Refreshed": "2026-11-30"},
    "Time Series (Daily)": {
        "2026-11-30": {"1. open": "247.0000", "4. close": "245.2400", "5. volume": "9333208"},
        "2026-11-27": {"1. open": "245.6200", "4. close": "248.0800", "5. volume": "3021899"},
        "2026-11-25": {"1. open": "233.5100", "4. close": "243.4700", "5. volume": "5231889"},
    },
}
SEARCH = {"bestMatches": [
    {"1. symbol": "TSCO.LON", "2. name": "Tesco PLC", "8. currency": "GBX", "9. matchScore": "0.7273"},
    {"1. symbol": "TSCDF", "2. name": "Tesco plc", "8. currency": "USD", "9. matchScore": "0.7143"},
    {"1. symbol": "TCO.FRK", "2. name": "Tesco plc", "8. currency": "EUR", "9. matchScore": "0.6000"},
    {"1. symbol": "TCO.DEX", "2. name": "Tesco plc", "8. currency": "EUR", "9. matchScore": "0.8000"},
]}


class ParserTest(unittest.TestCase):
    def test_daily_drops_today(self):
        self.assertEqual(pr.parse_av_daily(DAILY, "2026-11-30"), {"2026-11-27": 248.08, "2026-11-25": 243.47})
        self.assertEqual(len(pr.parse_av_daily(DAILY)), 3)

    def test_daily_errors(self):
        with self.assertRaises(pr.ProviderError):
            pr.parse_av_daily({"Error Message": "Invalid API call."})
        with self.assertRaises(pr.RateLimited):
            pr.parse_av_daily({"Information": "Thank you for using Alpha Vantage! Our standard API rate limit is 25 requests per day."})
        with self.assertRaises(pr.RateLimited):
            pr.parse_av_daily({"Note": "Thank you for using Alpha Vantage! Please visit premium."})
        with self.assertRaises(pr.ProviderError):
            pr.parse_av_daily({})

    def test_search_filters_currency_and_sorts(self):
        self.assertEqual(pr.parse_av_search(SEARCH, "EUR"), ["TCO.DEX", "TCO.FRK"])
        self.assertEqual(pr.parse_av_search(SEARCH, "usd"), ["TSCDF"])
        self.assertEqual(pr.parse_av_search(SEARCH, "GBP"), [])  # GBX (Pence) ist nicht GBP

    def test_symbol_mapping(self):
        self.assertEqual(pr.to_av_symbol("SAP.DE"), "SAP.DEX")
        self.assertEqual(pr.to_av_symbol("EUNL.F"), "EUNL.FRK")
        self.assertEqual(pr.to_av_symbol("IBM"), "IBM")
        self.assertIsNone(pr.to_av_symbol(None))


class FlowTest(unittest.TestCase):
    def provider(self, answers):
        calls = []

        class P(pr.AlphaVantageProvider):
            async def _query(self, **params):
                calls.append(params)
                key = (params["function"], params.get("symbol") or params.get("keywords"))
                if key not in answers:
                    return {"Error Message": "Invalid API call."}
                a = answers[key]
                if isinstance(a, Exception):
                    raise a
                return a

        return P(None, "key"), calls

    def run_find(self, p, **kw):
        args = dict(isin="DE0007164600", symbol="SAP.DE", alt_symbol=None, currency="EUR", today_iso="2026-11-30")
        args.update(kw)
        return asyncio.run(p.async_find(**args))

    def test_uses_converted_yahoo_symbol(self):
        p, calls = self.provider({("TIME_SERIES_DAILY", "SAP.DEX"): DAILY})
        self.assertEqual(self.run_find(p), ("SAP.DEX", {"2026-11-27": 248.08, "2026-11-25": 243.47}))
        self.assertEqual(len(calls), 1)  # kein Suchabruf nötig (spart das kleine Tageskontingent)

    def test_remembered_alt_symbol_first(self):
        p, calls = self.provider({("TIME_SERIES_DAILY", "SAP.FRK"): DAILY})
        self.assertEqual(self.run_find(p, alt_symbol="SAP.FRK")[0], "SAP.FRK")
        self.assertEqual(calls[0]["symbol"], "SAP.FRK")

    def test_falls_back_to_isin_search_with_currency_check(self):
        p, calls = self.provider({("SYMBOL_SEARCH", "DE0007164600"): SEARCH, ("TIME_SERIES_DAILY", "TCO.DEX"): DAILY})
        res = self.run_find(p, symbol=None)
        self.assertEqual(res[0], "TCO.DEX")
        self.assertEqual([c["function"] for c in calls], ["SYMBOL_SEARCH", "TIME_SERIES_DAILY"])

    def test_nothing_found(self):
        p, _ = self.provider({})
        self.assertIsNone(self.run_find(p))

    def test_rate_limit_is_raised_not_swallowed(self):
        limit = {"Information": "Our standard API rate limit is 25 requests per day."}
        p, calls = self.provider({("TIME_SERIES_DAILY", "SAP.DEX"): limit})
        with self.assertRaises(pr.RateLimited):
            self.run_find(p)
        self.assertEqual(len(calls), 1)  # danach keine weiteren Abrufe

    def test_network_error_tries_next_candidate(self):
        p, _ = self.provider({("TIME_SERIES_DAILY", "SAP.DEX"): OSError("down"), ("SYMBOL_SEARCH", "DE0007164600"): SEARCH,
                              ("TIME_SERIES_DAILY", "TCO.DEX"): DAILY})
        self.assertEqual(self.run_find(p)[0], "TCO.DEX")


class SummaryTest(unittest.TestCase):
    def test_summary_counts_new_and_changed(self):
        res = pc.parse("Datum;Kurs\n01.11.2026;10\n02.11.2026;11\n03.11.2026;12\n")
        s = pc.summarize(res, {"2026-11-01": 10.0, "2026-11-02": 9.0})
        self.assertEqual((s["neu"], s["geaendert"], s["count"], s["first"], s["last"]), (1, 1, 3, "2026-11-01", "2026-11-03"))
        self.assertEqual(s["beispiele"], [["2026-11-01", 10.0], ["2026-11-02", 11.0], ["2026-11-03", 12.0]])


class RefreshStatus(unittest.TestCase):
    """T-033: jeder Misserfolg eines Kursabrufs wird für den Hinweis im Panel festgehalten (Quelltext-Prüfung, der Ablauf steckt in der HA-Einrichtung)."""

    def test_every_failure_branch_is_recorded(self):
        src = (base / "__init__.py").read_text(encoding="utf-8")
        body = src[src.index("async def _refresh("):src.index("async def import_plan")]
        for kind in ("limit", "none", "error"):
            self.assertIn(f'failed[pid] = "{kind}"', body)
        self.assertIn("store.price_status =", body)
        self.assertLess(body.index("online_enabled"), body.index("store.price_status ="))  # ausgeschaltet: kein Lauf, kein Status


if __name__ == "__main__":
    unittest.main()
