"""T-109: Erkennung wiederkehrender Depotbuchungen (erfundene Daten).  Start: python -X utf8 -I tests/test_t109_plans.py"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc109")
pkg.__path__ = [str(base)]
sys.modules["fc109"] = pkg
for name in ("rhythm", "depot"):
    spec = importlib.util.spec_from_file_location(f"fc109.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc109.{name}"] = mod
    spec.loader.exec_module(mod)
dp = sys.modules["fc109.depot"]


def tx(pos, day, units, price, side="buy", note="Kauf", **kw):
    return {"position": pos, "date": day, "side": side, "units": units, "price": price, "fees": 0.0, "status": "confirmed", "plan_id": None, "slot": "", "note": note, **kw}


TODAY = date(2026, 12, 7)


class PlanTests(unittest.TestCase):
    def test_monthly_savings_plan_found(self):
        txs = [tx("p", "2026-09-22", 100, 50.0, note="Anfangsbestand"), tx("p", "2026-10-05", 2.0, 50.0), tx("p", "2026-11-03", 1.9, 52.6)]
        out = dp.suggest_plans(txs, {}, TODAY)
        self.assertEqual(len(out), 1)
        v = out[0]
        self.assertEqual((v["position"], v["kind"], v["rhythm"], v["count"], v["day"], v["start"], v["last"]), ("p", "buy", {"every": 1}, 2, 3, "2026-12-03", "2026-11-03"))
        self.assertAlmostEqual(v["amount"], 100.0, delta=0.5)
        self.assertEqual(v["fehlend"], 0)

    def test_distributions_switches_and_irregular_are_ignored(self):
        txs = [tx("a", "2026-01-10", 1, 10.0, note="Ertragsausschüttung"), tx("a", "2026-02-10", 1, 10.0, note="Ertragsausschüttung"),
               tx("b", "2026-01-10", 5, 10.0, note="Kauf mit Verkauf"), tx("b", "2026-02-10", 5, 10.0, note="Kauf mit Verkauf"),
               tx("c", "2026-01-10", 1, 100.0), tx("c", "2026-03-20", 1, 100.0),             # Abstand unregelmäßig
               tx("d", "2026-01-10", 1, 100.0), tx("d", "2026-02-10", 5, 100.0)]              # Betrag weicht stark ab
        self.assertEqual(dp.suggest_plans(txs, {}, TODAY), [])

    def test_existing_plan_and_plan_bookings_suppress(self):
        txs = [tx("p", "2026-10-05", 2.0, 50.0), tx("p", "2026-11-03", 2.0, 50.0)]
        self.assertEqual(dp.suggest_plans(txs, {"x": {"position": "p", "kind": "buy", "rhythm": {"every": 1}, "archived": False}}, TODAY), [])
        self.assertEqual(dp.suggest_plans([{**t, "plan_id": "x"} for t in txs], {}, TODAY), [])

    def test_regular_sells_and_quarterly(self):
        txs = [tx("s", "2026-01-15", 1, 100.0, "sell"), tx("s", "2026-02-14", 1, 100.0, "sell"), tx("q", "2026-01-02", 1, 200.0), tx("q", "2026-04-01", 1, 200.0)]
        out = {(v["position"], v["kind"]): v["rhythm"] for v in dp.suggest_plans(txs, {}, TODAY)}
        self.assertEqual(out, {("s", "sell"): {"every": 1}, ("q", "buy"): {"every": 3}})

    def test_missing_months(self):
        txs = [tx("p", "2026-08-05", 2.0, 50.0), tx("p", "2026-09-05", 2.0, 50.0)]
        self.assertEqual(dp.suggest_plans(txs, {}, TODAY)[0]["fehlend"], 2)


if __name__ == "__main__":
    unittest.main()
