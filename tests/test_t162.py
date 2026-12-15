"""T-162: Amazon-Warengruppen als Kategorie und gelernte Artikelregeln (erfundene Daten). Start: python -X utf8 -I tests/test_t162.py"""

import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fct162")
pkg.__path__ = [str(base)]
sys.modules["fct162"] = pkg
for name in ("rhythm", "bankstatement", "bookings", "amazon"):
    spec = importlib.util.spec_from_file_location(f"fct162.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fct162.{name}"] = mod
    spec.loader.exec_module(mod)
am, bk = sys.modules["fct162.amazon"], sys.modules["fct162.bookings"]

HEAD = "ASIN,Currency,Department,Order Date,Order ID,Order Status,Product Name,Ship Date,Total Amount\n"
CSV = (
    HEAD
    + "A1,EUR,Kitchen,2026-11-29T10:00:00Z,303-1111111-1111111,Closed,Brotkasten Edelstahl,2026-11-30T10:00:00Z,30.00\n"
    + "A2,EUR,Health and Beauty,2026-11-29T10:00:00Z,303-1111111-1111111,Closed,Nasenspray 4er Set,2026-11-30T10:00:00Z,10.00\n"
    + "A3,EUR,Kitchen,2026-12-01T10:00:00Z,303-2222222-2222222,Closed,Teebox Bambus,2026-12-02T10:00:00Z,12.00\n"
    + "A4,EUR,Not Available,2026-12-01T10:00:00Z,303-3333333-3333333,Closed,Unbekanntes Teil,2026-12-02T10:00:00Z,5.00\n"
)
CATS = {"cH": {"name": "Haushalt", "direction": "expense"}, "cG": {"name": "Gesundheit", "direction": "expense"}, "cE": {"name": "Einnahme X", "direction": "income"}}


def bank(date, amount, oid):
    return {"source": "bank", "date": date, "amount": amount, "counterparty": "AMAZON PAYMENTS EUROPE S.C.A.", "purpose": f"{oid} AMZN Mktp DE", "kind": "normal"}


class Base(unittest.TestCase):
    def setUp(self):
        self.orders = {}
        am.merge_orders(self.orders, am.parse_orders_csv(CSV))
        bk.set_amazon_groups({})

    def tearDown(self):
        bk.set_amazon_groups({})

    def run_match(self, bks, rules=None):
        plan = am.plan_match(bks, self.orders)
        return am.apply_match(bks, plan["assign"], {}, {}, rules or {}, lambda n: "c_" + n)


