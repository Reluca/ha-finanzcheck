"""Tests Kategorievorschlag aus bisherigen Zuordnungen (T-031). Start: python -X utf8 -I tests/test_learn.py"""

import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc11")
pkg.__path__ = [str(base)]
sys.modules["fc11"] = pkg
for name in ("rhythm", "bookings"):
    spec = importlib.util.spec_from_file_location(f"fc11.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc11.{name}"] = mod
    spec.loader.exec_module(mod)
bk = sys.modules["fc11.bookings"]

_n = [0]


def mk(cp, amount=-10.0, cat=None, item=None, **kw):
    _n[0] += 1
    d = {"date": f"2026-10-{(_n[0] % 28) + 1:02d}", "amount": amount, "counterparty": cp, "purpose": "", "category": cat, "item": item, "kind": "bank"}
    d.update(kw)
    return f"b{_n[0]}", d


def book(*rows):
    return dict(rows)


class LearnTests(unittest.TestCase):
    def base(self, n=3, open_=2, other=None):
        rows = [mk("Dorfladen Müller", cat="food") for _ in range(n)] + [mk("Dorfladen Müller") for _ in range(open_)]
        rows += other or []
        return book(*rows)

    def test_threshold_reached(self):
        s = bk.learn_suggestions(self.base(), {}, 3)
        self.assertEqual(len(s), 1)
        v = s[0]
        self.assertEqual((v["category"], v["treffer"], v["gesamt"], v["offen"], v["sign"]), ("food", 3, 3, 2, "out"))
        self.assertEqual(len(v["beispiele"]), 2)

    def test_below_threshold(self):
        self.assertEqual(bk.learn_suggestions(self.base(n=2), {}, 3), [])

    def test_off(self):
        self.assertEqual(bk.learn_suggestions(self.base(), {}, 0), [])

    def test_threshold_lower(self):
        self.assertEqual(len(bk.learn_suggestions(self.base(n=2), {}, 2)), 1)

    def test_no_open_no_suggestion(self):
        self.assertEqual(bk.learn_suggestions(self.base(open_=0), {}, 3), [])

    def test_mixed_targets_need_share(self):
        rows = [mk("Markt", cat="food") for _ in range(4)] + [mk("Markt", cat="drug") for _ in range(2)] + [mk("Markt")]
        self.assertEqual(bk.learn_suggestions(book(*rows), {}, 3), [])  # 4/6 < 0,8
        rows = [mk("Markt", cat="food") for _ in range(4)] + [mk("Markt", cat="drug")] + [mk("Markt")]
        s = bk.learn_suggestions(book(*rows), {}, 3)
        self.assertEqual((s[0]["category"], s[0]["treffer"], s[0]["gesamt"]), ("food", 4, 5))  # 0,8 genügt

    def test_direction_separated(self):
        rows = [mk("Muster Bank", cat="food") for _ in range(3)] + [mk("Muster Bank", amount=50.0)]
        self.assertEqual(bk.learn_suggestions(book(*rows), {}, 3), [])  # Einnahme gehört nicht zur Ausgaben-Gruppe

    def test_item_target(self):
        rows = [mk("Stadtwerke", item="i1") for _ in range(3)] + [mk("Stadtwerke")]
        s = bk.learn_suggestions(book(*rows), {}, 3)
        self.assertEqual((s[0]["item"], s[0]["category"]), ("i1", None))

    def test_ignores_transfer_split_locked_short(self):
        rows = [mk("Dorfladen", cat="food") for _ in range(3)]
        rows += [mk("Dorfladen", kind="transfer"), mk("Dorfladen", splits=[{"id": "s1"}]), mk("Dorfladen", locked=True)]
        self.assertEqual(bk.learn_suggestions(book(*rows), {}, 3), [])
        rows = [mk("ab", cat="food") for _ in range(3)] + [mk("ab")]
        self.assertEqual(bk.learn_suggestions(book(*rows), {}, 3), [])  # Muster zu kurz

    def test_existing_rule_suppresses(self):
        rules = {"r1": {"pattern": "dorfladen muller", "category": "food", "item": None, "archived": False}}
        self.assertEqual(bk.learn_suggestions(self.base(), rules, 3), [])
        rules["r1"]["archived"] = True
        self.assertEqual(len(bk.learn_suggestions(self.base(), rules, 3)), 1)

    def test_never_changes_input(self):
        data = self.base()
        before = {k: dict(v) for k, v in data.items()}
        bk.learn_suggestions(data, {}, 3)
        self.assertEqual(data, before)

    def test_sorted_by_open(self):
        rows = [mk("Alpha Shop", cat="food") for _ in range(3)] + [mk("Alpha Shop")]
        rows += [mk("Beta Shop", cat="drug") for _ in range(3)] + [mk("Beta Shop") for _ in range(3)]
        s = bk.learn_suggestions(book(*rows), {}, 3)
        self.assertEqual([v["offen"] for v in s], [3, 1])

    def test_auffangkategorie_gilt_als_offen(self):
        """T-085: manuell/Import ohne Regel bekommt die Auffangkategorie, bleibt ungesperrt und ist offen; sie zählt nicht als Zuordnung."""
        rows = [mk("Testmarkt Müller", cat="kom", locked=True) for _ in range(3)] + [mk("Testmarkt Müller", cat="sonst", rule="keine Regel")]
        s = bk.learn_suggestions(book(*rows), {}, 3)
        self.assertEqual((len(s), s[0]["treffer"], s[0]["gesamt"], s[0]["offen"]), (1, 3, 3, 1))
        rows = [mk("Testmarkt Müller", cat="kom", locked=True) for _ in range(3)] + [mk("Testmarkt Müller", cat="sonst", rule="keine Regel", locked=True)]
        self.assertEqual(bk.learn_suggestions(book(*rows), {}, 3), [])  # gesperrt: nicht offen
        rows = [mk("Testmarkt Müller", cat="sonst", rule="keine Regel") for _ in range(4)]
        self.assertEqual(bk.learn_suggestions(book(*rows), {}, 3), [])  # nur Auffangkategorie: kein Vorschlag

    def test_manueller_umsatz_bekommt_regelvermerk(self):
        """T-085: ein manuell angelegter Umsatz mit Auffangkategorie bekommt beim Einordnen den Vermerk "keine Regel" und gilt dann als offen."""
        cats = {"sonst": "Sonstige Ausgaben"}
        bid, rec = mk("Testmarkt Müller", cat="sonst", source="manual")
        rec["kind"] = "normal"
        bk.reclassify({bid: rec}, {}, {}, {}, lambda n: "sonst")
        self.assertEqual(rec["rule"], "keine Regel")
        rows = [mk("Testmarkt Müller", cat="kom", locked=True) for _ in range(3)] + [(bid, rec)]
        self.assertEqual(len(bk.learn_suggestions(book(*rows), {}, 3)), 1)


if __name__ == "__main__":
    unittest.main()
