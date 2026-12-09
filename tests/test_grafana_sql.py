"""Prüft die SQL-Abfragen des Grafana-Dashboards gegen eine SQLite-Testdatenbank mit dem HA-Statistikschema.

SQLite versteht kein MariaDB-SQL im Detail; die benötigten MariaDB-Funktionen werden nachgebaut
(FROM_UNIXTIME, UNIX_TIMESTAMP, YEAR, CURDATE, DATE_FORMAT, REGEXP). Das fängt Syntax- und Logikfehler,
ersetzt aber keinen Test gegen MariaDB.
Start: python -X utf8 -I tests/test_grafana_sql.py
"""

import importlib.util
import pathlib
import re
import sqlite3
import unittest
from datetime import datetime, timezone

here = pathlib.Path(__file__).parent.parent / "dashboard" / "build_grafana.py"
spec = importlib.util.spec_from_file_location("bg", here)
bg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bg)

NOW = datetime(2026, 11, 29, 12, tzinfo=timezone.utc).timestamp()


def ts(y, m, d):
    return datetime(y, m, d, tzinfo=timezone.utc).timestamp()


def make_db():
    db = sqlite3.connect(":memory:")
    f = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    db.create_function("FROM_UNIXTIME", 1, f)
    db.create_function("YEAR", 1, lambda v: int(str(v)[:4]) if v else None)
    db.create_function("DATE_FORMAT", 2, lambda v, fmt: str(v)[:7] if fmt == "%Y-%m" else str(v)[5:7])
    db.create_function("REGEXP", 2, lambda pat, v: 1 if v is not None and re.search(pat, v) else 0)
    db.executescript("""
      CREATE TABLE statistics_meta (id INTEGER PRIMARY KEY, statistic_id TEXT, name TEXT);
      CREATE TABLE statistics (id INTEGER PRIMARY KEY, metadata_id INT, start_ts REAL, mean REAL, min REAL, max REAL);
    """)
    metas = {1: ("finanzcheck:net_worth", "FinanzCheck Vermögen gesamt"), 2: ("finanzcheck:portfolio_value", "FinanzCheck Depotwert"),
             3: ("finanzcheck:accounts_total", "FinanzCheck Kontostände gesamt"), 4: ("finanzcheck:owner_anna", "FinanzCheck Inhaber Anna"),
             5: ("finanzcheck:depot_abc", "FinanzCheck Depot Anna Einzel"), 6: ("finanzcheck:account_x", "FinanzCheck Konto Spar"),
             7: ("finanzcheck:depot_old", "FinanzCheck Depot Archiviert"), 8: ("finanzcheck:plan_expense_month", "FinanzCheck Plan Ausgaben (Monat)"),
             9: ("finanzcheck:actual_expense_month", "FinanzCheck Ist Ausgaben (Monat)"), 10: ("finanzcheck:plan_income_month", "FinanzCheck Plan Einnahmen (Monat)")}
    metas.update({11: ("finanzcheck:cat_lebensmittel_month", "FinanzCheck Ausgaben: Lebensmittel"),
                  12: ("finanzcheck:cat_baumarkt_und_garten_month", "FinanzCheck Ausgaben: Baumarkt und Garten")})
    metas.update({13: ("finanzcheck:actual_income_month", "FinanzCheck Ist Einnahmen (Monat)"), 14: ("finanzcheck:accounts_assets", "FinanzCheck Guthaben auf Konten"),
                  15: ("finanzcheck:accounts_liabilities", "FinanzCheck Schulden")})
    metas.update({16: ("finanzcheck:budget_lebensmittel_month", "FinanzCheck Budget: Lebensmittel"),
                  17: ("finanzcheck:budget_baumarkt_und_garten_month", "FinanzCheck Budget: Baumarkt und Garten"),
                  18: ("finanzcheck:budget_alt_month", "FinanzCheck Budget: Altes Budget"),
                  19: ("finanzcheck:class_aktien", "FinanzCheck Anlageklasse Aktien"), 20: ("finanzcheck:class_ohne_anlageklasse", "FinanzCheck Anlageklasse Ohne Anlageklasse"),
                  21: ("finanzcheck:class_anleihen", "FinanzCheck Anlageklasse Anleihen")})
    metas.update({22: ("finanzcheck:variable_expense_month", "FinanzCheck Laufende Ausgaben (Monat)"),
                  23: ("finanzcheck:actual_saving_month", "FinanzCheck Ist Sparen (Monat)"), 24: ("finanzcheck:actual_provision_month", "FinanzCheck Ist Vorsorge (Monat)"),
                  25: ("finanzcheck:portfolio_gain_all", "FinanzCheck Depot Gewinn/Verlust seit Kauf (inkl. historisch)"),
                  26: ("finanzcheck:portfolio_distributions", "FinanzCheck Depot Ausschüttungen (netto, kumuliert)"),
                  27: ("finanzcheck:plan_saving_month", "FinanzCheck Plan Sparen (Monat)")})
    for i, (sid, name) in metas.items():
        db.execute("INSERT INTO statistics_meta VALUES (?,?,?)", (i, sid, name))
    rows = []
    for d, v in ((26, 100.0), (27, 110.0), (28, 120.0), (29, 130.0)):
        t = ts(2026, 11, d)
        for mid, val in ((1, v * 10), (2, v * 8), (3, v * 2), (4, v * 3), (5, v * 3), (6, v)):
            rows.append((mid, t, val))
    rows.append((7, ts(2026, 10, 1), 999.0))  # veraltete Reihe (> 3 Tage alt)
    rows += [(11, ts(2026, 10, 1), 800.0), (11, ts(2026, 11, 1), 750.0), (12, ts(2026, 11, 1), 120.0)]
    for y, m in ((2025, 11), (2026, 10), (2026, 11)):
        rows += [(8, ts(y, m, 1), 1000.0 + m), (10, ts(y, m, 1), 2000.0)]
    rows.append((9, ts(2026, 10, 1), 900.0))
    rows += [(13, ts(2026, 10, 1), 2100.0)]  # Ist-Einnahmen nur im Oktober (Ist-Saldo nur dort)
    for d, v in ((28, 120.0), (29, 130.0)):
        rows += [(14, ts(2026, 11, d), v * 2), (15, ts(2026, 11, d), 300.0)]
    # Budgets (T-133): Lebensmittel 1000 verfügbar (Oktober 800 ausgegeben, November 750), Baumarkt 200 im November (120 ausgegeben, Budget gilt seit November)
    # und ein Budget ohne Wert im letzten Monat (nur Juni, veraltet); Anlageklassen (T-134): Aktien 60 %, Ohne 40 %, Anleihen veraltet
    rows += [(16, ts(2026, 10, 1), 1000.0), (16, ts(2026, 11, 1), 1100.0), (17, ts(2026, 11, 1), 200.0), (18, ts(2026, 6, 1), 50.0)]
    for d, v in ((28, 100.0), (29, 110.0)):
        rows += [(19, ts(2026, 11, d), v * 0.6), (20, ts(2026, 11, d), v * 0.4)]
    rows += [(21, ts(2026, 8, 1), 77.0)]
    # T-155: laufende Ausgaben, Ist Sparen/Vorsorge, Gewinn seit Kauf (Oktober-Ende 1000, November-Ende 1400), Ausschüttungen kumuliert
    rows += [(22, ts(2026, 10, 1), 500.0), (22, ts(2026, 11, 1), 400.0), (23, ts(2026, 10, 1), 100.0), (24, ts(2026, 10, 1), 200.0), (27, ts(2026, 10, 1), 150.0)]
    rows += [(25, ts(2026, 10, 30), 950.0), (25, ts(2026, 10, 31), 1000.0), (25, ts(2026, 11, 28), 1300.0), (25, ts(2026, 11, 29), 1400.0)]
    rows += [(26, ts(2026, 11, 20), 10.0), (26, ts(2026, 11, 29), 25.0)]
    for mid, t, val in rows:
        db.execute("INSERT INTO statistics (metadata_id,start_ts,mean,min,max) VALUES (?,?,?,?,?)", (mid, t, val, val, val))
    return db


