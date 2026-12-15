"""Tests für den Amazon-Bestellimport (T-159, erfundene Daten). Start: python -X utf8 -I tests/test_amazon.py"""

import importlib.util
import json
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fcamz")
pkg.__path__ = [str(base)]
sys.modules["fcamz"] = pkg
for name in ("rhythm", "bankstatement", "bookings", "amazon"):
    spec = importlib.util.spec_from_file_location(f"fcamz.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fcamz.{name}"] = mod
    spec.loader.exec_module(mod)
am, bk = sys.modules["fcamz.amazon"], sys.modules["fcamz.bookings"]

HEAD = "ASIN,Currency,Order Date,Order ID,Order Status,Original Quantity,Product Name,Ship Date,Shipment Item Subtotal,Total Amount,Unit Price\n"
CSV = (
    HEAD
    + 'B001,EUR,2026-11-29T10:01:55Z,303-1111111-1111111,Closed,1,"Akku AA 12 Stück, wiederaufladbar",2026-11-30T13:20:25Z,9.45,11.24,9.45\n'
    + "B002,EUR,2026-11-29T10:01:55Z,303-1111111-1111111,Closed,2,Hundefutter Nassfutter 12er,2026-12-07T22:21:29Z,21.94,26.10,10.97\n"
    + "B003,EUR,2026-11-29T10:01:55Z,303-1111111-1111111,Cancelled,1,Stornierter Artikel,Not Available,0,5.00,0\n"
    + "B004,EUR,2026-12-01T10:00:00Z,303-2222222-2222222,Closed,1,Gartenschlauch 20 m,2026-12-02T10:00:00Z,20.00,25.00,20\n"
    + "B005,EUR,2026-12-01T10:00:00Z,303-2222222-2222222,Closed,1,Blumenerde 40 l,2026-12-02T10:00:00Z,8.00,10.00,8\n"
)
REFUNDS = "Creation Date,Currency,Order ID,Refund Amount,Refund Date\n2026-12-10T00:00:00Z,EUR,303-2222222-2222222,10.00,2026-12-11T00:00:00Z\n"
PAGE = """Bestellung aufgegeben
14. Dezember 2026
Summe
21,24 €
Versandadresse
Max Muster
Bestellnr. 303-3333333-3333333
Bestelldetails anzeigen  Rechnung
Ankunft Donnerstag
Armband für Smartwatch 22 mm
Armband für Smartwatch 22 mm
Nochmals kaufen
Lieferung verfolgen
Bestellung aufgegeben
12. Dezember 2026
Summe
19,90 €
Bestellnr. 306-4444444-4444444
Bestelldetails anzeigen  Rechnung
Fotokalender 2027
Fotokalender 2027
Nochmals kaufen
Wandkalender Natur 2027
Wandkalender Natur 2027
Nochmals kaufen
"""


def bank(date, amount, oid, who="AMAZON PAYMENTS EUROPE S.C.A."):
    return {"source": "bank", "date": date, "amount": amount, "counterparty": who, "purpose": f"{oid} AMZN Mktp DE XYZ EREF: 123", "kind": "normal"}


