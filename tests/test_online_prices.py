"""Test der Schalter "Online-Kursabfrage" (Aufgabe T-015).

Start: python -X utf8 -I tests/test_online_prices.py
Prüft: Standardwert, dass jeder Netzwerkzugriff für Kurse hinter dem Schalter liegt (Quelltext-Prüfung, weil die Abruflogik
in der Einrichtung von Home Assistant steckt), dass nur prices.py Internetadressen kennt (sonst stimmt docs/DATENSCHUTZ.md
nicht mehr) und dass der Dienst überall eingetragen ist.
"""

import ast
import importlib.util
import json
import pathlib
import re
import sys
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"


def _load_prices():
    spec = importlib.util.spec_from_file_location("fc_prices", base / "prices.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["fc_prices"] = mod
    spec.loader.exec_module(mod)
    return mod


pr = _load_prices()


def _enclosing(tree: ast.AST, target: ast.AST) -> list[str]:
    """Namen aller Funktionen, in denen `target` (verschachtelt) steht, innerste zuletzt."""
    path: list[str] = []

    def walk(node: ast.AST, stack: list[str]) -> bool:
        if node is target:
            path.extend(stack)
            return True
        names = stack + [node.name] if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) else stack
        return any(walk(child, names) for child in ast.iter_child_nodes(node))

    walk(tree, [])
    return path


class OnlineSwitch(unittest.TestCase):
    def test_default_is_off(self):
        self.assertFalse(pr.online_enabled(None))
        self.assertFalse(pr.online_enabled({}))
        self.assertFalse(pr.online_enabled({"online_prices": False}))
        self.assertTrue(pr.online_enabled({"online_prices": True}))

    def test_network_calls_only_behind_guard(self):
        src = (base / "__init__.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        sensitive = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                f = node.func
                name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
                if name in {"async_find", "YahooProvider", "AlphaVantageProvider", "async_get_clientsession"}:
                    sensitive.append((name, _enclosing(tree, node)))
        self.assertTrue(sensitive, "keine Kursabrufe gefunden - Test veraltet?")
        for name, where in sensitive:
            self.assertIn("_refresh", where, f"{name} wird außerhalb von _refresh benutzt: {where}")

        # _refresh prüft den Schalter als erste Anweisung (nach der Beschreibung)
        refresh = next(n for n in ast.walk(tree) if isinstance(n, ast.AsyncFunctionDef) and n.name == "_refresh")
        body = [s for s in refresh.body if not (isinstance(s, ast.Expr) and isinstance(getattr(s, "value", None), ast.Constant))]
        first = ast.unparse(body[0])
        self.assertTrue(first.startswith("if not pr.online_enabled(store.settings)"), first)
        self.assertIsInstance(body[0].body[0], ast.Return)

        # Die Aufrufer von _refresh prüfen den Schalter ebenfalls (Dienst: Fehlermeldung, Zeitgeber: überspringen)
        for fn in ("refresh_prices", "_periodic_prices"):
            node = next(n for n in ast.walk(tree) if isinstance(n, ast.AsyncFunctionDef) and n.name == fn)
            self.assertIn("pr.online_enabled(store.settings)", ast.unparse(node), fn)

    def test_only_prices_module_knows_internet_addresses(self):
        for path in sorted(base.glob("*.py")):
            if path.name == "prices.py":
                continue
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"https?://", text), f"{path.name} enthält eine Internetadresse: Datenschutz-Doku prüfen")
            self.assertNotIn("aiohttp.ClientSession", text, path.name)

    def test_new_installation_default_and_existing_keeps_behavior(self):
        src = (base / "__init__.py").read_text(encoding="utf-8")
        self.assertIn('if "online_prices" not in store.settings:', src)
        self.assertIn('store.settings["online_prices"] = not onboarding.is_empty(store)', src)

    def test_service_registered_everywhere(self):
        src = (base / "__init__.py").read_text(encoding="utf-8")
        self.assertIn('"set_online_prices": vol.Schema', src)
        self.assertIn('"set_online_prices": (set_online_prices', src)
        self.assertIn("set_online_prices:", (base / "services.yaml").read_text(encoding="utf-8"))
        for name in ("strings.json", "translations/en.json", "translations/de.json"):
            data = json.loads((base / name).read_text(encoding="utf-8"))
            self.assertIn("set_online_prices", data["services"], name)
            self.assertIn("enabled", data["services"]["set_online_prices"]["fields"], name)


if __name__ == "__main__":
    unittest.main()