def run(db, sql, fix=("__keine__",)):
    sql = sql.replace("${fix:sqlstring}", ", ".join(f"'{f}'" for f in fix))
    sql = sql.replace("$__unixEpochFilter(s.start_ts)", "1=1").replace("$__unixEpochTo()", str(int(NOW)))
    assert "$__" not in sql, "unbekanntes Grafana-Makro"
    assert "CURDATE" not in sql and "UNIX_TIMESTAMP" not in sql, "DB-Uhr darf nicht verwendet werden"
    cur = db.execute(sql)
    return [d[0] for d in cur.description], cur.fetchall()


class GrafanaSqlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = make_db()
        cls.dash = bg.build()
        cls.sql = {p["title"]: [t["rawSql"] for t in p["targets"]] for p in cls.dash["panels"]}

    def test_dashboard_structure(self):
        ids = [p["id"] for p in self.dash["panels"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(self.dash["uid"], "finanzcheck-vermoegen")
        self.assertEqual(self.dash["__inputs"][0]["name"], "DS_MARIADB")
        for p in self.dash["panels"]:
            self.assertEqual(p["datasource"]["uid"], "${DS_MARIADB}")
            g = p["gridPos"]
            self.assertLessEqual(g["x"] + g["w"], 24)

    def test_all_queries_run(self):
        for title, queries in self.sql.items():
            for q in queries:
                try:
                    run(self.db, q)
                except Exception as e:  # noqa: BLE001
                    self.fail(f"{title}: {e}\n{q}")

    def test_stat_returns_series(self):
        cols, rows = run(self.db, self.sql["Vermögen gesamt"][0])
        self.assertEqual(cols, ["time", "metric", "value"])
        self.assertEqual(rows[-1][2], 1300.0)
        self.assertEqual(rows[-1][1], "Vermögen gesamt")

    def test_pie_and_table_only_fresh_latest_values(self):
        cols, rows = run(self.db, self.sql["Aufteilung aktuell"][0])
        names = {r[0] for r in rows}
        self.assertEqual(names, {"Depot Anna Einzel", "Konto Spar"})  # veraltete Reihe fehlt
        self.assertTrue(all(r[1] > 0 for r in rows))
        cols, rows = run(self.db, self.sql["Aktuelle Werte je Depot und Konto"][0])
        self.assertEqual(cols, ["Name", "Wert", "Stand"])
        self.assertEqual(rows[0], ("Depot Anna Einzel", 390.0, "2026-11-29 00:00:00"))

    def test_owner_and_monthly_series(self):
        _, rows = run(self.db, self.sql["Depotwert je Inhaber"][0])
        self.assertEqual({r[1] for r in rows}, {"Inhaber Anna"})
        _, rows = run(self.db, self.sql["Plan vs. Ist: Ausgaben je Monat"][0])
        self.assertEqual({r[1] for r in rows}, {"Plan Ausgaben (Monat)", "Ist Ausgaben (Monat)"})
        _, rows = run(self.db, self.sql["Einnahmen, Ausgaben, Sparen, Vorsorge (Plan je Monat)"][0])
        self.assertIn("Plan Einnahmen (Monat)", {r[1] for r in rows})

    def test_spending_by_category_panels(self):
        # ohne Auswahl der Fixkosten-Kategorien: alles ist laufend, das Fixkosten-Panel bleibt leer
        _, rows = run(self.db, self.sql["Laufende Ausgaben pro Monat nach Kategorie"][0])
        self.assertEqual({r[1] for r in rows}, {"Lebensmittel", "Baumarkt und Garten"})
        self.assertEqual(len(rows), 3)
        _, rows = run(self.db, self.sql["Fixkosten, Sparen und Vorsorge pro Monat nach Kategorie"][0])
        self.assertEqual(rows, [])
        cols, rows = run(self.db, self.sql["Laufende Ausgaben nach Kategorie im Zeitraum"][0])
        self.assertEqual(cols, ["metric", "value"])
        self.assertEqual(rows[0], ("Lebensmittel", 1550.0))   # größte zuerst: 800 + 750
        self.assertEqual(rows[1], ("Baumarkt und Garten", 120.0))

    def test_fix_variable_splits_categories(self):
        fix = ("finanzcheck:cat_lebensmittel_month",)
        _, rows = run(self.db, self.sql["Laufende Ausgaben pro Monat nach Kategorie"][0], fix)
        self.assertEqual({r[1] for r in rows}, {"Baumarkt und Garten"})
        _, rows = run(self.db, self.sql["Fixkosten, Sparen und Vorsorge pro Monat nach Kategorie"][0], fix)
        self.assertEqual({r[1] for r in rows}, {"Lebensmittel"})
        _, rows = run(self.db, self.sql["Fixkosten, Sparen und Vorsorge nach Kategorie im Zeitraum"][0], fix)
        self.assertEqual(rows, [("Lebensmittel", 1550.0)])
        _, rows = run(self.db, self.sql["Laufende Ausgaben nach Kategorie im Zeitraum"][0], fix)
        self.assertEqual(rows, [("Baumarkt und Garten", 120.0)])
        v = self.dash["templating"]["list"][0]  # die Variable listet alle Kategorien plus den Platzhalter
        cols, rows = run(self.db, v["query"])
        self.assertEqual(cols, ["__text", "__value"])
        self.assertEqual(rows[0], ("(keine)", "__keine__"))
        self.assertIn(("Lebensmittel", "finanzcheck:cat_lebensmittel_month"), rows)
        self.assertTrue(v["multi"])

    def test_t155_panels(self):
        _, rows = run(self.db, self.sql["Fixkosten gegen laufende Ausgaben je Monat"][0])
        by = {(r[0][:7], r[1]): r[2] for r in rows}
        self.assertEqual(by[("2026-10", "Laufende Ausgaben")], 500.0)
        self.assertEqual(by[("2026-10", "Fixkosten, Sparen, Vorsorge")], 900.0 + 100.0 + 200.0)
        self.assertEqual(by[("2026-11", "Laufende Ausgaben")], 400.0)
        cols, rows = run(self.db, self.sql["Sparquote je Monat"][0])
        self.assertEqual([(r[0][:7], r[2]) for r in rows], [("2026-10", 100.0 * 300.0 / 2100.0)])  # nur Monate mit Ist-Einnahmen
        _, rows = run(self.db, self.sql["Plan vs. Ist: Einnahmen, Sparen, Vorsorge je Monat"][0])
        self.assertIn("Plan Sparen (Monat)", {r[1] for r in rows})
        self.assertIn("Ist Vorsorge (Monat)", {r[1] for r in rows})

    def test_monthly_depot_gain(self):
        cols, rows = run(self.db, self.sql["Depot: Gewinn/Verlust je Monat"][0])
        self.assertEqual(cols, ["time", "metric", "value"])
        self.assertEqual([(r[0][:7], r[2]) for r in rows], [("2026-10", None), ("2026-11", 400.0)])  # November-Ende 1400 minus Oktober-Ende 1000
        _, rows = run(self.db, self.sql["Gewinn/Verlust im Monat"][0])
        self.assertEqual(rows[-1][2], 400.0)
        _, rows = run(self.db, self.sql["Depot-Ausschüttungen (kumuliert)"][0])
        self.assertEqual([r[2] for r in rows], [10.0, 25.0])
        _, rows = run(self.db, self.sql["Gewinne/Verluste Depot gesamt"][0])
        self.assertIn("Depot Gewinn/Verlust seit Kauf (inkl. historisch)", {r[1] for r in rows})

    def test_saldo_and_liabilities_panels(self):
        cols, rows = run(self.db, self.sql["Saldo je Monat (Einnahmen minus Ausgaben)"][0])
        self.assertEqual(cols, ["time", "metric", "value"])
        plan = {r[0][:7]: r[2] for r in rows if r[1] == "Saldo Plan"}
        self.assertEqual(plan, {"2025-11": 2000.0 - 1011.0, "2026-10": 2000.0 - 1010.0, "2026-11": 2000.0 - 1011.0})
        self.assertEqual([(r[0][:7], r[2]) for r in rows if r[1] == "Saldo Ist"], [("2026-10", 2100.0 - 900.0)])  # nur Monate mit Einnahmen und Ausgaben
        self.assertEqual([r[0] for r in rows], sorted(r[0] for r in rows))
        _, rows = run(self.db, self.sql["Guthaben und Schulden"][0])
        self.assertEqual({r[1] for r in rows}, {"Guthaben auf Konten", "Schulden"})
        self.assertEqual([r[2] for r in rows if r[1] == "Schulden"], [300.0, 300.0])

    def test_budget_table_and_left(self):
        cols, rows = run(self.db, self.sql["Budgets: ausgegeben und verbleibend"][0])
        self.assertEqual(cols, ["Kategorie", "Monat", "Verfügbar", "Ausgegeben", "Verbleibend", "Verbraucht"])
        by = {r[0]: r for r in rows}
        self.assertEqual(set(by), {"Lebensmittel", "Baumarkt und Garten"})  # veraltetes Budget fehlt
        self.assertEqual(by["Lebensmittel"][1:], ("2026-11-01 00:00:00", 1100.0, 750.0, 350.0, 68.0))  # letzter Monat, Übertrag steckt im verfügbaren Betrag
        self.assertEqual(by["Baumarkt und Garten"][2:5], (200.0, 120.0, 80.0))
        self.assertEqual([r[0] for r in rows], ["Lebensmittel", "Baumarkt und Garten"])  # höchster Verbrauch zuerst (68 %, 60 %)
        cols, rows = run(self.db, self.sql["Budget verbleibend je Monat"][0])
        self.assertEqual(cols, ["time", "metric", "value"])
        leb = [(r[0][:7], r[2]) for r in rows if r[1] == "Lebensmittel"]
        self.assertEqual(leb, [("2026-10", 1000.0 - 800.0), ("2026-11", 1100.0 - 750.0)])
        self.assertEqual([r[2] for r in rows if r[1] == "Altes Budget"], [50.0])  # Monat ohne Ausgaben zählt mit 0 Ausgaben
        self.assertEqual([r[0] for r in rows], sorted(r[0] for r in rows))

    def test_asset_class_panels(self):
        cols, rows = run(self.db, self.sql["Aufteilung nach Anlageklasse"][0])
        self.assertEqual(cols, ["metric", "value"])
        self.assertEqual({r[0]: round(r[1], 2) for r in rows}, {"Aktien": 66.0, "Ohne Anlageklasse": 44.0})  # letzte Werte, veraltete Klasse fehlt
        self.assertEqual(rows[0][0], "Aktien")
        cols, rows = run(self.db, self.sql["Anlageklasse im Zeitverlauf"][0])
        self.assertEqual({r[1] for r in rows}, {"Aktien", "Ohne Anlageklasse", "Anleihen"})
        self.assertEqual(cols, ["time", "metric", "value"])

    def test_year_comparison_pivot(self):
        cols, rows = run(self.db, self.sql["Ausgaben Plan im Jahresvergleich (je Monat)"][0])
        self.assertEqual(cols, ["Monat", "Vorvorjahr", "Vorjahr", "Dieses Jahr"])
        by_month = {r[0]: r for r in rows}
        self.assertIsNone(by_month["11"][1])  # Vorvorjahr 2024 hat keine Daten
        self.assertEqual(by_month["11"][2], 1011.0)  # Vorjahr 2025-11
        self.assertEqual(by_month["11"][3], 1011.0)  # 2026-11
        self.assertEqual(by_month["10"][3], 1010.0)


if __name__ == "__main__":
    unittest.main()