class ParseTests(unittest.TestCase):
    def test_orders_csv(self):
        o = am.parse_orders_csv(CSV)
        self.assertEqual(set(o), {"303-1111111-1111111", "303-2222222-2222222"})
        first = o["303-1111111-1111111"]
        self.assertEqual(first["date"], "2026-11-29")
        self.assertEqual(len(first["items"]), 3)
        self.assertEqual(first["items"][0]["title"], "Akku AA 12 Stück, wiederaufladbar")
        self.assertEqual(first["items"][0]["amount"], 11.24)
        self.assertEqual(first["items"][0]["ship"], "2026-11-30")
        self.assertEqual(first["items"][2]["ship"], "")
        self.assertEqual(first["total"], 37.34)  # ohne die stornierte Position

    def test_orders_csv_wrong_file(self):
        with self.assertRaises(ValueError):
            am.parse_orders_csv("a,b\n1,2\n")

    def test_german_decimal_and_semicolon(self):
        text = "Order ID;Order Date;Product Name;Total Amount\n303-5555555-5555555;2026-01-02;Tee;1.234,50\n"
        self.assertEqual(am.parse_orders_csv(text)["303-5555555-5555555"]["items"][0]["amount"], 1234.5)

    def test_refunds_csv(self):
        self.assertEqual(am.parse_refunds_csv(REFUNDS), {"303-2222222-2222222": [{"date": "2026-12-11", "amount": 10.0}]})

    def test_page_text(self):
        o = am.parse_page_text(PAGE)
        self.assertEqual(set(o), {"303-3333333-3333333", "306-4444444-4444444"})
        a = o["303-3333333-3333333"]
        self.assertEqual((a["date"], a["total"], a["src"]), ("2026-12-14", 21.24, "page"))
        self.assertEqual([i["title"] for i in a["items"]], ["Armband für Smartwatch 22 mm"])
        self.assertEqual(len(o["306-4444444-4444444"]["items"]), 2)
        self.assertIsNone(a["items"][0]["amount"])

    def test_order_id_needs_amazon_text(self):
        self.assertEqual(am.order_id_of(bank("2026-12-01", -1.0, "303-1111111-1111111")), "303-1111111-1111111")
        self.assertIsNone(am.order_id_of({"counterparty": "Händler", "purpose": "Rechnung 303-1111111-1111111"}))
        self.assertIsNone(am.order_id_of({"counterparty": "Amazon", "purpose": "ohne Nummer"}))

    def test_merge_export_replaces_page_not_reverse(self):
        stored = am.parse_page_text(PAGE)
        exp = {"303-3333333-3333333": {"date": "2026-12-14", "total": 21.24, "src": "export", "refunds": [], "items": [{"title": "X", "asin": "", "amount": 21.24, "ship": "", "status": ""}]}}
        s = am.merge_orders(stored, exp)
        self.assertEqual(s["ersetzt"], 1)
        self.assertEqual(stored["303-3333333-3333333"]["src"], "export")
        s = am.merge_orders(stored, am.parse_page_text(PAGE))
        self.assertEqual(stored["303-3333333-3333333"]["src"], "export")
        self.assertEqual((s["neu"], s["unveraendert"]), (0, 2))

    def test_merge_refunds(self):
        stored = {}
        am.merge_orders(stored, am.parse_orders_csv(CSV), am.parse_refunds_csv(REFUNDS))
        self.assertEqual(stored["303-2222222-2222222"]["refunds"][0]["amount"], 10.0)