class GroupTests(Base):
    def test_department_is_read(self):
        items = self.orders["303-1111111-1111111"]["items"]
        self.assertEqual([i["group"] for i in items], ["Kitchen", "Health and Beauty"])
        self.assertEqual(self.orders["303-3333333-3333333"]["items"][0]["group"], "")  # Not Available

    def test_parts_carry_group(self):
        bks = {"b0": bank("2026-12-02", -12.00, "303-2222222-2222222")}
        am.plan_match(bks, self.orders)
        self.assertEqual(am.plan_match(bks, self.orders)["assign"]["b0"]["parts"][0]["group"], "Kitchen")

    def test_group_sets_category(self):
        bk.set_amazon_groups({"Kitchen": "cH"})
        bks = {"b0": bank("2026-12-02", -12.00, "303-2222222-2222222")}
        stats = self.run_match(bks)
        self.assertEqual(bks["b0"]["category"], "cH")
        self.assertEqual(stats["kategorie_geaendert"], 1)
        self.assertIn("Warengruppe", bks["b0"]["rule"])

    def test_group_survives_reapply_rules(self):
        bk.set_amazon_groups({"Kitchen": "cH"})
        bks = {"b0": bank("2026-12-02", -12.00, "303-2222222-2222222")}
        self.run_match(bks)
        bk.reclassify(bks, {}, {}, {}, lambda n: None)
        self.assertEqual(bks["b0"]["category"], "cH")

    def test_item_rule_beats_group(self):
        bk.set_amazon_groups({"Kitchen": "cH"})
        rules = {"r": {"pattern": "teebox", "pattern_in": "amazon", "category": "cG", "archived": False}}
        bks = {"b0": bank("2026-12-02", -12.00, "303-2222222-2222222")}
        self.run_match(bks, rules)
        self.assertEqual(bks["b0"]["category"], "cG")

    def test_two_groups_split_with_prices(self):
        bk.set_amazon_groups({"Kitchen": "cH", "Health and Beauty": "cG"})
        bks = {"b0": bank("2026-11-30", -40.00, "303-1111111-1111111")}
        stats = self.run_match(bks)
        self.assertEqual(stats["aufgeteilt"], 1)
        self.assertEqual({(s["category"], s["amount"]) for s in bks["b0"]["splits"]}, {("cH", -30.0), ("cG", -10.0)})

    def test_group_without_mapping_changes_nothing(self):
        bks = {"b0": bank("2026-12-02", -12.00, "303-2222222-2222222")}
        self.run_match(bks)
        self.assertTrue(bks["b0"]["category"].startswith("c_"))  # Standardregel (Online-Shopping), keine Warengruppe wirksam
        self.assertNotIn("Warengruppe", bks["b0"]["rule"])

    def test_mixed_known_and_unknown_group_no_split(self):
        bk.set_amazon_groups({"Kitchen": "cH"})  # Gesundheit ohne Zuordnung
        bks = {"b0": {**bank("2026-11-30", -40.00, "303-1111111-1111111"), "category": "cShop"}}
        stats = self.run_match(bks)
        self.assertNotIn("splits", bks["b0"])
        self.assertEqual(stats["aufgeteilt"], 0)

    def test_overview_and_suggestion(self):
        bks = {"b0": bank("2026-12-02", -12.00, "303-2222222-2222222")}
        self.run_match(bks)
        ov = am.group_overview(self.orders, bks, {}, CATS)
        by = {x["gruppe"]: x for x in ov}
        self.assertEqual(by["Kitchen"]["artikel"], 2)
        self.assertEqual(by["Kitchen"]["umsaetze"], 1)
        self.assertEqual(by["Kitchen"]["vorschlag"], "cH")          # Küche -> Haushalt
        self.assertEqual(by["Health and Beauty"]["vorschlag"], "cG")  # Gesundheit
        self.assertEqual(ov[0]["gruppe"], "Kitchen")                  # meiste Umsätze zuerst
        ov2 = am.group_overview(self.orders, bks, {"Kitchen": "cG"}, CATS)
        self.assertEqual({x["gruppe"]: x["kategorie"] for x in ov2}["Kitchen"], "cG")

    def test_suggestion_ignores_income_and_archived(self):
        cats = {"cX": {"name": "Haushalt Alt", "direction": "expense", "archived": True}, "cI": {"name": "Haushalt Einnahme", "direction": "income"}}
        self.assertEqual(am.suggest_group_category("Kitchen", cats), "")


def mk(i, title, cat, **kw):
    return {"source": "bank", "date": f"2026-11-{i:02d}", "amount": -10.0, "counterparty": "AMAZON", "purpose": "", "kind": "normal", "category": cat,
            "locked": True, "amazon": {"order": f"o{i}", "parts": [{"title": title, "amount": -10.0}]}, **kw}


