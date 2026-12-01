"""Tests für Kursparser und Konten. Start: python -I tests/test_prices_accounts.py"""

import importlib.util
import pathlib
import unittest
from datetime import datetime, timezone

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"


def load(name):
    spec = importlib.util.spec_from_file_location(name, base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pr = load("prices")
ac = load("accounts")


def ts(y, m, d, h=0):
    return datetime(y, m, d, h, tzinfo=timezone.utc).timestamp()


class PriceTests(unittest.TestCase):
    def chart(self, stamps, closes, end=None, currency="EUR"):
        meta = {"currency": currency, "gmtoffset": 3600}
        if end is not None:
            meta["currentTradingPeriod"] = {"regular": {"end": end}}
        return {"chart": {"result": [{"meta": meta, "timestamp": stamps,
                                      "indicators": {"quote": [{"close": closes}]}}]}}

    def test_parse_basic_and_none_skipped(self):
        data = self.chart([ts(2026, 11, 26, 8), ts(2026, 11, 27, 8), ts(2026, 11, 28, 8)], [10.0, None, 12.34567])
        out, cur = pr.parse_chart(data)
        self.assertEqual(out, {"2026-11-26": 10.0, "2026-11-28": 12.3457})
        self.assertEqual(cur, "EUR")

    def test_running_day_dropped(self):
        now = ts(2026, 11, 27, 10)
        end = ts(2026, 11, 27, 16, )
        data = self.chart([ts(2026, 11, 26, 8), ts(2026, 11, 27, 9)], [10.0, 11.0], end=end)
        out, _ = pr.parse_chart(data, now_ts=now)
        self.assertEqual(out, {"2026-11-26": 10.0})

    def test_closed_day_kept(self):
        now = ts(2026, 11, 27, 20)
        end = ts(2026, 11, 27, 16)
        data = self.chart([ts(2026, 11, 27, 9)], [11.0], end=end)
        out, _ = pr.parse_chart(data, now_ts=now)
        self.assertEqual(out, {"2026-11-27": 11.0})

    def test_live_day_kept_with_time(self):
        now = ts(2026, 11, 27, 10)
        end = ts(2026, 11, 27, 16)
        data = self.chart([ts(2026, 11, 26, 8), ts(2026, 11, 27, 9)], [10.0, 11.0], end=end)
        data["chart"]["result"][0]["meta"]["regularMarketTime"] = ts(2026, 11, 27, 9) + 45 * 60
        out, cur, live = pr.parse_chart_live(data, now_ts=now)
        self.assertEqual(out, {"2026-11-26": 10.0, "2026-11-27": 11.0})
        self.assertEqual(live, {"day": "2026-11-27", "time": "10:45"})  # 09:45 UTC + 1 h Börsenzeit

    def test_live_none_after_close_or_without_today(self):
        end = ts(2026, 11, 27, 16)
        data = self.chart([ts(2026, 11, 27, 9)], [11.0], end=end)
        self.assertIsNone(pr.parse_chart_live(data, now_ts=ts(2026, 11, 27, 20))[2])
        # Fonds: heute noch kein Kurs -> kein Zwischenstand
        data = self.chart([ts(2026, 11, 26, 8), ts(2026, 11, 27, 8)], [10.0, None], end=end)
        out, _, live = pr.parse_chart_live(data, now_ts=ts(2026, 11, 27, 10))
        self.assertEqual(out, {"2026-11-26": 10.0})
        self.assertIsNone(live)

    def test_error_raises(self):
        with self.assertRaises(pr.ProviderError):
            pr.parse_chart({"chart": {"result": None, "error": {"description": "Not Found"}}})

    def test_pick_symbol_prefers_xetra(self):
        s = {"quotes": [{"symbol": "X.SG", "exchDisp": "Stuttgart", "quoteType": "EQUITY"},
                        {"symbol": "ENR.DE", "exchDisp": "XETRA", "quoteType": "EQUITY"}]}
        self.assertEqual(pr.pick_symbol(s), "ENR.DE")
        self.assertIsNone(pr.pick_symbol({"quotes": []}))
        self.assertEqual(pr.pick_symbol({"quotes": [{"symbol": "U1IH.F", "exchDisp": "Frankfurt"}]}), "U1IH.F")


class CandidateTests(unittest.TestCase):
    def test_rank_symbols_order(self):
        s = {"quotes": [{"symbol": "A.SG", "exchDisp": "Stuttgart", "quoteType": "ETF"},
                        {"symbol": "A.L", "exchDisp": "London", "quoteType": "ETF"},
                        {"symbol": "A.DE", "exchDisp": "XETRA", "quoteType": "ETF"}]}
        self.assertEqual(pr.rank_symbols(s), ["A.DE", "A.SG", "A.L"])

    def test_figi_candidates(self):
        item = {"data": [{"ticker": "EXAG", "exchCode": "GF"}, {"ticker": "EXAG", "exchCode": "GR"},
                         {"ticker": "EXAG", "exchCode": "US"}, {"ticker": "EXAG", "exchCode": "GS"},
                         {"ticker": "UN IM", "exchCode": "GY"}]}
        self.assertEqual(pr.figi_candidates(item), ["UN-IM.DE", "EXAG.DE", "EXAG.F", "EXAG.SG"])
        self.assertEqual(pr.figi_candidates({"warning": "No identifier found."}), [])


class AccountTests(unittest.TestCase):
    def test_mask(self):
        self.assertEqual(ac.mask("DE12 3456 7890"), "••••7890")
        self.assertIsNone(ac.mask(None))

    def test_summary_history_and_change(self):
        accs = {"a": {"name": "Spar", "number": "123456789"}, "b": {"name": "Alt", "archived": True}}
        bal = {"a": {"2026-01-01": 1000.0, "2026-06-01": 1200.0, "2026-11-01": 1500.0}, "b": {"2026-01-01": 5}}
        s = ac.summary(accs, bal)
        row = s["accounts"][0]
        self.assertEqual((row["balance"], row["previous"], row["change"]), (1500.0, 1200.0, 300.0))
        self.assertEqual(len(row["history"]), 3)
        self.assertEqual(row["number"], "••••6789")
        self.assertEqual(s["total"], 1500.0)

    def test_upto_and_no_balance(self):
        accs = {"a": {"name": "Spar"}, "c": {"name": "Leer"}}
        bal = {"a": {"2026-01-01": 1000.0, "2026-11-01": 1500.0}}
        s = ac.summary(accs, bal, upto="2026-06-30")
        self.assertEqual(s["accounts"][0]["balance"], 1000.0)
        self.assertIsNone(s["accounts"][1]["balance"])
        self.assertEqual(s["total"], 1000.0)


if __name__ == "__main__":
    unittest.main()
