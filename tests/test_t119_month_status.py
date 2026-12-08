"""Tests Monatsstatus (T-119): gebucht, teilweise, erwartet, überfällig, automatisch, nicht gebucht. Start: python -X utf8 -I tests/test_t119_month_status.py"""

import importlib.util
import pathlib
import unittest
from datetime import date

path = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck" / "rhythm.py"
spec = importlib.util.spec_from_file_location("rhythm_t119", path)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)

TODAY = date(2026, 6, 15)


def item(iid, amount, due=10, direction="expense", rhythm=None, **kw):
    return iid, {"name": iid, "category": "c", "direction": direction, "rhythm": rhythm or {"every": 1}, "due_day": due, "start": "2026-01",
                 "amounts": [{"from": "2026-01", "amount": amount}], **kw}


def build(specs, ym, actuals=None, bank=None, today=TODAY):
    items = dict(specs)
    summ = r.month_summary(items, actuals or {}, ym, today, {}, bank)
    return items, summ, r.month_status(summ, items, ym, today)


class StatusTests(unittest.TestCase):
    def test_mixed_current_month(self):
        specs = [item("booked", 100.0, 3), item("part", 100.0, 4), item("exp", 50.0, 20), item("over", 80.0, 5), item("auto", 30.0, 2, auto_actual=True),
                 item("inc", 1000.0, 1, direction="income"), item("nodue", 40.0, None)]
        _, summ, st = build(specs, "2026-06", actuals={"booked|2026-06": 100.0, "part|2026-06": 60.0}, bank={"inc|2026-06": 1000.0})
        rows = st["rows"]
        self.assertEqual({k: v["status"] for k, v in rows.items()},
                         {"booked": "booked", "part": "partial", "exp": "expected", "over": "overdue", "auto": "auto", "inc": "booked", "nodue": "expected"})
        self.assertEqual(rows["part"]["rest"], 40.0)
        self.assertEqual(rows["over"]["days"], 10)
        self.assertEqual(rows["over"]["rest"], 80.0)
        t = st["totals"]["expense"]
        self.assertEqual(t, {"booked": 160.0, "auto": 30.0, "expected": 50.0 + 40.0, "overdue": 80.0 + 40.0, "missed": 0.0})
        self.assertEqual(st["totals"]["income"]["booked"], 1000.0)
        # Summen passen zu den Zeilen: Ist (erfasst) = gebucht + automatisch; je Zeile Ist + offen = Plan
        for d, tot in summ["totals"].items():
            self.assertAlmostEqual(tot["actual"], st["totals"][d]["booked"] + st["totals"][d]["auto"], places=2)
        for row in summ["items"]:
            s = rows[row["id"]]
            self.assertAlmostEqual((row["actual"] or 0.0) + s["rest"], row["plan"], places=2)
        self.assertEqual(st["counts"], {"booked": 2, "partial": 1, "expected": 2, "overdue": 1, "auto": 1, "missed": 0})

    def test_due_today_is_not_overdue(self):
        _, _, st = build([item("a", 10.0, 15)], "2026-06")
        self.assertEqual(st["rows"]["a"]["status"], "expected")
        _, _, st = build([item("a", 10.0, 14)], "2026-06")
        self.assertEqual((st["rows"]["a"]["status"], st["rows"]["a"]["days"]), ("overdue", 1))

    def test_month_end_due(self):
        _, _, st = build([item("a", 10.0, "end")], "2026-06")
        self.assertEqual(st["rows"]["a"]["status"], "expected")

    def test_future_month_all_expected(self):
        _, _, st = build([item("a", 10.0, 1), item("b", 10.0, 28, auto_actual=True)], "2026-08")
        self.assertEqual({v["status"] for v in st["rows"].values()}, {"expected"})
        self.assertEqual(st["totals"]["expense"]["expected"], 20.0)

    def test_past_month_never_expected(self):
        specs = [item("a", 10.0, 3), item("nodue", 20.0, None), item("q", 30.0, 3, rhythm={"every": 3, "from": "2026-02"})]
        _, _, st = build(specs, "2026-05", today=TODAY)
        self.assertEqual({k: v["status"] for k, v in st["rows"].items()}, {"a": "overdue", "nodue": "missed", "q": "missed"})
        self.assertEqual(st["totals"]["expense"]["missed"], 50.0)
        self.assertEqual(st["totals"]["expense"]["expected"], 0.0)
        self.assertGreater(st["rows"]["a"]["days"], 30)

    def test_long_rhythm_is_not_overdue(self):
        specs = [item("q", 30.0, 1, rhythm={"every": 3, "from": "2026-03"}), item("m", 30.0, 1, rhythm={"months": [3, 6, 9, 12]})]
        _, _, st = build(specs, "2026-06")
        self.assertEqual({v["status"] for v in st["rows"].values()}, {"expected"})

    def test_day_rhythm_can_be_overdue(self):
        specs = [item("w", 5.0, None, rhythm={"days": 14, "first": "2026-06-02"})]  # Termine 2., 16., 30.
        _, summ, st = build(specs, "2026-06")
        self.assertEqual(st["rows"]["w"]["status"], "overdue")
        self.assertEqual(st["rows"]["w"]["rest"], 15.0)
        # Teilzahlungen decken nur einen Termin
        _, summ, st = build(specs, "2026-06", actuals={"w|2026-06": 5.0})
        self.assertEqual((st["rows"]["w"]["status"], st["rows"]["w"]["rest"]), ("partial", 10.0))

    def test_partial_in_past_month_overdue_or_missed(self):
        _, _, st = build([item("p", 100.0, 3)], "2026-05", actuals={"p|2026-05": 40.0})
        self.assertEqual((st["rows"]["p"]["status"], st["rows"]["p"]["open_kind"]), ("partial", "overdue"))
        self.assertEqual(st["totals"]["expense"], {"booked": 40.0, "auto": 0.0, "expected": 0.0, "overdue": 60.0, "missed": 0.0})
        _, _, st = build([item("p", 100.0, None)], "2026-05", actuals={"p|2026-05": 40.0})
        self.assertEqual(st["rows"]["p"]["open_kind"], "missed")

    def test_overpayment_is_booked(self):
        _, _, st = build([item("p", 100.0, 3)], "2026-06", actuals={"p|2026-06": 120.0})
        self.assertEqual((st["rows"]["p"]["status"], st["rows"]["p"]["rest"], st["rows"]["p"]["open"]), ("booked", 0.0, False))

    def test_auto_not_yet_due_is_expected(self):
        _, _, st = build([item("a", 30.0, 20, auto_actual=True)], "2026-06")
        self.assertEqual(st["rows"]["a"]["status"], "expected")

    def test_ist_unchanged(self):
        """Reine Anzeige: month_status verändert die Zusammenfassung nicht."""
        items = dict([item("a", 10.0, 3), item("b", 10.0, 5, auto_actual=True)])
        before = r.month_summary(items, {}, "2026-06", TODAY, {}, None)
        import copy
        snap = copy.deepcopy(before)
        r.month_status(before, items, "2026-06", TODAY)
        self.assertEqual(before, snap)

    def test_can_be_overdue(self):
        self.assertTrue(r.can_be_overdue({"rhythm": {"every": 1}, "due_day": 3}))
        self.assertFalse(r.can_be_overdue({"rhythm": {"every": 1}}))
        self.assertFalse(r.can_be_overdue({"rhythm": {"every": 12, "from": "2026-01"}, "due_day": 3}))
        self.assertTrue(r.can_be_overdue({"rhythm": {"months": list(range(1, 13))}, "due_day": 3}))
        self.assertTrue(r.can_be_overdue({"rhythm": {"days": 7, "first": "2026-01-01"}}))


if __name__ == "__main__":
    unittest.main()