class LearnTests(unittest.TestCase):
    def test_suggests_word_with_enough_equal_assignments(self):
        bks = {f"b{i}": mk(i, f"Nasenspray Marke{i}", "cG") for i in range(1, 4)}
        bks["open"] = {**mk(9, "Nasenspray AL Familienpackung", "cShop"), "locked": False}
        out = am.learn_suggestions(bks, {})
        self.assertEqual([(s["pattern"], s["category"], s["treffer"], s["gesamt"], s["offen"]) for s in out], [("nasenspray", "cG", 3, 3, 1)])

    def test_threshold_and_share(self):
        bks = {f"b{i}": mk(i, "Nasenspray X", "cG") for i in range(1, 3)}  # nur 2
        bks["open"] = {**mk(9, "Nasenspray Y", "cShop"), "locked": False}
        self.assertEqual(am.learn_suggestions(bks, {}), [])
        bks3 = {f"b{i}": mk(i, "Kabel X", "cG") for i in range(1, 4)}
        bks3["x"] = mk(8, "Kabel Y", "cH")  # 3 von 4 = 75 % < 80 %
        bks3["open"] = {**mk(9, "Kabel Z", "cShop"), "locked": False}
        self.assertEqual(am.learn_suggestions(bks3, {}), [])
        self.assertEqual(len(am.learn_suggestions(bks3, {}, min_share=0.7)), 1)

    def test_no_suggestion_without_open_bookings(self):
        bks = {f"b{i}": mk(i, "Nasenspray X", "cG") for i in range(1, 4)}
        self.assertEqual(am.learn_suggestions(bks, {}), [])

    def test_existing_rule_suppresses(self):
        bks = {f"b{i}": mk(i, "Nasenspray X", "cG") for i in range(1, 4)}
        bks["open"] = {**mk(9, "Nasenspray Y", "cShop"), "locked": False}
        rules = {"r": {"pattern": "nasenspray", "pattern_in": "amazon", "category": "cG", "archived": False}}
        self.assertEqual(am.learn_suggestions(bks, rules), [])

    def test_generic_words_and_numbers_are_not_suggested(self):
        bks = {f"b{i}": mk(i, "Schwarz Premium 2026 Set", "cG") for i in range(1, 4)}
        bks["open"] = {**mk(9, "Schwarz Premium 2026 Set Y", "cShop"), "locked": False}
        self.assertEqual(am.learn_suggestions(bks, {}), [])

    def test_only_manual_or_rule_assignments_train(self):
        bks = {f"b{i}": {**mk(i, "Nasenspray X", "cG"), "locked": False, "rule": "Amazon-Warengruppe Kitchen"} for i in range(1, 4)}
        bks["open"] = {**mk(9, "Nasenspray Y", "cShop"), "locked": False}
        self.assertEqual(am.learn_suggestions(bks, {}), [])
        bks2 = {f"b{i}": {**mk(i, "Nasenspray X", "cG"), "locked": False, "rule": "Regel nasen"} for i in range(1, 4)}
        bks2["open"] = {**mk(9, "Nasenspray Y", "cShop"), "locked": False}
        self.assertEqual(len(am.learn_suggestions(bks2, {})), 1)

    def test_multi_item_bookings_do_not_train(self):
        b = mk(1, "Nasenspray", "cG")
        b["amazon"]["parts"].append({"title": "Etwas anderes", "amount": -1.0})
        bks = {"a": b, "b": {**b}, "c": {**b}, "open": {**mk(9, "Nasenspray Y", "cShop"), "locked": False}}
        self.assertEqual(am.learn_suggestions(bks, {}), [])


class WiringTests(unittest.TestCase):
    def test_groups_save_merges_and_dialog_hides_assigned(self):
        init = (base / "__init__.py").read_text(encoding="utf-8")
        self.assertIn('mapping = dict(store.settings.get("amazon_groups") or {})', init)
        self.assertIn("mapping.pop(group, None)", init)
        js = (base / "frontend" / "panel.js").read_text(encoding="utf-8")
        self.assertIn("all.filter((g) => !g.kategorie)", js)
        self.assertIn("do_amazon_groups_toggle", js)

    def test_services_registered(self):
        init = (base / "__init__.py").read_text(encoding="utf-8")
        for svc in ("amazon_groups", "set_amazon_groups", "amazon_learn", "add_amazon_rules"):
            self.assertIn(f'"{svc}": vol.Schema', init)
            self.assertIn(f'"{svc}": ({svc}, SupportsResponse.', init)
            self.assertIn(f"{svc}:", (base / "services.yaml").read_text(encoding="utf-8"))
            for name in ("strings.json", "translations/en.json", "translations/de.json"):
                self.assertIn(f'"{svc}"', (base / name).read_text(encoding="utf-8"))

    def test_groups_are_synced_on_load_and_restore(self):
        src = (base / "store.py").read_text(encoding="utf-8")
        self.assertGreaterEqual(src.count("self.sync_amazon_groups()"), 2)





class GroupExamplesTests(unittest.TestCase):
    def test_group_overview_lists_example_items(self):
        orders = {"o1": {"items": [{"title": f"Artikel {i}", "group": "Kitchen", "status": ""} for i in range(15)]
                         + [{"title": "Artikel 0", "group": "Kitchen", "status": ""}, {"title": "Weg", "group": "Kitchen", "status": "Cancelled"}]}}
        out = am.group_overview(orders, {}, {}, {})
        self.assertEqual(out[0]["artikel"], 16)
        self.assertEqual(len(out[0]["beispiele"]), 12)
        self.assertEqual(out[0]["beispiele"][0], "Artikel 0")
        self.assertEqual(out[0]["weitere"], 3)
        self.assertNotIn("Weg", out[0]["beispiele"])


if __name__ == "__main__":
    unittest.main()
