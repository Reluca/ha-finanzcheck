"""Regeln: Suchen in, UND, Ausschluss und Richtung (Aufgabe T-124).

Start: python -X utf8 -I tests/test_t124_rules.py
Prüft mit erfundenen Daten: Suchbereich je Feld, UND-Text, Ausschluss (auch mit |), Umlaute/Groß-Klein, Altregeln ohne die neuen Felder
verhalten sich wie vor dem Update (Vergleich mit der früheren Prüfung), Reihenfolge/Rückfall/Fixposten/Handzuordnung unverändert,
Speicher (Bereinigung), Export und Wiederherstellung, Neuanwendung und Import, Verdrahtung in Dienst, Beschreibung und Panel.
"""

import importlib.util
import json
import pathlib
import re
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
pkg = types.ModuleType("fci124")
pkg.__path__ = [str(base)]
sys.modules["fci124"] = pkg
for name in ("const", "migrations", "rhythm", "bookings", "store", "dataexport", "restore"):
    spec = importlib.util.spec_from_file_location(f"fci124.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fci124.{name}"] = mod
    spec.loader.exec_module(mod)
bk = sys.modules["fci124.bookings"]
FinanzStore = sys.modules["fci124.store"].FinanzStore
dataexport = sys.modules["fci124.dataexport"]
restore = sys.modules["fci124.restore"]


def new_store():
    s = FinanzStore(MagicMock())
    s._store = MagicMock()
    return s


def b(**kw):
    x = {"date": "2026-03-10", "valuta": "2026-03-10", "amount": -10.0, "type": "Basislastschrift", "counterparty": "", "purpose": "", "iban": None, "key": "k"}
    x.update(kw)
    return x


def hit(rule, **kw):
    return bk._rule_hits({"archived": False, "category": "cat:x", **rule}, b(**kw))


def old_hits(rule, text):
    """Die Prüfung vor T-124 (zum Vergleich): Muster mit | in Gegenseite und Verwendungszweck zusammen."""
    parts = [bk.fold(p) for p in (rule.get("pattern") or "").split("|")]
    return any(p and re.search(re.escape(p), text) for p in parts)


class SuchenIn(unittest.TestCase):
    def test_standard_ist_beides(self):
        self.assertTrue(hit({"pattern": "meier"}, counterparty="Meier GmbH"))
        self.assertTrue(hit({"pattern": "meier"}, counterparty="Bank", purpose="Rechnung Meier"))
        self.assertTrue(hit({"pattern": "meier", "pattern_in": "both"}, purpose="Rechnung Meier"))
        self.assertTrue(hit({"pattern": "meier", "pattern_in": "unbekannt"}, purpose="Rechnung Meier"))  # unbekannter Wert gilt als beides

    def test_nur_gegenseite(self):
        r = {"pattern": "meier", "pattern_in": "counterparty"}
        self.assertTrue(hit(r, counterparty="Meier GmbH", purpose="Rechnung"))
        self.assertFalse(hit(r, counterparty="Bank", purpose="Rechnung Meier"))

    def test_nur_verwendungszweck(self):
        r = {"pattern": "meier", "pattern_in": "purpose"}
        self.assertTrue(hit(r, counterparty="Bank", purpose="Rechnung Meier"))
        self.assertFalse(hit(r, counterparty="Meier GmbH", purpose="Rechnung"))

    def test_umlaute_und_gross_klein(self):
        self.assertTrue(hit({"pattern": "müller", "pattern_in": "counterparty"}, counterparty="MÜLLER & Söhne"))
        self.assertTrue(hit({"pattern": "MULLER", "pattern_in": "purpose"}, purpose="Zahlung an Müller"))

    def test_oder_mit_senkrechtstrich(self):
        r = {"pattern": "rewe|edeka", "pattern_in": "counterparty"}
        self.assertTrue(hit(r, counterparty="EDEKA Markt"))
        self.assertTrue(hit(r, counterparty="Rewe"))
        self.assertFalse(hit(r, purpose="Edeka"))

    def test_leere_felder(self):
        self.assertFalse(hit({"pattern": "x", "pattern_in": "counterparty"}, counterparty=None, purpose=None))
        self.assertFalse(hit({"pattern": "|", "pattern_in": "counterparty"}, counterparty="a"))
        self.assertFalse(hit({"pattern": "", "pattern_in": "counterparty"}, counterparty="a"))


