"""T-107: Vorschläge für neue, nicht zugeordnete Umsätze beim Import und mögliche Umbuchungen (erfundene Daten).

Start: python -X utf8 -I tests/test_t107_suggestions.py
"""

import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc107")
pkg.__path__ = [str(base)]
sys.modules["fc107"] = pkg
for name in ("rhythm", "bankstatement", "bookings"):
    spec = importlib.util.spec_from_file_location(f"fc107.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc107.{name}"] = mod
    spec.loader.exec_module(mod)
bk = sys.modules["fc107.bookings"]


def b(day, amount, cp, purpose="", **kw):
    return {"date": day, "valuta": day, "amount": amount, "counterparty": cp, "purpose": purpose, "type": "x", **kw}


def known(day, amount, cp, cat, **kw):
    return b(day, amount, cp, category=cat, rule="Regel x", locked=False, **kw)


def open_(day, amount, cp, purpose="", **kw):
    return b(day, amount, cp, purpose, category="sonst", rule="keine Regel", locked=False, **kw)


class SuggestionTests(unittest.TestCase):
    def test_learned_from_earlier_assignments(self):
        ex = {str(i): known(f"2026-0{i}-05", -20.0, "Gartencenter Müller", "garten") for i in range(1, 4)}
        out = bk.import_suggestions(ex, [open_("2026-11-05", -21.0, "Gartencenter Müller"), open_("2026-11-20", -5.0, "Gartencenter Müller")], {}, {})
        self.assertEqual(len(out), 1)
        g = out[0]
        self.assertEqual((g["quelle"], g["category"], g["treffer"], g["gesamt"], g["anzahl"], g["sign"], g["summe"]), ("gelernt", "garten", 3, 3, 2, "out", -26.0))

    def test_refund_suggests_expense_category(self):
        ex = {"1": known("2026-01-05", -40.0, "Zalando SE", "kleidung"), "2": known("2026-02-05", -30.0, "Zalando SE", "kleidung")}
        out = bk.import_suggestions(ex, [open_("2026-03-01", 40.0, "Zalando SE")], {}, {})
        self.assertEqual((out[0]["quelle"], out[0]["category"], out[0]["sign"]), ("erstattung", "kleidung", "in"))

    def test_unknown_counterparty_is_a_question(self):
        out = bk.import_suggestions({}, [open_("2026-03-01", -9.9, "Neuer Laden")], {}, {})
        self.assertEqual((out[0]["quelle"], out[0]["category"], out[0]["item"]), (None, None, None))

    def test_assigned_new_bookings_and_transfers_are_ignored(self):
        new = [b("2026-03-01", -9.9, "Edeka", category="lebensmittel", rule="Standard Edeka"), open_("2026-03-02", -50.0, "Sparkonto", kind="transfer")]
        self.assertEqual(bk.import_suggestions({}, new, {}, {}), [])

    def test_payment_processor_uses_purpose_words(self):
        out = bk.import_suggestions({}, [open_("2026-03-01", -9.9, "SG-VR Payment GmbH", "Bäckerei Beck Filiale 12 Musterstadt")], {}, {})
        self.assertTrue(out[0]["pattern"].startswith("baeckerei beck") or out[0]["pattern"].startswith("backerei beck"), out[0]["pattern"])

    def test_item_by_amount_history(self):
        ex = {str(i): b(f"2026-0{i}-03", -49.9, "Fitness GmbH", item="fit", category="sport", rule="Posten", locked=False) for i in range(1, 4)}
        out = bk.import_suggestions(ex, [open_("2026-04-03", -49.9, "Studio Abbuchung")], {}, {"fit": {"name": "Fitness"}})
        self.assertEqual((out[0]["quelle"], out[0]["item"]), ("posten", "fit"))

    def test_existing_rule_with_same_pattern_suppresses(self):
        rules = {"r": {"pattern": "neuer laden", "category": "x", "archived": False}}
        self.assertEqual(bk.import_suggestions({}, [open_("2026-03-01", -9.9, "Neuer Laden")], rules, {}), [])

    def test_limit_and_order(self):
        new = [open_("2026-03-01", -1.0, f"Laden Nummer{i:02d}") for i in range(30)] + [open_("2026-03-02", -2.0, "Haeufig Shop")] * 3
        out = bk.import_suggestions({}, new, {}, {}, limit=5)
        self.assertEqual((len(out), out[0]["pattern"], out[0]["anzahl"]), (5, "haeufig shop", 3))


class TransferTests(unittest.TestCase):
    ACC = {"G": {"name": "Giro"}, "T": {"name": "Tagesgeld"}}

    def test_pair_found(self):
        bks = {"a": b("2026-12-07", -1000.0, "Sparen", own_account="G"), "c": b("2026-12-07", 1000.0, "Umbuchung", own_account="T"),
               "x": b("2026-12-07", -20.0, "Shop", own_account="G")}
        p = bk.suggest_transfers(bks, self.ACC)
        self.assertEqual([(x["von"], x["nach"], x["betrag"], x["von_konto"], x["nach_konto"]) for x in p], [("a", "c", 1000.0, "G", "T")])

    def test_no_pair_same_account_far_apart_or_locked(self):
        bks = {"a": b("2026-12-01", -50.0, "A", own_account="G"), "b": b("2026-12-01", 50.0, "B", own_account="G"),
               "c": b("2026-12-20", 50.0, "C", own_account="T"), "d": b("2026-12-01", 50.0, "D", own_account="T", locked=True)}
        self.assertEqual(bk.suggest_transfers(bks, self.ACC), [])

    def test_each_booking_in_one_pair_only(self):
        bks = {"a": b("2026-12-01", -50.0, "A", own_account="G"), "a2": b("2026-12-02", -50.0, "A2", own_account="G"), "c": b("2026-12-01", 50.0, "C", own_account="T")}
        self.assertEqual(len(bk.suggest_transfers(bks, self.ACC)), 1)


if __name__ == "__main__":
    unittest.main()
