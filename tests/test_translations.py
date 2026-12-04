"""Tests der Übersetzungsdateien (HA) und des englischen Wörterbuchs im Panel. Start: python -X utf8 -I tests/test_translations.py"""

import json
import pathlib
import re
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"


def load(path):
    return json.loads((base / path).read_text(encoding="utf-8"))


def key_paths(obj, prefix=()):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from key_paths(v, prefix + (k,))
    else:
        yield prefix


class HaTranslationsTest(unittest.TestCase):
    def test_strings_is_english_source_and_equals_en(self):
        self.assertEqual(load("strings.json"), load("translations/en.json"))

    def test_german_has_exactly_the_same_keys(self):
        self.assertEqual(sorted(key_paths(load("translations/de.json"))), sorted(key_paths(load("translations/en.json"))))

    def test_no_empty_texts(self):
        for lang in ("en", "de"):
            for path in key_paths(load(f"translations/{lang}.json")):
                node = load(f"translations/{lang}.json")
                for k in path:
                    node = node[k]
                self.assertTrue(str(node).strip(), f"{lang}: {'.'.join(path)} ist leer")

    def test_every_service_is_translated(self):
        yaml_keys = set(re.findall(r"^([a-z_]+):", (base / "services.yaml").read_text(encoding="utf-8"), re.M))
        for lang in ("en", "de"):
            services = load(f"translations/{lang}.json")["services"]
            self.assertEqual(set(services), yaml_keys, lang)
            for name, v in services.items():
                self.assertTrue(v.get("name") and v.get("description"), f"{lang}: {name}")

    def test_every_service_field_is_translated(self):
        fields, current = {}, None
        for line in (base / "services.yaml").read_text(encoding="utf-8").splitlines():
            if re.match(r"^[a-z_]+:", line):
                current = line.split(":")[0]
                fields[current] = set()
            elif current and (m := re.match(r"^    ([a-z_]+):", line)):
                fields[current].add(m.group(1))
        self.assertGreater(sum(len(v) for v in fields.values()), 50)
        for lang in ("en", "de"):
            services = load(f"translations/{lang}.json")["services"]
            for svc, names in fields.items():
                self.assertEqual(set(services[svc].get("fields", {})), names, f"{lang}: {svc}")
                for f, v in services[svc].get("fields", {}).items():
                    self.assertTrue(v.get("name") and v.get("description"), f"{lang}: {svc}.{f}")

    def test_every_entity_is_translated(self):
        code = (base / "sensor.py").read_text(encoding="utf-8")
        keys = set(re.findall(r'_eur\("([a-z_]+)"', code)) | set(re.findall(r'\bkey="([a-z_]+)"', code))
        self.assertGreater(len(keys), 10)
        for lang in ("en", "de"):
            ent = load(f"translations/{lang}.json")["entity"]
            self.assertEqual(set(ent["sensor"]), keys, lang)
            self.assertIn("pnl_start", ent["date"])
        self.assertIn('translation_key="pending_confirm"', code)
        self.assertIn("_attr_translation_key", (base / "date.py").read_text(encoding="utf-8"))

    def test_german_entity_names_unchanged(self):
        """Bestehende Installationen behalten ihre deutschen Anzeigenamen."""
        de = load("translations/de.json")["entity"]["sensor"]
        self.assertEqual(de["plan_expense"]["name"], "Ausgaben Plan (Monat)")
        self.assertEqual(de["net_worth"]["name"], "Vermögen gesamt")
        self.assertEqual(load("translations/de.json")["entity"]["date"]["pnl_start"]["name"], "Gewinnrechnung ab")

    def test_options_texts_cover_all_fields(self):
        init = load("translations/en.json")["options"]["step"]["init"]
        for field in ("allowed_users", "alphavantage_key"):
            self.assertIn(field, init["data"])


