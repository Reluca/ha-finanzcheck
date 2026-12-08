"""Regeln verständlich machen (Aufgabe T-125): Trefferliste, Regelübersicht und Erklärung am Umsatz.

Start: python -X utf8 -I tests/test_t125_rules.py
Erfundene Daten. Die Trefferliste muss mit "Regeln neu anwenden" (reclassify_plan) übereinstimmen.
"""

import importlib.util
import pathlib
import sys
import time
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fci125")
pkg.__path__ = [str(base)]
sys.modules["fci125"] = pkg
for name in ("const", "migrations", "rhythm", "bookings"):
    spec = importlib.util.spec_from_file_location(f"fci125.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fci125.{name}"] = mod
    spec.loader.exec_module(mod)
bk = sys.modules["fci125.bookings"]


def b(i, cp="", pu="", amount=-10.0, day=10, **kw):
    x = {"date": f"2026-03-{day:02d}", "valuta": f"2026-03-{day:02d}", "amount": amount, "type": "Basislastschrift", "counterparty": cp, "purpose": pu,
         "iban": None, "key": f"k{i}", "category": None, "item": None, "kind": "normal", "account": None, "rule": None}
    x.update(kw)
    return x


def rule(pattern, category="c_food", **kw):
    return {"archived": False, "pattern": pattern, "category": category, **kw}


CATS = {"c_food": "Lebensmittel", "c_shop": "Online-Shopping", "c_pet": "Haustier", "c_other": "Sonstiges"}


def find_cat(name):
    for k, v in CATS.items():
        if bk.fold(v) == bk.fold(name or ""):
            return k
    return "c_std_" + bk.fold(name or "").replace(" ", "_") if name else None


def settle(bks, items, rules):
    """Zuordnung nach den heutigen Regeln herstellen (wie ein früheres "Regeln neu anwenden")."""
    bk.reclassify(bks, items, {}, rules, find_cat)


def plan_ids(bks, items, rules):
    return {x["id"] for x in bk.reclassify_plan(bks, items, {}, rules, find_cat)}


def make(n=120):
    bks = {}
    names = ["Edeka Markt", "REWE", "PayPal Europe", "Fressnapf", "Amazon", "Tankstelle Aral", "Unbekannt GmbH", "Dm Drogerie"]
    purposes = ["Einkauf", "Zahlung Fressnapf", "Edeka Gutschein", "Rechnung 4711", "Retoure Amazon", "PayPal Ihre Zahlung", ""]
    for i in range(n):
        bks[f"b{i}"] = b(i, names[i % len(names)], purposes[(i * 3) % len(purposes)], amount=-(5 + i % 17) if i % 9 else 12.5, day=1 + i % 28)
    return bks


