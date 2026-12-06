"""Tests Erkennung wiederkehrender Zahlungen und Hinweise (T-017, T-018). Start: python -X utf8 -I tests/test_recurring.py"""

import importlib.util
import pathlib
import sys
import types
import unittest
from datetime import date

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc13")
pkg.__path__ = [str(base)]
sys.modules["fc13"] = pkg
for name in ("rhythm", "bookings", "recurring"):
    spec = importlib.util.spec_from_file_location(f"fc13.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc13.{name}"] = mod
    spec.loader.exec_module(mod)
rc = sys.modules["fc13.recurring"]

_n = [0]


def b_(day, amount, cp="Stadtwerke Nord", **kw):
    _n[0] += 1
    return f"b{_n[0]}", {"date": day, "amount": amount, "counterparty": cp, "purpose": "", "kind": "bank", "source": "bank", "category": None, "item": None, **kw}


def book(*rows):
    return dict(rows)


TODAY = date(2026, 12, 5)


class ItemCoverTests(unittest.TestCase):
    """T-088: Zahlungen, für die es schon einen aktiven Fixposten gibt, werden nicht mehr vorgeschlagen."""

    def rows(self, cp="Stadtwerke Nord"):
        return book(*[b_(f"2026-{m:02d}-03", -49.9, cp=cp) for m in (9, 10, 11)])

    def test_posten_vorhanden(self):
        self.assertEqual(len(rc.detect(self.rows(), {}, TODAY)), 1)
        items = {"i1": {"name": "Stadtwerke Nord", "direction": "expense"}}
        self.assertEqual(rc.detect(self.rows(), {}, TODAY, posten=items), [])

    def test_anderer_posten_oder_archiviert_oder_richtung(self):
        for it in ({"name": "Netflix", "direction": "expense"}, {"name": "Stadtwerke Nord", "direction": "expense", "archived": True},
                   {"name": "Stadtwerke Nord", "direction": "income"}):
            self.assertEqual(len(rc.detect(self.rows(), {}, TODAY, posten={"i1": it})), 1, it)


class DetectTests(unittest.TestCase):
    def monthly(self, **kw):
        return book(*[b_(f"2026-{m:02d}-03", -49.9, **kw) for m in (9, 10, 11)])

    def test_monthly(self):
        r = rc.detect(self.monthly(category="c1"), {}, TODAY)
        self.assertEqual(len(r), 1)
        v = r[0]
        self.assertEqual((v["rhythm"], v["every"], v["count"], v["day"], v["sign"], v["amount"], v["category"]), ("monthly", 1, 3, 3, "out", 49.9, "c1"))

    def test_two_not_enough(self):
        self.assertEqual(rc.detect(book(b_("2026-10-03", -10.0), b_("2026-11-03", -10.0)), {}, TODAY), [])

    def test_amount_tolerance(self):
        ok = book(b_("2026-09-03", -100.0), b_("2026-10-03", -105.0), b_("2026-11-03", -96.0))
        self.assertEqual(len(rc.detect(ok, {}, TODAY)), 1)
        bad = book(b_("2026-09-03", -100.0), b_("2026-10-03", -150.0), b_("2026-11-03", -40.0))
        self.assertEqual(rc.detect(bad, {}, TODAY), [])

    def test_irregular_gaps(self):
        self.assertEqual(rc.detect(book(b_("2026-09-03", -10.0), b_("2026-09-20", -10.0), b_("2026-11-30", -10.0)), {}, TODAY), [])

    def test_ended_payment(self):
        old = book(*[b_(f"2026-{m:02d}-03", -10.0) for m in (1, 2, 3)])
        self.assertEqual(rc.detect(old, {}, TODAY), [])

    def test_quarterly_and_yearly(self):
        q = book(b_("2026-03-10", -60.0), b_("2026-06-10", -60.0), b_("2026-09-10", -60.0))
        self.assertEqual(rc.detect(q, {}, TODAY)[0]["rhythm"], "quarterly")
        y = book(b_("2024-11-20", -300.0), b_("2025-11-20", -300.0))
        self.assertEqual(rc.detect(y, {}, TODAY)[0]["rhythm"], "yearly")

    def test_ignores_item_transfer_split_rule(self):
        d = self.monthly(item="i1")
        self.assertEqual(rc.detect(d, {}, TODAY), [])
        self.assertEqual(rc.detect(self.monthly(kind="transfer"), {}, TODAY), [])
        self.assertEqual(rc.detect(self.monthly(splits=[{"id": "s1"}]), {}, TODAY), [])
        rules = {"r": {"pattern": "stadtwerke", "item": "i9", "archived": False}}
        self.assertEqual(rc.detect(self.monthly(), rules, TODAY), [])

    def test_direction_separate(self):
        mix = book(b_("2026-09-03", -10.0), b_("2026-10-03", 10.0), b_("2026-11-03", -10.0))
        self.assertEqual(rc.detect(mix, {}, TODAY), [])

    def test_does_not_change_input(self):
        d = self.monthly()
        before = {k: dict(v) for k, v in d.items()}
        rc.detect(d, {}, TODAY)
        self.assertEqual(d, before)