class UndText(unittest.TestCase):
    R = {"pattern": "paypal", "pattern_in": "counterparty", "and_pattern": "fressnapf", "and_in": "purpose"}

    def test_beides_noetig(self):
        self.assertTrue(hit(self.R, counterparty="PayPal Europe", purpose="Fressnapf Bestellung 123"))
        self.assertFalse(hit(self.R, counterparty="PayPal Europe", purpose="Buchhandlung"))
        self.assertFalse(hit(self.R, counterparty="Fressnapf", purpose="Paypal"))  # beides am falschen Ort

    def test_alternativen_im_und_text(self):
        r = {"pattern": "paypal", "and_pattern": "fressnapf|zooplus"}
        self.assertTrue(hit(r, counterparty="PayPal", purpose="Zooplus AG"))
        self.assertTrue(hit(r, counterparty="PayPal", purpose="Fressnapf"))
        self.assertFalse(hit(r, counterparty="PayPal", purpose="Shop"))

    def test_alternativen_im_suchtext_und_und(self):
        r = {"pattern": "paypal|klarna", "and_pattern": "tier|haustier"}
        self.assertTrue(hit(r, counterparty="Klarna", purpose="Tierbedarf"))
        self.assertFalse(hit(r, counterparty="Klarna", purpose="Mode"))
        self.assertFalse(hit(r, counterparty="Bank", purpose="Tierbedarf"))

    def test_leerer_und_text_zaehlt_nicht(self):
        for r in ({"pattern": "paypal", "and_pattern": ""}, {"pattern": "paypal", "and_pattern": "|"}, {"pattern": "paypal", "and_pattern": None}):
            self.assertTrue(hit(r, counterparty="PayPal"))

    def test_und_text_standardbereich_ist_beides(self):
        r = {"pattern": "paypal", "pattern_in": "counterparty", "and_pattern": "fressnapf"}
        self.assertTrue(hit(r, counterparty="PayPal Fressnapf"))
        self.assertTrue(hit(r, counterparty="PayPal", purpose="Fressnapf"))


class Ausschluss(unittest.TestCase):
    def test_ausschluss_verhindert_treffer(self):
        r = {"pattern": "edeka", "not_pattern": "tankstelle"}
        self.assertTrue(hit(r, counterparty="Edeka Markt"))
        self.assertFalse(hit(r, counterparty="Edeka Tankstelle"))
        self.assertFalse(hit(r, counterparty="Edeka", purpose="Tankstelle Shop"))

    def test_mehrere_ausschluesse(self):
        r = {"pattern": "edeka", "not_pattern": "tankstelle|pfand"}
        self.assertFalse(hit(r, counterparty="Edeka", purpose="Pfand"))
        self.assertFalse(hit(r, counterparty="Edeka Tankstelle"))
        self.assertTrue(hit(r, counterparty="Edeka Frische"))

    def test_ausschluss_mit_eigenem_bereich(self):
        r = {"pattern": "edeka", "not_pattern": "tankstelle", "not_in": "purpose"}
        self.assertTrue(hit(r, counterparty="Edeka Tankstelle"))  # Ausschluss gilt nur im Verwendungszweck
        self.assertFalse(hit(r, counterparty="Edeka", purpose="Tankstelle"))

    def test_zusammen_mit_und_und_bereichen(self):
        r = {"pattern": "meier", "pattern_in": "counterparty", "and_pattern": "miete|nebenkosten", "and_in": "purpose", "not_pattern": "kaution", "not_in": "purpose"}
        self.assertTrue(hit(r, counterparty="Meier", purpose="Miete Mai"))
        self.assertFalse(hit(r, counterparty="Meier", purpose="Miete und Kaution"))
        self.assertFalse(hit(r, counterparty="Meier", purpose="Strom"))
        self.assertFalse(hit(r, counterparty="Bank", purpose="Miete Meier"))

    def test_leerer_ausschluss_zaehlt_nicht(self):
        for r in ({"pattern": "edeka", "not_pattern": ""}, {"pattern": "edeka", "not_pattern": " | "}, {"pattern": "edeka", "not_pattern": None}):
            self.assertTrue(hit(r, counterparty="Edeka Tankstelle"))

    def test_umlaute_im_ausschluss(self):
        self.assertFalse(hit({"pattern": "bäcker", "not_pattern": "BÜRO"}, counterparty="Baecker Nord", purpose="Buero Lieferung"))