class Treffer(unittest.TestCase):
    def setUp(self):
        self.items = {}
        self.rules = {"r1": rule("edeka"), "r2": rule("paypal", "c_shop", pattern_in="counterparty"), "r3": rule("fressnapf", "c_pet")}
        self.bks = make()
        settle(self.bks, self.items, self.rules)

    def test_stimmt_mit_regeln_neu_anwenden_ueberein(self):
        drafts = [
            ({"pattern": "rewe", "category": "c_other"}, None),
            ({"pattern": "amazon|dm", "category": "c_shop"}, None),
            ({"pattern": "zahlung", "pattern_in": "purpose", "category": "c_other"}, None),
            ({"pattern": "markt", "category": "c_other", "sign": "out", "not_pattern": "edeka", "not_in": "counterparty"}, None),
            ({"pattern": "unbekannt", "and_pattern": "rechnung", "and_in": "purpose", "category": "c_pet"}, None),
            ({"pattern": "fressnapf", "category": "c_other"}, "r3"),     # bearbeiten: ersetzt Regel 3
            ({"pattern": "edeka", "pattern_in": "counterparty", "category": "c_other"}, "r1"),
            ({"pattern": "a", "category": "c_other"}, None),              # sehr breit
        ]
        for draft, rid in drafts:
            pre = bk.rule_preview(self.bks, self.items, {}, self.rules, draft, rid, limit=25, find_category=find_cat)
            rules_after = dict(self.rules)
            if rid:
                rules_after[rid] = {**rules_after[rid], **draft}
            else:
                rules_after["neu"] = {"archived": False, **draft}
            plan = plan_ids(self.bks, self.items, rules_after)
            self.assertEqual(pre["changes"] + pre["released"], len(plan), draft)  # Umsätze, die die neue Fassung nicht mehr trifft, kommen als "released" dazu
            if pre["total"] <= 25 and not pre["released"]:
                ex = {e["id"] for e in pre["examples"] if e["state"] == "change"}
                self.assertEqual(ex, plan, draft)
            self.assertEqual(pre["total"], pre["applies"] + pre["shadowed"] + pre["locked"], draft)
            self.assertEqual(pre["applies"], pre["changes"] + pre["same"], draft)

    def test_bearbeiten_meldet_freiwerdende_umsaetze(self):
        # "edeka" nur noch in der Gegenseite: Umsätze, die bisher über den Verwendungszweck zugeordnet waren, ändern sich bei der Neuanwendung
        pre = bk.rule_preview(self.bks, self.items, {}, self.rules, {"pattern": "edeka", "pattern_in": "counterparty"}, "r1", find_category=find_cat)
        self.assertGreater(pre["released"], 0)
        self.assertEqual(bk.rule_preview(self.bks, self.items, {}, self.rules, {"pattern": "rewe"}, None, find_category=find_cat)["released"], 0)  # neue Regel: nichts wird frei

    def test_neue_regel_hinter_den_anderen_wird_verdeckt(self):
        pre = bk.rule_preview(self.bks, self.items, {}, self.rules, {"pattern": "edeka", "category": "c_other"})
        self.assertGreater(pre["total"], 0)
        self.assertEqual(pre["applies"], 0)
        self.assertTrue(pre["never"])
        self.assertEqual(pre["shadow_by"][0]["pattern"], "edeka")
        self.assertEqual(pre["shadow_by"][0]["nr"], 1)
        self.assertEqual(pre["shadow_by"][0]["count"], pre["shadowed"])
        self.assertTrue(all(e["state"] == "shadowed" and e["by"]["pattern"] == "edeka" for e in pre["examples"]))

    def test_bearbeiten_ersetzt_an_gleicher_stelle(self):
        # Regel 1 "edeka" wird zu "rewe": greift nun vor den Regeln 2 und 3
        pre = bk.rule_preview(self.bks, self.items, {}, self.rules, {"pattern": "rewe", "category": "c_other"}, "r1", limit=25)
        self.assertFalse(pre["never"])
        self.assertGreater(pre["applies"], 0)

    def test_von_hand_gesetzte_bleiben_unberuehrt(self):
        self.bks["b1"].update(category="c_shop", locked=True, rule=None, counterparty="REWE")
        pre = bk.rule_preview(self.bks, self.items, {}, self.rules, {"pattern": "rewe", "category": "c_other"}, limit=25)
        self.assertEqual(pre["locked"], 1)
        self.assertEqual(pre["other"], 1 + 0)  # die Hand-Zuordnung weicht ab (Warnung zählt sie)
        self.assertTrue(any(e["state"] == "locked" for e in pre["examples"]))
        self.assertNotIn("b1", {x["id"] for x in bk.reclassify_plan(self.bks, self.items, {}, {**self.rules, "n": rule("rewe", "c_other")}, find_cat)})

    def test_warnung_bei_vielen_anders_zugeordneten(self):
        bks = {f"x{i}": b(i, "Meier GmbH", category="c_food", rule="Regel meier") for i in range(8)}
        bks["y"] = b(99, "Meier GmbH", category="c_pet", locked=True)
        rules = {"r": rule("meier", "c_food")}
        pre = bk.rule_preview(bks, {}, {}, rules, {"pattern": "meier", "category": "c_other"}, "r", limit=3)
        self.assertEqual(pre["total"], 9)
        self.assertEqual(pre["other"], 9)
        self.assertTrue(pre["warn_many"])
        self.assertEqual(len(pre["examples"]), 3)
        self.assertTrue(pre["truncated"])
        few = bk.rule_preview({"x": bks["x0"]}, {}, {}, rules, {"pattern": "meier", "category": "c_other"}, "r")
        self.assertFalse(few["warn_many"])  # ein einzelner Treffer ist keine Warnung
        std = {f"s{i}": b(i, "Meier GmbH", category="c_food", rule="Standard Lebensmittel") for i in range(8)}
        self.assertEqual(bk.rule_preview(std, {}, {}, {}, {"pattern": "meier", "category": "c_other"})["other"], 0)  # Standardregel zu ersetzen ist der Zweck der Regel

    def test_kein_treffer_und_leerer_suchtext(self):
        pre = bk.rule_preview(self.bks, self.items, {}, self.rules, {"pattern": "gibtesnicht", "category": "c_other"})
        self.assertTrue(pre["no_hit"] and not pre["never"] and pre["examples"] == [])
        self.assertTrue(bk.rule_preview(self.bks, self.items, {}, self.rules, {"pattern": " | ", "category": "c_other"})["empty"])

    def test_richtung_und_posten_vorrang(self):
        items = {"i1": {"name": "Netflix Abo", "category": "c_other", "direction": "expense", "extra": {}, "amounts": [{"from": "2026-01", "amount": 12.99}]}}
        bks = {"n": b(1, "Netflix International", "Abo", amount=-12.99, day=5)}
        # Regel (nicht "erst nach Fixposten") steht vor dem Fixposten und gilt
        pre = bk.rule_preview(bks, items, {}, {}, {"pattern": "netflix", "category": "c_shop"})
        self.assertEqual((pre["applies"], pre["shadowed"]), (1, 0))
        # als "erst nach Fixposten" verdeckt der Posten die Regel
        pre = bk.rule_preview(bks, items, {}, {}, {"pattern": "netflix", "category": "c_shop", "fallback": True})
        self.assertEqual((pre["applies"], pre["shadowed"]), (0, 1))
        self.assertEqual(pre["shadow_by"][0]["name"], "Netflix Abo")
        # falsche Richtung trifft nicht
        self.assertEqual(bk.rule_preview(bks, items, {}, {}, {"pattern": "netflix", "category": "c_shop", "sign": "in"})["total"], 0)

    def test_bleibt_bei_vielen_umsaetzen_fluessig(self):
        big = {f"b{i}": b(i, f"Haendler {i % 400}", f"Zahlung {i}", amount=-(i % 50) - 1, day=1 + i % 28) for i in range(6000)}
        rules = {f"r{i}": rule(f"haendler {i}", "c_food") for i in range(60)}
        t0 = time.perf_counter()
        pre = bk.rule_preview(big, {}, {}, rules, {"pattern": "haendler 1", "category": "c_other"}, limit=8)
        dt = time.perf_counter() - t0
        self.assertGreater(pre["total"], 0)
        self.assertEqual(len(pre["examples"]), 8)
        self.assertLess(dt, 3.0, f"{dt:.2f} s")
        t0 = time.perf_counter()
        ov = bk.rules_overview(big, {}, rules)
        self.assertLess(time.perf_counter() - t0, 6.0)
        self.assertEqual(len(ov), 60)

    def test_limit_wird_begrenzt(self):
        pre = bk.rule_preview(self.bks, self.items, {}, self.rules, {"pattern": "a", "category": "c_other"}, limit=500)
        self.assertEqual(pre["limit"], bk.PREVIEW_MAX_EXAMPLES)
        self.assertLessEqual(len(pre["examples"]), bk.PREVIEW_MAX_EXAMPLES)