class MatchTests(unittest.TestCase):
    def setUp(self):
        self.orders = {}
        am.merge_orders(self.orders, am.parse_orders_csv(CSV), am.parse_refunds_csv(REFUNDS))

    def match(self, *bks):
        return am.plan_match({f"b{i}": b for i, b in enumerate(bks)}, self.orders)

    def test_shipments_split_by_ship_date(self):
        r = self.match(bank("2026-11-30", -11.24, "303-1111111-1111111"), bank("2026-12-08", -26.10, "303-1111111-1111111"))
        a0, a1 = r["assign"]["b0"], r["assign"]["b1"]
        self.assertTrue(a0["sure"] and a1["sure"])
        self.assertEqual([p["title"] for p in a0["parts"]], ["Akku AA 12 Stück, wiederaufladbar"])
        self.assertEqual([p["amount"] for p in a1["parts"]], [-26.10])
        self.assertEqual(r["stats"]["sicher"], 2)

    def test_booking_per_item_inside_one_shipment(self):
        r = self.match(bank("2026-12-02", -25.00, "303-2222222-2222222"), bank("2026-12-02", -10.00, "303-2222222-2222222"))
        titles = {r["assign"]["b0"]["parts"][0]["title"], r["assign"]["b1"]["parts"][0]["title"]}
        self.assertEqual(titles, {"Gartenschlauch 20 m", "Blumenerde 40 l"})

    def test_one_booking_for_whole_shipment(self):
        r = self.match(bank("2026-12-02", -35.00, "303-2222222-2222222"))
        self.assertEqual(len(r["assign"]["b0"]["parts"]), 2)
        self.assertEqual(round(sum(p["amount"] for p in r["assign"]["b0"]["parts"]), 2), -35.0)

    def test_amount_differs_is_unsure_but_scaled(self):
        r = self.match(bank("2026-11-30", -9.99, "303-1111111-1111111"))
        a = r["assign"]["b0"]
        self.assertFalse(a["sure"])
        self.assertEqual(round(sum(p["amount"] for p in a["parts"]), 2), -9.99)  # Summe stimmt immer mit dem Umsatz
        self.assertEqual(r["stats"]["unsicher"], 1)

    def test_scaled_parts_sum_exactly(self):
        r = self.match(bank("2026-12-02", -33.33, "303-2222222-2222222"))
        self.assertEqual(round(sum(p["amount"] for p in r["assign"]["b0"]["parts"]), 2), -33.33)

    def test_refund_matches_subset(self):
        r = self.match(bank("2026-12-12", 10.00, "303-2222222-2222222"))
        a = r["assign"]["b0"]
        self.assertTrue(a["sure"])
        self.assertEqual([(p["title"], p["amount"]) for p in a["parts"]], [("Blumenerde 40 l", 10.0)])

    def test_unknown_order_and_manual_and_non_amazon(self):
        manual = {**bank("2026-12-01", -5.0, "303-1111111-1111111"), "source": "manual"}
        other = {"source": "bank", "date": "2026-12-01", "amount": -5.0, "counterparty": "Händler", "purpose": "303-1111111-1111111"}
        r = self.match(bank("2026-12-01", -5.0, "303-9999999-9999999"), manual, other)
        self.assertEqual(r["unknown"], ["b0"])
        self.assertEqual(r["assign"], {})
        self.assertEqual(r["stats"]["ohne_bestellung"], 1)

    def test_page_orders_without_prices(self):
        am.merge_orders(self.orders, am.parse_page_text(PAGE))
        r = self.match(bank("2026-12-15", -21.24, "303-3333333-3333333"), bank("2026-12-15", -19.90, "306-4444444-4444444"))
        one, two = r["assign"]["b0"], r["assign"]["b1"]
        self.assertTrue(one["sure"] and one["parts"][0]["amount"] == -21.24)
        self.assertTrue(two["sure"])  # Summe der Bestellung gleich dem Umsatz
        self.assertEqual([p["amount"] for p in two["parts"]], [None, None])
        self.assertEqual(r["stats"]["ohne_preise"], 1)


def rule(pattern, category, **kw):
    return {"pattern": pattern, "pattern_in": "amazon", "category": category, "archived": False, **kw}


def apply(bks, rules, orders):
    plan = am.plan_match(bks, orders)
    stats = am.apply_match(bks, plan["assign"], {}, {}, rules, lambda n: None)
    return plan, stats


