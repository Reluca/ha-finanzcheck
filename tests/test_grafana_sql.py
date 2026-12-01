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
    db.create_function("DATE_FORMAT", 2, lambda v, fmt: str(v)[5:7])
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
    for mid, t, val in rows:
        db.execute("INSERT INTO statistics (metadata_id,start_ts,mean,min,max) VALUES (?,?,?,?,?)", (mid, t, val, val, val))
    return db


def run(db, sql):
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
        _, rows = run(self.db, self.sql["Wofür geht das Geld pro Monat? (nach Kategorie)"][0])
        self.assertEqual({r[1] for r in rows}, {"Lebensmittel", "Baumarkt und Garten"})
        self.assertEqual(len(rows), 3)
        cols, rows = run(self.db, self.sql["Ausgaben nach Kategorie im Zeitraum"][0])
        self.assertEqual(cols, ["metric", "value"])
        self.assertEqual(rows[0], ("Lebensmittel", 1550.0))   # größte zuerst: 800 + 750
        self.assertEqual(rows[1], ("Baumarkt und Garten", 120.0))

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