class Altregeln(unittest.TestCase):
    """Regeln ohne die neuen Felder verhalten sich nach dem Update identisch."""

    TEXTE = [("EDEKA Markt", "Einkauf"), ("Bank", "Rechnung Meier Müller"), ("", ""), ("Tank-Stelle 24", "Karte 1234"), ("Rewe", None), (None, "Zahlung"),
             ("Meier", "Miete"), ("Dr. Böhm", "Größe XL"), ("ABC", "Edeka|Rewe"), ("a b", "c d")]
    MUSTER = ["edeka", "meier", "edeka|rewe", "müller", "tank stelle", "böhm|große", "", "|", " | edeka", "b c", "c d", "a b c"]

    def test_gleiche_treffer_wie_frueher(self):
        n = 0
        for cp, pu in self.TEXTE:
            bk_ = b(counterparty=cp, purpose=pu) if cp is not None else b(purpose=pu)
            if cp is None:
                bk_["counterparty"] = None
            if pu is None:
                bk_["purpose"] = None
            for m in self.MUSTER:
                rule = {"pattern": m}
                self.assertEqual(bk._rule_hits(rule, bk_), old_hits(rule, bk.text_of(bk_)), (cp, pu, m))
                n += 1
        self.assertGreater(n, 100)

    def test_einfacher_text_wird_weiter_akzeptiert(self):
        self.assertTrue(bk._rule_hits({"pattern": "edeka"}, "edeka markt"))

    def test_gespeicherte_altregel_klassifiziert_wie_frueher(self):
        rules = {"r1": {"pattern": "meier", "category": "cat:a", "sign": "out", "archived": False},
                 "r2": {"pattern": "bank", "category": "cat:b", "archived": False, "fallback": True}}
        c = bk.classify(b(counterparty="Bank", purpose="Rechnung Meier"), {}, {}, rules)
        self.assertEqual((c["category"], c["rule"]), ("cat:a", "Regel meier"))
        c = bk.classify(b(counterparty="Bank", purpose="Gehalt", amount=100.0), {}, {}, rules)
        self.assertEqual((c["category"], c["rule"]), ("cat:b", "Regel bank"))


class ReihenfolgeUnveraendert(unittest.TestCase):
    ITEMS = {"i1": {"name": "Meier Miete", "direction": "expense", "category": "cat:m", "archived": False, "extra": {}, "amounts": [{"amount": 500, "from": "2026-01"}]}}

    def test_erste_passende_regel_gilt(self):
        rules = {"r1": {"pattern": "meier", "pattern_in": "purpose", "category": "cat:a", "archived": False},
                 "r2": {"pattern": "meier", "category": "cat:b", "archived": False}}
        self.assertEqual(bk.classify(b(counterparty="Meier"), {}, {}, rules)["category"], "cat:b")  # r1 greift nicht (nur Verwendungszweck)
        self.assertEqual(bk.classify(b(counterparty="Meier", purpose="Meier"), {}, {}, rules)["category"], "cat:a")

    def test_ausschluss_laesst_naechste_regel_zum_zug(self):
        rules = {"r1": {"pattern": "edeka", "not_pattern": "tank", "category": "cat:a", "archived": False},
                 "r2": {"pattern": "edeka", "category": "cat:b", "archived": False}}
        self.assertEqual(bk.classify(b(counterparty="Edeka Tank"), {}, {}, rules)["category"], "cat:b")
        self.assertEqual(bk.classify(b(counterparty="Edeka"), {}, {}, rules)["category"], "cat:a")

    def test_richtung_gilt_weiter(self):
        rules = {"r1": {"pattern": "meier", "and_pattern": "miete", "sign": "in", "category": "cat:a", "archived": False}}
        self.assertEqual(bk.classify(b(counterparty="Meier", purpose="Miete", amount=-5.0), {}, {}, rules)["category"], None)
        self.assertEqual(bk.classify(b(counterparty="Meier", purpose="Miete", amount=5.0), {}, {}, rules)["category"], "cat:a")

    def test_rueckfallregel_erst_nach_fixposten(self):
        rules = {"r1": {"pattern": "meier", "and_pattern": "miete", "fallback": True, "category": "cat:fallback", "archived": False}}
        c = bk.classify(b(counterparty="Meier Miete", purpose="Meier Miete", amount=-500.0, date="2026-03-03"), self.ITEMS, {}, rules)
        self.assertEqual((c["item"], c["rule"]), ("i1", "Posten"))  # der Posten gewinnt
        c = bk.classify(b(counterparty="Meier", purpose="Miete Garage", amount=-45.0), {}, {}, rules)
        self.assertEqual((c["category"], c["rule"]), ("cat:fallback", "Regel meier"))
        c = bk.classify(b(counterparty="Meier", purpose="Strom", amount=-45.0), {}, {}, rules)
        self.assertNotEqual(c["rule"], "Regel meier")  # UND-Text fehlt: Rückfallregel greift nicht

    def test_nutzerregel_vor_standardregel(self):
        rules = {"r1": {"pattern": "edeka", "pattern_in": "purpose", "category": "cat:a", "archived": False}}
        c = bk.classify(b(counterparty="Edeka Markt"), {}, {}, rules)
        self.assertEqual(c["rule"], "Standard Lebensmittel")  # Regel greift nicht: Standardregel wie bisher
        c = bk.classify(b(counterparty="Bank", purpose="Edeka"), {}, {}, rules)
        self.assertEqual((c["category"], c["rule"]), ("cat:a", "Regel edeka"))

    def test_handzuordnung_bleibt_bei_neuanwendung(self):
        rules = {"r1": {"pattern": "edeka", "pattern_in": "counterparty", "category": "cat:a", "archived": False}}
        bookings = {"h": b(counterparty="Edeka", category="cat:hand", locked=True, key="h"), "o": b(counterparty="Edeka", category=None, key="o")}
        plan = bk.reclassify_plan(bookings, {}, {}, rules, lambda n: None)
        self.assertEqual([p["id"] for p in plan], ["o"])
        res = bk.reclassify(bookings, {}, {}, rules, lambda n: None)
        self.assertEqual(bookings["h"]["category"], "cat:hand")
        self.assertEqual((bookings["o"]["category"], res["geaendert"]), ("cat:a", 1))

    def test_neuanwendung_und_import_nutzen_neue_felder(self):
        rules = {"r1": {"pattern": "paypal", "pattern_in": "counterparty", "and_pattern": "fressnapf", "and_in": "purpose", "not_pattern": "retoure", "category": "cat:tier", "archived": False}}
        new = [b(counterparty="PayPal", purpose="Fressnapf 1", key="a"), b(counterparty="PayPal", purpose="Fressnapf Retoure", key="b"), b(counterparty="PayPal", purpose="Buch", key="c")]
        plan = bk.plan_import({}, new, {}, {}, rules, lambda n: None)
        cats = {x["key"]: x["category"] for x in plan["add"]}
        self.assertEqual(cats["a"], "cat:tier")
        self.assertNotEqual(cats["b"], "cat:tier")
        self.assertNotEqual(cats["c"], "cat:tier")