class Uebersicht(unittest.TestCase):
    def test_nie_erreicht_und_ohne_treffer(self):
        rules = {"a": rule("edeka"), "b": rule("edeka markt", "c_other"), "c": rule("gibtesnicht"), "d": rule("rewe", archived=True)}
        bks = {"1": b(1, "Edeka Markt"), "2": b(2, "Edeka Nord"), "3": b(3, "Rewe")}
        ov = bk.rules_overview(bks, {}, rules)
        self.assertEqual(set(ov), {"a", "b", "c"})  # archivierte fehlen
        self.assertEqual((ov["a"]["hits"], ov["a"]["wins"], ov["a"]["status"]), (2, 2, "ok"))
        self.assertEqual((ov["b"]["hits"], ov["b"]["wins"], ov["b"]["status"]), (1, 0, "never"))
        self.assertEqual(ov["b"]["by"]["pattern"], "edeka")
        self.assertEqual(ov["b"]["by"]["nr"], 1)
        self.assertEqual((ov["c"]["hits"], ov["c"]["status"]), (0, "nohit"))

    def test_fallbackregel_hinter_fixposten(self):
        items = {"i1": {"name": "Netflix Abo", "category": "c_other", "direction": "expense", "extra": {}, "amounts": [{"from": "2026-01", "amount": 12.99}]}}
        rules = {"a": rule("netflix", fallback=True), "b": rule("spotify", fallback=True)}
        bks = {"1": b(1, "Netflix", "Abo", amount=-12.99), "2": b(2, "Spotify")}
        ov = bk.rules_overview(bks, items, rules)
        self.assertEqual(ov["a"]["status"], "never")
        self.assertEqual(ov["a"]["by"]["name"], "Netflix Abo")
        self.assertEqual(ov["b"]["status"], "ok")

    def test_stimmt_mit_classify_ueberein(self):
        rules = {"a": rule("a"), "b": rule("b", "c_other"), "c": rule("c", "c_pet", fallback=True)}
        bks = {f"{i}": b(i, t) for i, t in enumerate(["abc", "bc", "c", "x", "ab", "cc"])}
        ov = bk.rules_overview(bks, {}, rules)
        wins = {rid: sum(1 for x in bks.values() if bk.classify(x, {}, {}, rules)["rule"] == f"Regel {r['pattern']}") for rid, r in rules.items()}
        self.assertEqual({rid: o["wins"] for rid, o in ov.items()}, wins)


