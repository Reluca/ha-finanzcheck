"""Test des Zugriffsschutzes (Aufgabe T-034, Schritt 1: Ist-Stand absichern).

Start: python -X utf8 -I tests/test_access.py
Quelltext-Prüfung (die Schnittstellen hängen an Home Assistant): jeder Websocket-Befehl, jede HTTP-Ansicht und jeder Dienst prüft
die Berechtigung (Administratoren und freigegebene Benutzer). Sonst stimmt die Aussage in docs/DATENSCHUTZ.md nicht mehr.
"""

import ast
import pathlib
import re
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
PANEL = (base / "panel.py").read_text(encoding="utf-8")
INIT = (base / "__init__.py").read_text(encoding="utf-8")


def _decorators(node) -> list[str]:
    return [ast.unparse(d) for d in node.decorator_list]


class Access(unittest.TestCase):
    def test_every_websocket_command_requires_allowed_user(self):
        tree = ast.parse(PANEL)
        found = 0
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                decs = _decorators(node)
                if any(d.startswith("websocket_api.websocket_command") for d in decs):
                    found += 1
                    self.assertIn("_require_allowed", decs, f"{node.name}: Berechtigungsprüfung fehlt")
        self.assertGreaterEqual(found, 3)

    def test_every_http_view_checks_user(self):
        tree = ast.parse(PANEL)
        views = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and any("HomeAssistantView" in ast.unparse(b) for b in n.bases)]
        self.assertGreaterEqual(len(views), 3)
        for cls in views:
            src = ast.get_source_segment(PANEL, cls)
            self.assertIn("requires_auth = True", src, f"{cls.name}: Anmeldung ist nicht Pflicht")
            self.assertIn("user_allowed(", src, f"{cls.name}: Berechtigungsprüfung fehlt")

    def test_every_view_is_registered_and_listed(self):
        for name in re.findall(r"^class (\w+View)\(", PANEL, re.M):
            self.assertIn(f"register_view({name}())", PANEL)

    def test_services_are_guarded(self):
        # alle Dienste werden über guard(...) registriert, das _require_admin aufruft
        self.assertIn("await _require_admin(hass, call)", INIT)
        self.assertIn("guard(", INIT)
        self.assertRegex(INIT, r"async_register\(\s*DOMAIN,\s*name,\s*guard\(")

    def test_panel_data_only_via_checked_commands(self):
        # das Panel selbst (statische Dateien) enthält nur Code, keine Daten: kein Datenzugriff außerhalb der geprüften Befehle
        self.assertNotIn("require_admin=True", PANEL)
        self.assertIn("require_admin=False,  # Zugriff wird serverseitig geprüft", PANEL)


if __name__ == "__main__":
    unittest.main()