class Speicher(unittest.TestCase):
    def test_neue_regel_hat_standardbereich(self):
        s = new_store()
        rid = s.add_rule(pattern="edeka", category="cat:a")
        self.assertEqual(s.rules[rid]["pattern_in"], "both")
        for k in ("and_pattern", "and_in", "not_pattern", "not_in"):
            self.assertNotIn(k, s.rules[rid])

    def test_felder_werden_gespeichert_und_bereinigt(self):
        s = new_store()
        rid = s.add_rule(pattern="paypal", pattern_in="counterparty", and_pattern=" fressnapf ", and_in="purpose", not_pattern="retoure", category="cat:a")
        r = s.rules[rid]
        self.assertEqual((r["pattern_in"], r["and_pattern"], r["and_in"], r["not_pattern"], r["not_in"]), ("counterparty", "fressnapf", "purpose", "retoure", "both"))
        s.update_rule(rid, and_pattern="", not_pattern=None, pattern_in="purpose")
        r = s.rules[rid]
        self.assertEqual(r["pattern_in"], "purpose")
        for k in ("and_pattern", "and_in", "not_pattern", "not_in"):
            self.assertNotIn(k, r)

    def test_altregel_bearbeiten_aendert_verhalten_nicht(self):
        s = new_store()
        s.rules["alt"] = {"pattern": "meier", "category": "cat:a", "sign": "out", "archived": False}
        before = bk._rule_hits(s.rules["alt"], b(purpose="Meier"))
        s.update_rule("alt", archived=False)
        self.assertEqual(s.rules["alt"]["pattern_in"], "both")
        self.assertEqual(bk._rule_hits(s.rules["alt"], b(purpose="Meier")), before)

    def test_reihenfolge_verschieben_erhaelt_felder(self):
        s = new_store()
        a = s.add_rule(pattern="a", not_pattern="x", category="cat:a")
        c = s.add_rule(pattern="c", category="cat:c")
        s.move_rule(c, "up")
        self.assertEqual(s.rules[a]["not_pattern"], "x")

    def test_export_und_wiederherstellung_enthalten_felder(self):
        s = new_store()
        rid = s.add_rule(pattern="paypal", pattern_in="counterparty", and_pattern="fressnapf", and_in="purpose", not_pattern="retoure", not_in="purpose", category="cat:a")
        old = s.add_rule(pattern="edeka", category="cat:b")
        del s.rules[old]["pattern_in"]  # Altregel aus früherer Version
        data = json.loads(json.dumps(s._as_dict()))
        head, rows = dataexport.build_tables(data)["rules"]
        for k in ("pattern_in", "and_pattern", "and_in", "not_pattern", "not_in"):
            self.assertIn(k, head)
        raw = dataexport.build_zip(data, "2026-12-08T10:00:00", "0.19.x")
        back = restore.read_export(raw)["data"]["rules"]
        self.assertEqual(back[rid], s.rules[rid])
        self.assertEqual(back[old], s.rules[old])  # Altregel unverändert
        self.assertTrue(bk._rule_hits(back[rid], b(counterparty="PayPal", purpose="Fressnapf")))
        self.assertFalse(bk._rule_hits(back[rid], b(counterparty="PayPal", purpose="Fressnapf Retoure")))
        self.assertTrue(bk._rule_hits(back[old], b(counterparty="Edeka")))

    def test_kategorien_zusammenfuehren_beruehrt_felder_nicht(self):
        s = new_store()
        rid = s.add_rule(pattern="a", not_pattern="x", and_pattern="y", category="cat:a")
        self.assertEqual((s.rules[rid]["not_pattern"], s.rules[rid]["and_pattern"]), ("x", "y"))


