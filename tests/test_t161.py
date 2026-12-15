"""T-161: In der Umsatz-Tabelle steht der Verwendungszweck direkt hinter der Gegenseite. Start: python -X utf8 -I tests/test_t161.py"""
import pathlib
import re
import unittest

SRC = (pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck" / "frontend" / "panel.js").read_text(encoding="utf-8")


class ColumnOrder(unittest.TestCase):
    def test_header_order(self):
        m = re.search(r'\["Gegenseite / Beschreibung", "cut", "who"\].*?\]\], table_rows', SRC, re.S)
        self.assertIsNotNone(m)
        cols = re.findall(r'\["([^"]*)"', m.group(0))
        self.assertEqual(cols[:6], ["Gegenseite / Beschreibung", "Verwendungszweck", "Betrag", "Kategorie / Posten", "", "Herkunft"])

    def test_row_cells_follow_header(self):
        a = SRC.index("const table_rows = rows.map(")
        block = SRC[a: SRC.index("const card = (k, v)", a)]
        who, purpose, amount = (block.index(x) for x in ('esc(b.counterparty || "")', 'esc(b.purpose || "")', "eur(b.amount)"))
        self.assertTrue(who < purpose < amount)
        self.assertEqual(block.count('esc(b.purpose || "")'), 1)  # nicht doppelt und nicht mehr am Zeilenende


if __name__ == "__main__":
    unittest.main()
