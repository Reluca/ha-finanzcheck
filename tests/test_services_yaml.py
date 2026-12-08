"""services.yaml: Auswahllisten duerfen nur Texte enthalten (unquotiertes 'off'/'on'/'yes' wird in YAML zu einem Wahrheitswert; Home Assistant lehnt die Datei dann ab).
Start: python -X utf8 -I tests/test_services_yaml.py"""
import pathlib
import unittest

import yaml

SERVICES = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck" / "services.yaml"


class ServicesYamlTests(unittest.TestCase):
    def test_select_options_are_strings(self):
        data = yaml.safe_load(SERVICES.read_text(encoding="utf-8"))
        bad = []
        for name, svc in data.items():
            for field, spec in ((svc or {}).get("fields") or {}).items():
                opts = (((spec or {}).get("selector") or {}).get("select") or {}).get("options") or []
                for o in opts:
                    v = o.get("value") if isinstance(o, dict) else o
                    if not isinstance(v, str):
                        bad.append(f"{name}.{field}: {v!r}")
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
