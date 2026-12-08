"""Lücke in der Kontoauszug-Kette lehnt nicht mehr ab (Aufgabe T-113).

Start: python -X utf8 -I tests/test_t113_gap.py
Erfundene Auszüge: Lücke am Anfang (gegen den zuletzt importierten Auszug), in der Mitte und zwischen Jahreswechsel; Nachimport schließt die Kette ohne Dubletten.
"""

import importlib.util
import pathlib
import sys
import types
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
pkg = types.ModuleType("fc113")
pkg.__path__ = [str(base)]
sys.modules["fc113"] = pkg
for name in ("rhythm", "bankstatement", "bookings"):
    spec = importlib.util.spec_from_file_location(f"fc113.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"fc113.{name}"] = mod
    spec.loader.exec_module(mod)
bs, bk = sys.modules["fc113.bankstatement"], sys.modules["fc113.bookings"]


def de(x):
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def stmt(open_date, opening, close_date, line_date, text, amount):
    """Ein in sich stimmiger Auszug mit einer Buchung (Soll bei negativem Betrag)."""
    closing = round(opening + amount, 2)
    sh = "S" if amount < 0 else "H"
    return (f"alter Kontostand vom {open_date}\nVorgang\nWert\n{de(opening)} H\n{line_date} {line_date} Basislastschrift PN:931 {de(abs(amount))} {sh}\n"
            f"{text}\nZweck {text}\n────\nneuer Kontostand vom {close_date} {de(closing)} H\n────\n"), closing


JAN, c_jan = stmt("31.12.2025", 1000.0, "30.01.2026", "05.01.", "Alpha Strom", -50.0)
FEB, c_feb = stmt("30.01.2026", c_jan, "27.02.2026", "05.02.", "Beta Miete", -100.0)
MAR, c_mar = stmt("27.02.2026", c_feb, "30.03.2026", "05.03.", "Gamma Abo", -20.0)
DEC, c_dec = stmt("28.11.2026", 500.0, "30.12.2026", "05.12.", "Delta Beitrag", -10.0)
JAN27, c_jan27 = stmt("29.12.2026", c_dec, "29.01.2027", "05.01.", "Epsilon Kauf", -30.0)


class LueckeTests(unittest.TestCase):
    def test_mitte_nur_hinweis_alle_importiert(self):
        res = bs.build_import([("mar.pdf", MAR), ("jan.pdf", JAN)])  # Februar fehlt, Reihenfolge egal
        self.assertEqual(res["problems"], [])
        self.assertIsNotNone(res["payload"])
        self.assertEqual(res["new"], 2)
        by = {r["datei"]: r for r in res["statements"]}
        self.assertTrue(by["jan.pdf"]["anschluss_ok"])
        self.assertFalse(by["mar.pdf"]["anschluss_ok"])  # Spalte "Anschluss": LÜCKE
        self.assertTrue(all(r["saldo_ok"] for r in res["statements"]))
        self.assertEqual(len(res["luecken"]), 1)
        self.assertEqual((res["luecken"][0]["von"], res["luecken"][0]["bis"], res["luecken"][0]["datei"]), ("2026-01-30", "2026-02-27", "mar.pdf"))
        self.assertTrue(any("Lücke" in h and "mar.pdf" in h and "fehlt ein Auszug" in h for h in res["hinweise"]))
        self.assertEqual(res["payload"]["luecken"], res["luecken"])

    def test_reihenfolge_egal(self):
        a = bs.build_import([("jan.pdf", JAN), ("mar.pdf", MAR)])
        b = bs.build_import([("mar.pdf", MAR), ("jan.pdf", JAN)])
        self.assertEqual(a["luecken"], b["luecken"])
        self.assertEqual(a["new"], b["new"])

    def test_jahreswechsel(self):
        res = bs.build_import([("dec.pdf", DEC), ("jan27.pdf", JAN27)])
        self.assertEqual((res["problems"], res["luecken"], res["new"]), ([], [], 2))  # lückenlos

    def test_luecke_ueber_den_jahreswechsel(self):
        dec_alt, _ = stmt("28.11.2026", 500.0, "30.12.2026", "05.12.", "Delta Beitrag", -10.0)
        jan_late, _ = stmt("27.01.2027", 123.0, "27.02.2027", "05.02.", "Zeta Gebuehr", -3.0)
        res = bs.build_import([("dec.pdf", dec_alt), ("feb27.pdf", jan_late)])
        self.assertEqual(res["problems"], [])
        self.assertEqual((res["luecken"][0]["von"], res["luecken"][0]["bis"]), ("2026-12-30", "2027-01-27"))
        self.assertEqual(res["new"], 2)

    def test_anfang_gegen_zuletzt_importierten(self):
        last = {"date": "2026-01-30", "closing": c_jan}
        res = bs.build_import([("mar.pdf", MAR)], None, last)  # Februar fehlt zwischen letztem Import und diesem Auszug
        self.assertEqual(res["problems"], [])
        self.assertIsNotNone(res["payload"])
        self.assertTrue(any("fehlt vermutlich ein Auszug" in h for h in res["hinweise"]))

    def test_echter_fehler_lehnt_weiter_ab(self):
        bad = MAR.replace(f"neuer Kontostand vom 30.03.2026 {de(c_mar)} H", f"neuer Kontostand vom 30.03.2026 {de(c_mar + 1)} H")
        res = bs.build_import([("jan.pdf", JAN), ("mar.pdf", bad)])
        self.assertIsNone(res["payload"])
        self.assertTrue(any("Saldo weicht" in p and "mar.pdf" in p for p in res["problems"]))
        res = bs.build_import([("x.pdf", "kein Kontoauszug")])
        self.assertIsNone(res["payload"])

    def test_nachimport_schliesst_die_kette_ohne_dubletten(self):
        first = bs.build_import([("jan.pdf", JAN), ("mar.pdf", MAR)])
        existing = {}
        for i, b in enumerate(first["payload"]["bookings"]):
            existing[f"b{i}"] = {**b, "source": "bank"}
        # Nachimport des fehlenden Februar-Auszugs: lückenlos in sich, keine Lücke, kein Hinweis
        late = bs.build_import([("feb.pdf", FEB)], None, {"date": "2026-03-30", "closing": c_mar})
        self.assertEqual((late["problems"], late["luecken"], late["hinweise"]), ([], [], []))
        plan = bk.plan_import(existing, late["payload"]["bookings"], {}, {}, {}, lambda n: f"cat:{n}")
        self.assertEqual(len(plan["add"]), 1)
        # Wird dieselbe Datei nochmal hochgeladen, gibt es keine Dubletten
        for i, rec in enumerate(plan["add"]):
            existing[f"n{i}"] = rec
        again = bk.plan_import(existing, late["payload"]["bookings"] + first["payload"]["bookings"], {}, {}, {}, lambda n: f"cat:{n}")
        self.assertEqual(len(again["add"]), 0)
        # Alle drei zusammen: lückenlos
        all3 = bs.build_import([("mar.pdf", MAR), ("feb.pdf", FEB), ("jan.pdf", JAN)])
        self.assertEqual((all3["problems"], all3["luecken"], all3["hinweise"]), ([], [], []))


if __name__ == "__main__":
    unittest.main()