class ApplyTests(unittest.TestCase):
    def setUp(self):
        self.orders = {}
        am.merge_orders(self.orders, am.parse_orders_csv(CSV))
        self.rules = {"r1": rule("hundefutter", "cTier"), "r2": rule("akku|batterie", "cHaushalt"), "r3": rule("garten|blumen", "cGarten")}

    def test_single_category_by_item_rule(self):
        bks = {"b0": bank("2026-12-08", -26.10, "303-1111111-1111111")}
        _, stats = apply(bks, self.rules, self.orders)
        self.assertEqual(bks["b0"]["category"], "cTier")
        self.assertEqual(bks["b0"]["amazon"]["parts"][0]["title"], "Hundefutter Nassfutter 12er")
        self.assertEqual(stats["kategorie_geaendert"], 1)

    def test_same_category_for_all_items_no_split(self):
        bks = {"b0": bank("2026-12-02", -35.00, "303-2222222-2222222")}
        apply(bks, self.rules, self.orders)
        self.assertEqual(bks["b0"]["category"], "cGarten")
        self.assertNotIn("splits", bks["b0"])

    def test_mixed_categories_split(self):
        rules = {**self.rules, "r3": rule("garten", "cGarten"), "r4": rule("blumen", "cPflanzen")}
        bks = {"b0": bank("2026-12-02", -35.00, "303-2222222-2222222")}
        _, stats = apply(bks, rules, self.orders)
        b = bks["b0"]
        self.assertEqual(stats["aufgeteilt"], 1)
        self.assertEqual({(s["category"], s["amount"]) for s in b["splits"]}, {("cGarten", -25.0), ("cPflanzen", -10.0)})
        self.assertTrue(all(s["auto"] == "amazon" for s in b["splits"]))
        self.assertIsNone(b["category"])
        shares = bk.booking_shares(b)  # Auswertung nach Kategorie liest die Teile
        self.assertEqual(round(sum(s["amount"] for s in shares), 2), -35.0)
        self.assertEqual({s["category"] for s in shares}, {"cGarten", "cPflanzen"})

    def test_unknown_item_blocks_split(self):
        rules = {"r3": rule("garten", "cGarten")}  # Blumenerde ohne Regel
        bks = {"b0": bank("2026-12-02", -35.00, "303-2222222-2222222")}
        _, stats = apply(bks, rules, self.orders)
        self.assertNotIn("splits", bks["b0"])
        self.assertEqual(stats["aufgeteilt"], 0)
        self.assertEqual(bks["b0"]["category"], "cGarten")  # Regel trifft den Umsatz über einen Artikel

    def test_locked_booking_keeps_category(self):
        bks = {"b0": {**bank("2026-12-08", -26.10, "303-1111111-1111111"), "locked": True, "category": "cMine"}}
        _, stats = apply(bks, self.rules, self.orders)
        self.assertEqual(bks["b0"]["category"], "cMine")
        self.assertEqual(stats["gesperrt"], 1)
        self.assertIn("amazon", bks["b0"])  # die Bestellung wird trotzdem vermerkt

    def test_manual_split_stays(self):
        manual = [{"id": "s1", "amount": -10.0, "category": "cA"}, {"id": "s2", "amount": -16.10, "category": "cB"}]
        bks = {"b0": {**bank("2026-12-08", -26.10, "303-1111111-1111111"), "splits": manual, "locked": True}}
        apply(bks, self.rules, self.orders)
        self.assertEqual(bks["b0"]["splits"], manual)

    def test_rerun_is_stable_and_undoes_auto_split(self):
        rules = {**self.rules, "r3": rule("garten", "cGarten"), "r4": rule("blumen", "cPflanzen")}
        bks = {"b0": bank("2026-12-02", -35.00, "303-2222222-2222222")}
        apply(bks, rules, self.orders)
        first = json.dumps(bks, sort_keys=True)
        apply(bks, rules, self.orders)
        self.assertEqual(json.dumps(bks, sort_keys=True), first)
        apply(bks, self.rules, self.orders)  # Regel "blumen" gleicht sich an "garten": keine Aufteilung mehr nötig
        self.assertNotIn("splits", bks["b0"])
        self.assertEqual(bks["b0"]["category"], "cGarten")
        self.assertFalse(bks["b0"]["locked"])

    def test_rules_in_other_scope_do_not_match_items(self):
        rules = {"r1": {"pattern": "hundefutter", "category": "cTier", "archived": False}}
        bks = {"b0": bank("2026-12-08", -26.10, "303-1111111-1111111")}
        apply(bks, rules, self.orders)
        self.assertNotEqual(bks["b0"].get("category"), "cTier")

    def test_amazon_rule_does_not_hit_plain_bookings(self):
        plain = {"source": "bank", "date": "2026-12-08", "amount": -5.0, "counterparty": "Hundefutter Laden", "purpose": "Einkauf", "kind": "normal"}
        c = bk.classify(plain, {}, {}, {"r1": rule("hundefutter", "cTier")})
        self.assertNotEqual(c["category"], "cTier")

    def test_scope_is_allowed(self):
        self.assertIn("amazon", bk.RULE_SCOPES)
        self.assertEqual(bk.rule_scope("amazon"), "amazon")


