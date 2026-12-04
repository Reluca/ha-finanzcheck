"""Test der Regel-Reihenfolge (Aufgabe T-004).

Start: python -X utf8 -I tests/test_rules.py
Prüft mit dem echten FinanzStore (Attrappen für Home Assistant): Regeln lassen sich nach oben/unten schieben, archivierte bleiben an
ihrem Platz, die Reihenfolge entscheidet bei überlappenden Regeln, Dienst und Panel sind verdrahtet.
"""

import importlib.util
import pathlib
import sys
import types
import unittest
from unittest.mock import MagicMock

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"


class _Stub(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        value = MagicMock(name=f"{self.__name__}.{name}")
        setattr(self, name, value)
        return value


class _Finder:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in ("homeassistant", "voluptuous"):
            return importlib.util.spec_from_loader(name, self)
        return None

    def create_module(self, spec):
        m = _Stub(spec.name)
        m.__path__ = []
        return m

    def exec_module(self, module):
        pass


sys.meta_path.insert(0, _Finder())
pkg = types.ModuleType("fci")
pkg.__path__ = [str(base)]
sys.modules["fci"] = pkg
for name in ("const", "migrations", "rhythm", "bookings", "store"):
    spec = importlib.util.spec_from_file_location(f"fci.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fci.{name}"] = mod
    spec.loader.exec_module(mod)
bk = sys.modules["fci.bookings"]
FinanzStore = sys.modules["fci.store"].FinanzStore




def new_store():
    s = FinanzStore(MagicMock())
    s._store = MagicMock()
    return s


def b(**kw):
    base_ = {"date": "2026-03-10", "valuta": "2026-03-10", "amount": -10.0, "type": "Basislastschrift", "counterparty": "", "purpose": "", "iban": None, "key": "k"}
    base_.update(kw)
    return base_


class Reihenfolge(unittest.TestCase):
    def setUp(self):
        self.s = new_store()
        self.a = self.s.add_rule(pattern="markt", category="cat:a")
        self.b = self.s.add_rule(pattern="edeka markt", category="cat:b")
        self.c = self.s.add_rule(pattern="tank", category="cat:c")

    def order(self):
        return list(self.s.rules)

    def test_hoch_und_runter(self):
        self.assertTrue(self.s.move_rule(self.b, "up"))
        self.assertEqual(self.order(), [self.b, self.a, self.c])
        self.assertTrue(self.s.move_rule(self.b, "down"))
        self.assertTrue(self.s.move_rule(self.b, "down"))
        self.assertEqual(self.order(), [self.a, self.c, self.b])

    def test_am_rand_nichts_zu_tun(self):
        self.assertFalse(self.s.move_rule(self.a, "up"))
        self.assertFalse(self.s.move_rule(self.c, "down"))
        self.assertEqual(self.order(), [self.a, self.b, self.c])

    def test_archivierte_bleiben_an_ihrer_stelle(self):
        self.s.update_rule(self.b, archived=True)
        self.assertTrue(self.s.move_rule(self.c, "up"))  # tauscht mit a, nicht mit der archivierten b
        self.assertEqual(self.order(), [self.c, self.b, self.a])
        self.assertTrue(self.s.rules[self.b]["archived"])
        with self.assertRaises(KeyError):
            self.s.move_rule(self.b, "up")  # archivierte lassen sich nicht schieben

    def test_fehler(self):
        with self.assertRaises(KeyError):
            self.s.move_rule("gibt-es-nicht", "up")
        with self.assertRaises(ValueError):
            self.s.move_rule(self.a, "sideways")
        self.assertEqual(self.order(), [self.a, self.b, self.c])

    def test_inhalt_und_speichern(self):
        before = {k: dict(v) for k, v in self.s.rules.items()}
        self.s._store.async_delay_save.reset_mock()
        self.s.move_rule(self.c, "up")
        self.assertEqual({k: dict(v) for k, v in self.s.rules.items()}, before)  # nur die Reihenfolge ändert sich
        self.assertEqual(self.s._as_dict()["rules"].keys().__iter__().__next__(), self.a)

    def test_reihenfolge_entscheidet_bei_ueberlappung(self):
        rules = {k: self.s.rules[k] for k in self.order()}
        cl = lambda: bk.classify(b(counterparty="EDEKA Markt"), {}, {}, self.s.rules)["category"]  # noqa: E731
        self.assertEqual(cl(), "cat:a")  # "markt" steht vorn
        self.s.move_rule(self.b, "up")
        self.assertEqual(cl(), "cat:b")  # jetzt gewinnt "edeka markt"
        self.assertEqual(len(rules), 3)

    def test_reihenfolge_bleibt_nach_neuladen(self):
        import json
        self.s.move_rule(self.c, "up")
        data = json.loads(json.dumps(self.s._as_dict()))  # wie das Speichern/Laden als JSON
        self.assertEqual(list(data["rules"]), [self.a, self.c, self.b])


class Vorschlag(unittest.TestCase):
    """T-005: Regelvorschlag nach einer manuellen Zuordnung."""

    def bookings(self):
        return {
            "b1": b(key="1", counterparty="EDEKA Markt Musterstadt", category="cat:x", locked=True, date="2026-11-10"),
            "b2": b(key="2", counterparty="Edeka Markt Musterstadt", category="cat:y", date="2026-11-12"),
            "b3": b(key="3", counterparty="EDEKA Markt Musterstadt", category="cat:z", locked=True, date="2026-11-14"),  # von Hand: bleibt
            "b4": b(key="4", counterparty="Edeka Erstattung", amount=5.0, date="2026-11-15"),  # Einnahme: andere Richtung
            "b5": b(key="5", counterparty="Tankstelle", category="cat:t", date="2026-11-16"),
            "b6": b(key="6", counterparty="Edeka Markt Musterstadt", category="cat:x", date="2026-11-17"),  # schon gleich
            "b7": b(key="7", counterparty="Edeka Markt Musterstadt", date="2026-11-18"),  # ohne Zuordnung
        }

    def test_vorschlag_mit_zaehlung(self):
        s = bk.suggest_rule(self.bookings(), {}, "b1")
        self.assertEqual((s["pattern"], s["category"], s["item"], s["sign"]), ("edeka markt musterstadt", "cat:x", None, "out"))
        self.assertEqual((s["aehnliche"], s["aenderbar"]), (4, 2))  # ähnlich: b2, b3, b6, b7 (b4 ist eine Einnahme); änderbar: b2 und b7
        self.assertEqual([x["date"] for x in s["beispiele"]], ["2026-11-18", "2026-11-12"])  # neueste zuerst, b3 ist von Hand gesetzt

    def test_kein_vorschlag(self):
        bks = self.bookings()
        self.assertIsNone(bk.suggest_rule(bks, {}, "b7"))  # ohne Zuordnung
        self.assertIsNone(bk.suggest_rule(bks, {}, "gibt-es-nicht"))
        self.assertIsNone(bk.suggest_rule(bks, {}, "b5"))  # keine weiteren Umsätze der Tankstelle
        bks["b1"]["counterparty"] = "DB"
        self.assertIsNone(bk.suggest_rule(bks, {}, "b1"))  # Gegenseite zu kurz
        bks["b1"].update(counterparty="EDEKA Markt Musterstadt", kind="transfer")
        self.assertIsNone(bk.suggest_rule(bks, {}, "b1"))  # Umbuchung

    def test_vorhandene_regel_unterdrueckt_vorschlag(self):
        bks = self.bookings()
        same = {"r1": {"pattern": "Rewe|Edeka Markt Musterstadt", "category": "cat:x", "archived": False}}
        self.assertIsNone(bk.suggest_rule(bks, same, "b1"))
        other = {"r1": {"pattern": "edeka markt musterstadt", "category": "cat:q", "archived": False}}
        self.assertIsNotNone(bk.suggest_rule(bks, other, "b1"))  # andere Zuordnung: Vorschlag bleibt
        archived = {"r1": {"pattern": "edeka markt musterstadt", "category": "cat:x", "archived": True}}
        self.assertIsNotNone(bk.suggest_rule(bks, archived, "b1"))

    def test_alle_schon_gleich(self):
        bks = {"a": b(key="a", counterparty="Stadtwerke Beispiel", category="cat:e", locked=True), "c": b(key="c", counterparty="Stadtwerke Beispiel", category="cat:e")}
        s = bk.suggest_rule(bks, {}, "a")
        self.assertEqual((s["aehnliche"], s["aenderbar"], s["beispiele"]), (1, 0, []))

    def test_fixposten_als_ziel(self):
        bks = {"a": b(key="a", counterparty="Stadtwerke Beispiel", item="i1", locked=True), "c": b(key="c", counterparty="Stadtwerke Beispiel")}
        s = bk.suggest_rule(bks, {}, "a")
        self.assertEqual((s["item"], s["category"], s["aenderbar"]), ("i1", None, 1))

    def test_vorschlag_aendert_nichts(self):
        bks = self.bookings()
        import copy
        before = copy.deepcopy(bks)
        bk.suggest_rule(bks, {}, "b1")
        self.assertEqual(bks, before)

    def test_verdrahtung(self):
        init = (base / "__init__.py").read_text(encoding="utf-8")
        self.assertIn('"suggest_rule": (suggest_rule, SupportsResponse.ONLY)', init)
        self.assertRegex((base / "services.yaml").read_text(encoding="utf-8"), r"(?m)^suggest_rule:")
        js = (base / "frontend" / "panel.js").read_text(encoding="utf-8")
        self.assertEqual(js.count("this.offerRule("), 3)  # Liste, neue Kategorie, Umsatz bearbeiten
        for needle in ("do_rule_suggest()", "suggestHtml(s)", '"suggest_rule"', "() => this.do_rules_apply()"):
            self.assertIn(needle, js)


class Verdrahtung(unittest.TestCase):
    def test_dienst_und_panel(self):
        init = (base / "__init__.py").read_text(encoding="utf-8")
        self.assertIn('"move_rule": (move_rule,', init)
        self.assertIn('vol.In(["up", "down"])', init)
        self.assertRegex((base / "services.yaml").read_text(encoding="utf-8"), r"(?m)^move_rule:")
        js = (base / "frontend" / "panel.js").read_text(encoding="utf-8")
        for needle in ('do_rule_up(id)', 'do_rule_down(id)', '"move_rule"', 'ruleChip(b)', 'btn("▲ Hoch", "rule-up"', 'btn("▼ Runter", "rule-down"'):
            self.assertIn(needle, js)

    def test_herkunft_der_zuordnung(self):
        """Der Umsatz merkt sich, welche Regel ihn zugeordnet hat (Anzeige im Panel)."""
        rules = {"r1": {"pattern": "edeka", "category": "cat:x", "archived": False}}
        self.assertEqual(bk.classify(b(counterparty="Edeka Markt"), {}, {}, rules)["rule"], "Regel edeka")
        self.assertEqual(bk.classify(b(counterparty="Edeka Markt"), {}, {}, {})["rule"], "Standard Lebensmittel")
        self.assertEqual(bk.classify(b(counterparty="Unbekannt AG"), {}, {}, {})["rule"], "keine Regel")


if __name__ == "__main__":
    unittest.main()