class Erklaerung(unittest.TestCase):
    def test_regel_mit_getroffenem_text(self):
        rules = {"r1": rule("edeka|rewe", "c_food", and_pattern="markt", and_in="counterparty", pattern_in="both")}
        x = b(1, "EDEKA Markt Süd", "Einkauf vom 3.3.")
        e = bk.explain_booking(x, {}, {}, rules)
        self.assertEqual(e["source"], "rule")
        self.assertEqual(e["rule"]["nr"], 1)
        self.assertEqual(e["matched"]["main"], [{"term": "edeka", "in": ["counterparty"]}])  # rewe kommt nicht vor
        self.assertEqual(e["matched"]["and"], [{"term": "markt", "in": ["counterparty"]}])
        self.assertFalse(e["locked"])

    def test_text_im_verwendungszweck_und_ueber_beide_hinweg(self):
        rules = {"r": rule("fressnapf")}
        e = bk.explain_booking(b(1, "PayPal", "Zahlung Fressnapf"), {}, {}, rules)
        self.assertEqual(e["matched"]["main"], [{"term": "fressnapf", "in": ["purpose"]}])
        rules = {"r": rule("paypal zahlung")}
        e = bk.explain_booking(b(1, "PayPal", "Zahlung 4711"), {}, {}, rules)
        self.assertEqual(e["matched"]["main"], [{"term": "paypal zahlung", "in": ["both"]}])  # nur zusammen (Gegenseite plus Zweck)

    def test_posten_nach_vertragsnummer_namen_und_woertern(self):
        items = {
            "v": {"name": "Hausrat", "category": "c_other", "direction": "expense", "extra": {"Vertragsnummer": "AB-123456"}, "amounts": [{"from": "2026-01", "amount": 30.0}]},
            "n": {"name": "Netflix", "category": "c_other", "direction": "expense", "extra": {}, "amounts": [{"from": "2026-01", "amount": 12.99}]},
            "w": {"name": "Wasserversorgung Stadtwerke", "category": "c_other", "direction": "expense", "extra": {}, "amounts": [{"from": "2026-01", "amount": 40.0}]},
        }
        e = bk.explain_booking(b(1, "Versicherung", "Vertrag AB 123456", amount=-31.0), items, {}, {})
        self.assertEqual((e["source"], e["item"]["how"], e["item"]["value"]), ("item", "contract", "ab123456"))
        e = bk.explain_booking(b(2, "Netflix International", "", amount=-9.0), items, {}, {})
        self.assertEqual((e["item"]["id"], e["item"]["how"]), ("n", "name"))
        e = bk.explain_booking(b(3, "Wasserversorgung eG", "Abschlag", amount=-41.0), items, {}, {})
        self.assertEqual(e["item"]["id"], "w")
        self.assertEqual(e["item"]["how"], "words")
        self.assertIn("wasserversorgung", e["item"]["words"])
        self.assertTrue(e["item"]["close"])
        self.assertEqual(e["item"]["plan"], 40.0)
        self.assertEqual(e["item"]["amount"], 41.0)

    def test_standardregel_eigenes_konto_und_nichts(self):
        e = bk.explain_booking(b(1, "Edeka Markt"), {}, {}, {})
        self.assertEqual((e["source"], e["default"]), ("default", "Lebensmittel"))
        accounts = {"a1": {"name": "Spar", "number": "DE89 3704 0044 0532 0130 00"}}
        e = bk.explain_booking(b(2, "Anna", "Umbuchung", iban="DE89370400440532013000"), {}, accounts, {})
        self.assertEqual(e["source"], "transfer")
        e = bk.explain_booking(b(3, "Unbekannt GmbH", ""), {}, {}, {})
        self.assertEqual(e["source"], "none")

    def test_von_hand_und_abweichung_von_heute(self):
        rules = {"r": rule("edeka", "c_food")}
        x = b(1, "Edeka", category="c_pet", locked=True)
        e = bk.explain_booking(x, {}, {}, rules)
        self.assertTrue(e["locked"])
        self.assertEqual(e["source"], "rule")  # heute würde die Regel gelten, der Umsatz bleibt aber von Hand
        self.assertFalse(e["matches_stored"])
        y = b(2, "Edeka", category="c_food", rule="Regel edeka")
        self.assertTrue(bk.explain_booking(y, {}, {}, rules)["matches_stored"])


class Verdrahtung(unittest.TestCase):
    def test_dienste_registriert(self):
        init = (base / "__init__.py").read_text(encoding="utf-8")
        for svc in ("preview_rule", "get_rule_overview", "explain_booking"):
            self.assertIn(f'"{svc}": (', init, svc)
            self.assertIn(f'"{svc}": vol.Schema(', init, svc)
            self.assertIn(f"\n{svc}:\n", (base / "services.yaml").read_text(encoding="utf-8"), svc)

    def test_classify_nutzt_gemeinsame_funktion(self):
        src = (base / "bookings.py").read_text(encoding="utf-8")
        self.assertGreaterEqual(src.count("_first_rule("), 5)


if __name__ == "__main__":
    unittest.main()