def item(**kw):
    return {"name": "Strom", "archived": False, "rhythm": {"every": 1, "from": "2026-01"}, "amounts": [{"from": "2026-01", "amount": 50.0}], "due_day": 3, **kw}


class AlertTests(unittest.TestCase):
    def test_amount_changed(self):
        bs = book(b_("2026-11-03", -50.0, item="i1"), b_("2026-12-03", -58.0, item="i1"))
        a = rc.alerts({"i1": item()}, bs, TODAY)
        self.assertEqual([(x["kind"], x["planned"], x["paid"], x["diff_percent"]) for x in a if x["kind"] == "amount_changed"], [("amount_changed", 50.0, 58.0, 16.0)])

    def test_small_change_no_alert(self):
        bs = book(b_("2026-12-03", -51.0, item="i1"))
        self.assertEqual([x for x in rc.alerts({"i1": item()}, bs, TODAY) if x["kind"] == "amount_changed"], [])

    def test_missing(self):
        bs = book(b_("2026-10-03", -50.0, item="i1"))  # November fehlt
        a = rc.alerts({"i1": item()}, bs, TODAY)
        self.assertEqual([x["month"] for x in a if x["kind"] == "missing"], ["2026-11"])

    def test_not_missing_when_paid_or_grace_or_archived(self):
        paid = book(b_("2026-11-04", -50.0, item="i1"))
        self.assertEqual([x for x in rc.alerts({"i1": item()}, paid, TODAY) if x["kind"] == "missing"], [])
        self.assertEqual([x for x in rc.alerts({"i1": item()}, book(b_("2026-10-03", -50.0, item="i1")), date(2026, 12, 6)) if x["kind"] == "missing" and x["month"] == "2026-11"], [{"kind": "missing", "item": "i1", "name": "Strom", "month": "2026-11", "due": "2026-11-03", "planned": 50.0}])
        self.assertEqual(rc.alerts({"i1": item(archived=True)}, book(b_("2026-10-03", -50.0, item="i1")), TODAY), [])
        late = rc.alerts({"i1": item(due_day=30)}, book(b_("2026-10-30", -50.0, item="i1")), date(2026, 12, 1))
        self.assertEqual([x for x in late if x["kind"] == "missing"], [])  # Frist 30.11. + 7 Tage noch nicht verstrichen

    def test_no_bookings_no_alert(self):
        self.assertEqual(rc.alerts({"i1": item()}, {}, TODAY), [])

    def test_quarterly_not_due(self):
        it = item(rhythm={"every": 3, "from": "2026-01"})
        self.assertEqual([x for x in rc.alerts({"i1": it}, book(b_("2026-10-03", -50.0, item="i1")), TODAY) if x["kind"] == "missing"], [])

    def test_unexpected_payment(self):
        it = item(rhythm={"every": 3, "from": "2026-01"})  # fällig Jan, Apr, Jul, Okt
        a = rc.alerts({"i1": it}, book(b_("2026-11-20", -50.0, item="i1")), TODAY)
        self.assertEqual([x["kind"] for x in a if x["kind"] == "unexpected"], ["unexpected"])
        ok = rc.alerts({"i1": it}, book(b_("2026-10-20", -50.0, item="i1")), date(2026, 11, 5))
        self.assertEqual([x for x in ok if x["kind"] == "unexpected"], [])

    def test_notice_period(self):
        it = item(extra={"contract_end": "2027-01-31", "notice_days": 60})  # Frist endet am 2.12.
        a = [x for x in rc.alerts({"i1": it}, {}, date(2026, 11, 20)) if x["kind"] == "notice"]
        self.assertEqual((a[0]["deadline"], a[0]["days_left"]), ("2026-12-02", 12))
        self.assertEqual([x for x in rc.alerts({"i1": it}, {}, date(2026, 9, 1)) if x["kind"] == "notice"], [])  # noch zu früh
        self.assertEqual([x for x in rc.alerts({"i1": item(extra={"contract_end": "kaputt"})}, {}, TODAY) if x["kind"] == "notice"], [])


if __name__ == "__main__":
    unittest.main()