class PanelDictionaryTest(unittest.TestCase):
    def setUp(self):
        src = (base / "frontend" / "panel.js").read_text(encoding="utf-8")
        m = re.search(r"const EN = \{\n(.*?)\n\};\n", src, re.S)
        self.assertIsNotNone(m, "Wörterbuch EN nicht gefunden")
        self.pairs = re.findall(r'"((?:[^"\\\n]|\\.)*)":\s*"((?:[^"\\\n]|\\.)*)"', m.group(1), re.S)

    def test_dictionary_is_large_enough(self):
        self.assertGreater(len(self.pairs), 400)

    def test_no_conflicting_duplicates(self):
        seen = {}
        for k, v in self.pairs:
            if k in seen and seen[k] != v:
                self.fail(f"Widersprüchliche Übersetzung für {k!r}: {seen[k]!r} / {v!r}")
            seen[k] = v

    def test_placeholders_match(self):
        for k, v in self.pairs:
            self.assertEqual(sorted(re.findall(r"\{(\w+)\}", k)), sorted(re.findall(r"\{(\w+)\}", v)), f"Platzhalter in {k!r}")

    def test_specific_patterns_come_before_general_ones(self):
        """Muster werden der Reihe nach geprüft: der spezielle Fall muss vor dem allgemeinen stehen."""
        keys = [k for k, _ in self.pairs]
        self.assertIn("{a} *", keys)
        self.assertLess(keys.index("Letzter Kurs: {a} vom {b}"), keys.index("Letzter Kurs: {d}"))
        self.assertLess(keys.index("{n} neue/geänderte Kurse ({a}, Zwischenstand {b})"), keys.index("{n} neue/geänderte Kurse ({a})"))

    def test_backend_texts_shown_in_panel_are_translated(self):
        """T-060: Texte, die das Backend liefert und das Panel anzeigt (Checkliste „Erste Schritte“, Wiederherstellungs-Vorschau), brauchen einen EN-Eintrag."""
        keys = {k for k, _ in self.pairs}
        onboarding = (base / "onboarding.py").read_text(encoding="utf-8")
        labels = re.findall(r'\{"key": "[a-z]+", "label": "([^"]+)"', onboarding)
        self.assertEqual(len(labels), 6, "Checkliste hat sechs Schritte")
        restore = (base / "restore.py").read_text(encoding="utf-8")
        block = re.search(r"COLLECTIONS: dict\[str, str\] = \{(.*?)\n\}", restore, re.S).group(1)
        labels += re.findall(r'"[a-z_]+": "([^"]+)"', block)
        self.assertGreater(len(labels), 18)
        for label in labels:
            self.assertIn(label, keys, f"Kein englischer Text für {label!r}")

    def test_current_price_texts_are_translated(self):
        """T-062: Texte der Eingabe von aktuellem Kurs/Gesamtwert (Assistent, neue Position, Kurs setzen)."""
        keys = {k for k, _ in self.pairs}
        for text in (
            "Aktueller Kurs pro Stück ({c}, optional)", "oder aktueller Gesamtwert der Position ({c}, optional)", "oder den Gesamtwert eintragen",
            "wird durch die Stückzahl geteilt", "Der aktuelle Wert gilt für den", "Der aktuelle Kurs gilt für den", "Kurs pro Stück ({c})",
            "oder aktueller Gesamtwert der Position ({c})", "wird durch die Stückzahl ({n}) geteilt", "Bitte den Kurs oder den Gesamtwert eintragen",
            "Bitte entweder den aktuellen Kurs pro Stück oder den aktuellen Gesamtwert eintragen, nicht beides", "Für den Gesamtwert wird die Stückzahl gebraucht",
            "Der aktuelle Wert kann nicht vor dem Stichtag liegen", "Ohne ISIN lässt sich der Kurs später mit „Kurs setzen“ ergänzen.",
        ):
            self.assertIn(text, keys, text)
        js = (base / "frontend" / "panel.js").read_text(encoding="utf-8")
        for text in ("Kennst du den aktuellen Wert, trage ihn unten ein", "Aktueller Kurs pro Stück (${CUR}, optional)", "oder aktueller Gesamtwert der Position (${CUR}, optional)"):
            self.assertIn(text, js)
        note = re.search(r'note: "(Trage den Bestand von heute ein\.[^"]*)"', js).group(1)
        self.assertIn(note, keys)  # die Wizard-Notiz hat eine englische Fassung

    def test_panel_version_follows_manifest(self):
        const = (base / "const.py").read_text(encoding="utf-8")
        version = json.loads((base / "manifest.json").read_text(encoding="utf-8"))["version"]
        self.assertIn(f'PANEL_VERSION = "{version}"', const)


if __name__ == "__main__":
    unittest.main()