class RuleSuggestionTests(unittest.TestCase):
    def setUp(self):
        self.orders = {}
        am.merge_orders(self.orders, am.parse_orders_csv(CSV))

    def test_keyword_is_first_real_word(self):
        self.assertEqual(bk.amazon_keyword("Nasenspray AL 0,1 % 10ml"), "nasenspray")
        self.assertEqual(bk.amazon_keyword("12 x 9 cm Dose"), "dose")
        self.assertEqual(bk.amazon_keyword("ab 12"), "ab 12")

    def test_suggest_rule_for_amazon_booking_uses_article(self):
        bks = {"b0": {**bank("2026-12-08", -26.10, "303-1111111-1111111"), "category": "cTier", "locked": True},
               "b1": {**bank("2026-12-09", -26.10, "303-1111111-1111111"), "category": "cShop"}}
        am.apply_match(bks, am.plan_match(bks, self.orders)["assign"], {}, {}, {}, lambda n: None)
        bks["b1"]["amazon"] = dict(bks["b0"]["amazon"])  # zweiter Umsatz mit denselben Artikeln
        s = bk.suggest_rule(bks, {}, "b0")
        self.assertEqual((s["pattern"], s["pattern_in"], s["category"]), ("hundefutter", "amazon", "cTier"))
        self.assertEqual(s["aenderbar"], 1)
        self.assertNotIn("amazon payments", s["pattern"])

    def test_suggest_rule_none_when_same_rule_exists(self):
        bks = {"b0": {**bank("2026-12-08", -26.10, "303-1111111-1111111"), "category": "cTier", "locked": True},
               "b1": {**bank("2026-12-09", -26.10, "303-1111111-1111111"), "category": "cShop"}}
        am.apply_match(bks, am.plan_match(bks, self.orders)["assign"], {}, {}, {}, lambda n: None)
        bks["b1"]["amazon"] = dict(bks["b0"]["amazon"])
        self.assertIsNone(bk.suggest_rule(bks, {"r": rule("hundefutter", "cTier")}, "b0"))

    def test_learn_ignores_amazon_bookings(self):
        bks = {f"b{i}": {**bank("2026-12-0%d" % (i + 1), -5.0 - i, "303-1111111-1111111"), "category": "cShop", "locked": True, "amazon": {"parts": [{"title": "X"}]}} for i in range(5)}
        bks["b9"] = {**bank("2026-12-09", -3.0, "303-9999999-9999999"), "kind": "normal"}
        self.assertEqual(bk.learn_suggestions(bks, {}), [])

    def test_preview_examples_show_articles(self):
        bks = {"b0": bank("2026-12-08", -26.10, "303-1111111-1111111")}
        am.apply_match(bks, am.plan_match(bks, self.orders)["assign"], {}, {}, {}, lambda n: None)
        r = bk.rule_preview(bks, {}, {}, {}, {"pattern": "hundefutter", "pattern_in": "amazon", "category": "cTier"}, None, 8, lambda n: None)
        self.assertEqual(r["total"], 1)
        self.assertIn("Hundefutter", r["examples"][0]["artikel"])


class WiringTests(unittest.TestCase):
    def test_services_registered_everywhere(self):
        init = (base / "__init__.py").read_text(encoding="utf-8")
        for svc in ("import_amazon", "clear_amazon"):
            self.assertIn(f'"{svc}": vol.Schema', init)
            self.assertIn(f'"{svc}": ({svc}, SupportsResponse.ONLY)', init)
            self.assertIn(f"{svc}:", (base / "services.yaml").read_text(encoding="utf-8"))
            for name in ("strings.json", "translations/en.json", "translations/de.json"):
                self.assertIn(f'"{svc}"', (base / name).read_text(encoding="utf-8"))

    def test_store_keeps_orders(self):
        src = (base / "store.py").read_text(encoding="utf-8")
        self.assertIn('"amazon": self.amazon', src)
        self.assertIn('self.amazon = data.get("amazon", {})', src)


if __name__ == "__main__":
    unittest.main()