class Vorschlaege(unittest.TestCase):
    """Vorschläge legen weiter Regeln mit dem Standardbereich "beides" an; die Zählung entspricht dem Verhalten der angelegten Regel."""

    def test_vorschlag_zaehlung_passt_zur_regel(self):
        bks = {"b1": b(key="1", counterparty="Edeka Markt Musterstadt", category="cat:x", locked=True), "b2": b(key="2", counterparty="Edeka Markt Musterstadt")}
        s = bk.suggest_rule(bks, {}, "b1")
        rule = {"pattern": s["pattern"], "category": s["category"], "sign": s["sign"], "archived": False}
        self.assertTrue(bk._rule_hits(rule, bks["b2"]))
        self.assertEqual(s["aenderbar"], 1)

    def test_lernvorschlag_und_importvorschlag_unveraendert(self):
        bks = {f"k{i}": b(key=str(i), counterparty="Stadtwerke Beispiel", category="cat:e", locked=True, date=f"2026-0{i + 1}-05") for i in range(3)}
        bks["o"] = b(key="o", counterparty="Stadtwerke Beispiel", date="2026-05-05")
        sug = bk.learn_suggestions(bks, {}, 3)
        self.assertEqual((len(sug), sug[0]["pattern"], sug[0]["offen"]), (1, "stadtwerke beispiel", 1))
        sug = bk.learn_suggestions(bks, {"r": {"pattern": "stadtwerke beispiel", "category": "cat:e", "archived": False, "not_pattern": "x"}}, 3)
        self.assertEqual(sug, [])  # gleiche Regel (auch mit Zusatzfeldern) unterdrückt den Vorschlag wie bisher


class Demo(unittest.TestCase):
    def test_demo_regeln_ohne_neue_felder_funktionieren(self):
        src = (base / "onboarding.py").read_text(encoding="utf-8")
        self.assertIn("store.add_rule(pattern=", src)
        s = new_store()
        rid = s.add_rule(pattern="markt|kaufland", category="cat:l", sign="out")
        c = bk.classify(b(counterparty="Markt Nord"), {}, {}, s.rules)
        self.assertEqual((c["category"], s.rules[rid]["pattern_in"]), ("cat:l", "both"))


class Verdrahtung(unittest.TestCase):
    NEW = ("pattern_in", "and_pattern", "and_in", "not_pattern", "not_in")

    def test_dienste_und_beschreibungen(self):
        init = (base / "__init__.py").read_text(encoding="utf-8")
        yaml = (base / "services.yaml").read_text(encoding="utf-8")
        for k in self.NEW:
            self.assertEqual(init.count(f'vol.Optional("{k}")'), 3, k)  # add_rule, update_rule und (T-125) preview_rule
            self.assertEqual(yaml.count(f"    {k}:"), 3, k)
            for f in ("strings.json", "translations/en.json", "translations/de.json"):
                d = json.loads((base / f).read_text(encoding="utf-8"))
                for svc in ("add_rule", "update_rule"):
                    self.assertIn(k, d["services"][svc]["fields"], (f, svc, k))

    def test_panel_formular_und_tabelle(self):
        js = (base / "frontend" / "panel.js").read_text(encoding="utf-8")
        for k in self.NEW:
            self.assertIn(k, js, k)
        self.assertIn("ruleForm(", js)
        self.assertIn("ruleScopeLabel", js)
        self.assertIn("ruleDirLabel", js)


if __name__ == "__main__":
    unittest.main()
