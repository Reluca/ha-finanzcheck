"""Erzeugt das Grafana-Dashboard "FinanzCheck" (Import-JSON) und prüft optional die SQL-Abfragen.

Aufruf:  python -X utf8 -I dashboard/build_grafana.py <Ausgabedatei.json>

Quelle der Daten: externe Langzeitstatistik der Integration (Tabellen statistics / statistics_meta,
statistic_id "finanzcheck:*"). Nur aggregierte Werte, keine Nummern oder Einzelposten.
Datenquelle: MariaDB (Home Assistant), wie bei den übrigen Dashboards (Variable ${DS_MARIADB}).
"""

from __future__ import annotations

import json
import sys

DS = {"type": "mysql", "uid": "${DS_MARIADB}"}
FROM = "FROM statistics s JOIN statistics_meta m ON m.id = s.metadata_id"
FRESH = "AND s.start_ts >= $__unixEpochTo() - 259200"  # nur aktuell geführte Reihen (Ende des Grafana-Zeitbereichs, nicht DB-Uhr)
LAST = "AND s.start_ts = (SELECT MAX(s2.start_ts) FROM statistics s2 WHERE s2.metadata_id = s.metadata_id AND s2.start_ts <= $__unixEpochTo())"


def series_sql(where: str) -> str:
    return (f"SELECT FROM_UNIXTIME(s.start_ts) AS time, REPLACE(m.name, 'FinanzCheck ', '') AS metric, s.mean AS value\n"
            f"{FROM}\nWHERE {where}\n  AND $__unixEpochFilter(s.start_ts)\nORDER BY s.start_ts ASC")


def cat_sql(where: str) -> str:
    return (f"SELECT FROM_UNIXTIME(s.start_ts) AS time, REPLACE(m.name, 'FinanzCheck Ausgaben: ', '') AS metric, s.mean AS value\n"
            f"{FROM}\nWHERE {where}\n  AND $__unixEpochFilter(s.start_ts)\nORDER BY s.start_ts ASC")


# Fixkosten-Kategorien (T-155): Mehrfachauswahl-Variable $fix; "(keine)" ist der Platzhalter, damit die Abfragen nie leer laufen
FIX_VAR_SQL = ("SELECT '(keine)' AS __text, '__keine__' AS __value\nUNION ALL\n"
               "SELECT REPLACE(m.name, 'FinanzCheck Ausgaben: ', '') AS __text, m.statistic_id AS __value\n"
               "FROM statistics_meta m WHERE m.statistic_id REGEXP '^finanzcheck:cat_'")
LAUFEND = "m.statistic_id REGEXP '^finanzcheck:cat_' AND m.statistic_id NOT IN (${fix:sqlstring})"
FIXKOSTEN = "m.statistic_id REGEXP '^finanzcheck:cat_' AND m.statistic_id IN (${fix:sqlstring})"


def one(stat_id: str) -> str:
    return series_sql(f"m.statistic_id = 'finanzcheck:{stat_id}'")


def rx(pattern: str) -> str:
    return series_sql(f"m.statistic_id REGEXP '{pattern}'")


def target(sql: str, fmt: str = "time_series", ref: str = "A") -> dict:
    return {"refId": ref, "datasource": DS, "format": fmt, "rawSql": sql, "rawQuery": True, "editorMode": "code"}


_id = 0


def panel(kind: str, title: str, x: int, y: int, w: int, h: int, targets: list[dict], desc: str = "", fc: dict | None = None,
          options: dict | None = None, **extra) -> dict:
    global _id
    _id += 1
    p = {"id": _id, "type": kind, "title": title, "description": desc, "gridPos": {"x": x, "y": y, "w": w, "h": h},
         "datasource": DS, "targets": targets,
         "fieldConfig": fc or {"defaults": {"unit": "currencyEUR", "decimals": 0}, "overrides": []}, "options": options or {}}
    p.update(extra)
    return p


def stat(title: str, stat_id: str, x: int, desc: str, color_mode: str = "value", thresholds: list | None = None, sql: str | None = None) -> dict:
    fc = {"defaults": {"unit": "currencyEUR", "decimals": 0, "color": {"mode": "thresholds"},
                       "thresholds": {"mode": "absolute", "steps": thresholds or [{"color": "#7e57c2", "value": None}]}}, "overrides": []}
    return panel("stat", title, x, 0, 3, 4, [target(sql or one(stat_id))], desc, fc,
                 {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}, "colorMode": color_mode,
                  "graphMode": "area", "textMode": "value", "justifyMode": "auto"})


def colors(**by_name: str) -> list[dict]:
    """Feste Farben je Reihe (Name wie in der Legende), z. B. Schulden rot, Guthaben grün."""
    return [{"matcher": {"id": "byName", "options": n}, "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": c}}]} for n, c in by_name.items()]


def ts(title: str, x: int, y: int, w: int, sql: str, desc: str = "", stacked: bool = False, bars: bool = False, time_from: str | None = None,
       overrides: list[dict] | None = None) -> dict:
    custom = {"drawStyle": "bars" if bars else "line", "lineWidth": 2, "fillOpacity": 25 if (stacked or bars) else 10, "showPoints": "never",
              "stacking": {"mode": "normal" if stacked else "none", "group": "A"}, "spanNulls": True}
    fc = {"defaults": {"unit": "currencyEUR", "decimals": 0, "custom": custom}, "overrides": overrides or []}
    p = panel("timeseries", title, x, y, w, 9, [target(sql)], desc, fc,
              {"legend": {"displayMode": "table", "placement": "bottom", "calcs": ["lastNotNull"]}, "tooltip": {"mode": "multi", "sort": "desc"}})
    if time_from:
        p["timeFrom"] = time_from
    return p


def _saldo(kind: str, label: str) -> str:
    inc, exp = f"finanzcheck:{kind}_income_month", f"finanzcheck:{kind}_expense_month"
    return (f"SELECT FROM_UNIXTIME(s.start_ts) AS time, '{label}' AS metric,\n"
            f"  SUM(CASE WHEN m.statistic_id = '{inc}' THEN s.mean ELSE -s.mean END) AS value\n"
            f"{FROM}\nWHERE m.statistic_id IN ('{inc}','{exp}')\n  AND $__unixEpochFilter(s.start_ts)\n"
            f"GROUP BY s.start_ts\nHAVING COUNT(DISTINCT m.statistic_id) = 2")


BUDGET_JOIN = ("LEFT JOIN statistics_meta mc ON mc.statistic_id = REPLACE(m.statistic_id, 'finanzcheck:budget_', 'finanzcheck:cat_')\n"
               "LEFT JOIN statistics c ON c.metadata_id = mc.id AND c.start_ts = s.start_ts")
FRESH_MONTH = "AND s.start_ts >= $__unixEpochTo() - 3024000"  # Monatsreihen: nur Budgets, die im letzten Monat noch geführt wurden (35 Tage)

# Budgets (T-133): verfügbar = finanzcheck:budget_<kategorie>_month, ausgegeben = finanzcheck:cat_<kategorie>_month (gleicher Namensteil)
BUDGET_TABLE_SQL = ("SELECT REPLACE(m.name, 'FinanzCheck Budget: ', '') AS Kategorie, FROM_UNIXTIME(s.start_ts) AS Monat, s.mean AS Verfügbar,\n"
                    "  COALESCE(c.mean, 0) AS Ausgegeben, s.mean - COALESCE(c.mean, 0) AS Verbleibend,\n"
                    "  ROUND(COALESCE(c.mean, 0) / s.mean * 100, 0) AS Verbraucht\n"
                    f"{FROM}\n{BUDGET_JOIN}\n"
                    f"WHERE m.statistic_id REGEXP '^finanzcheck:budget_'\n  {LAST}\n  {FRESH_MONTH}\n  AND s.mean > 0\nORDER BY Verbraucht DESC")
BUDGET_LEFT_SQL = ("SELECT FROM_UNIXTIME(s.start_ts) AS time, REPLACE(m.name, 'FinanzCheck Budget: ', '') AS metric,\n"
                   "  s.mean - COALESCE(c.mean, 0) AS value\n"
                   f"{FROM}\n{BUDGET_JOIN}\n"
                   "WHERE m.statistic_id REGEXP '^finanzcheck:budget_'\n  AND $__unixEpochFilter(s.start_ts)\nORDER BY s.start_ts ASC")
CLASS_PIE_SQL = (f"SELECT REPLACE(m.name, 'FinanzCheck Anlageklasse ', '') AS metric, s.mean AS value\n{FROM}\n"
                 f"WHERE m.statistic_id REGEXP '^finanzcheck:class_'\n  {LAST}\n  {FRESH}\n  AND s.mean > 0\nORDER BY value DESC")


# Depot-Ergebnis je Monat (T-155): Gewinn seit Kauf am letzten Tag des Monats minus am letzten Tag des Vormonats (Käufe/Verkäufe heben sich heraus)
MONTH_GAIN_SQL = ("WITH daily AS (\n  SELECT s.start_ts AS ts, s.mean AS v, DATE_FORMAT(FROM_UNIXTIME(s.start_ts), '%Y-%m') AS ym\n"
                  f"  {FROM}\n  WHERE m.statistic_id = 'finanzcheck:portfolio_gain_all' AND $__unixEpochFilter(s.start_ts)),\n"
                  "last_day AS (SELECT ym, MAX(ts) AS ts FROM daily GROUP BY ym),\n"
                  "ends AS (SELECT l.ym AS ym, l.ts AS ts, d.v AS v FROM last_day l JOIN daily d ON d.ts = l.ts)\n"
                  "SELECT FROM_UNIXTIME(ts) AS time, 'Ergebnis im Monat' AS metric, v - LAG(v) OVER (ORDER BY ym) AS value\nFROM ends\nORDER BY ts")
# Fixkosten (Posten: Ausgaben, Sparen, Vorsorge; Ist) gegen laufende Ausgaben (ohne Posten) je Monat
FIX_VS_VAR_SQL = ("SELECT FROM_UNIXTIME(s.start_ts) AS time,\n"
                  "  CASE WHEN m.statistic_id = 'finanzcheck:variable_expense_month' THEN 'Laufende Ausgaben' ELSE 'Fixkosten, Sparen, Vorsorge' END AS metric,\n"
                  "  SUM(s.mean) AS value\n"
                  f"{FROM}\nWHERE m.statistic_id IN ('finanzcheck:variable_expense_month','finanzcheck:actual_expense_month','finanzcheck:actual_saving_month','finanzcheck:actual_provision_month')\n"
                  "  AND $__unixEpochFilter(s.start_ts)\nGROUP BY s.start_ts, metric\nORDER BY s.start_ts ASC")
# Sparquote je Monat: (Ist Sparen + Ist Vorsorge) / Ist Einnahmen
SAVING_RATE_SQL = ("SELECT FROM_UNIXTIME(s.start_ts) AS time, 'Sparquote' AS metric,\n"
                   "  100 * SUM(CASE WHEN m.statistic_id IN ('finanzcheck:actual_saving_month','finanzcheck:actual_provision_month') THEN s.mean ELSE 0 END)\n"
                   "  / SUM(CASE WHEN m.statistic_id = 'finanzcheck:actual_income_month' THEN s.mean ELSE 0 END) AS value\n"
                   f"{FROM}\nWHERE m.statistic_id IN ('finanzcheck:actual_saving_month','finanzcheck:actual_provision_month','finanzcheck:actual_income_month')\n"
                   "  AND $__unixEpochFilter(s.start_ts)\nGROUP BY s.start_ts\n"
                   "HAVING SUM(CASE WHEN m.statistic_id = 'finanzcheck:actual_income_month' THEN s.mean ELSE 0 END) > 0\nORDER BY s.start_ts ASC")


def cat_pie_sql(where: str) -> str:
    return ("SELECT REPLACE(m.name, 'FinanzCheck Ausgaben: ', '') AS metric, SUM(s.mean) AS value\n"
            f"{FROM}\nWHERE {where}\n  AND $__unixEpochFilter(s.start_ts)\n"
            "GROUP BY m.id, m.name\nHAVING SUM(s.mean) > 0\nORDER BY value DESC")


SALDO_SQL = _saldo("plan", "Saldo Plan") + "\nUNION ALL\n" + _saldo("actual", "Saldo Ist") + "\nORDER BY time ASC"


def build() -> dict:
    pie_opts = {"pieType": "donut", "legend": {"displayMode": "table", "placement": "right", "values": ["value", "percent"]},
                "reduceOptions": {"values": True, "calcs": [], "fields": "/^value$/"}, "tooltip": {"mode": "single"}}
    green_red = [{"color": "#c62828", "value": None}, {"color": "#2e7d32", "value": 0}]
    panels = [
        stat("Vermögen gesamt", "net_worth", 0, "Depotwert + Kontostände (Statistik finanzcheck:net_worth)."),
        stat("Depotwert", "portfolio_value", 3, "Bestand x letzter bekannter Kurs, alle aktiven Positionen."),
        stat("Kontostände", "accounts_total", 6, "Summe der letzten bekannten Stände aller aktiven Konten."),
        stat("Einstand Depot", "portfolio_cost", 9, "Kostenbasis nach FIFO ab dem Startdatum der Gewinnrechnung (Bestand zum Kurs dieses Tages, danach echte Käufe)."),
        stat("Gewinn/Verlust seit Kauf", "portfolio_gain_all", 12,
             "Offen plus realisiert plus der manuell eingetragene historische Gewinn/Verlust, gerechnet ab dem Startdatum der Gewinnrechnung (Entität „Gewinnrechnung ab“).",
             "value", green_red),
        stat("Gewinn/Verlust im Monat", "", 15,
             "Veränderung des Gewinns seit Kauf im laufenden Monat (Käufe und Verkäufe heben sich heraus). Braucht Statistik ab dem letzten Tag des Vormonats.",
             "value", green_red, sql=MONTH_GAIN_SQL),
        stat("Ausgaben Plan (laufender Monat)", "plan_expense_month", 18, "Geplante Ausgaben des aktuellen Monats."),
        stat("Ausgaben Ist (laufender Monat)", "actual_expense_month", 21, "Bisher bezahlte Ausgaben-Posten des aktuellen Monats (ohne Sparen und Vorsorge)."),

        ts("Vermögensverlauf", 0, 4, 16, series_sql("m.statistic_id IN ('finanzcheck:net_worth','finanzcheck:portfolio_value','finanzcheck:accounts_total')"),
           "Tageswerte aus Kontoständen, Buchungen und Kursen. Vor dem ersten Eintrag ist der Verlauf leer."),
        panel("piechart", "Aufteilung aktuell", 16, 4, 8, 9,
              [target(f"SELECT REPLACE(m.name, 'FinanzCheck ', '') AS metric, s.mean AS value\n{FROM}\n"
                      f"WHERE m.statistic_id REGEXP '^finanzcheck:(depot|account)_'\n  {LAST}\n  {FRESH}\n  AND s.mean > 0\nORDER BY value DESC", "table")],
              "Letzte Werte je Depot und Konto.", options=pie_opts),

        ts("Depotwert je Inhaber", 0, 13, 12,
           series_sql("m.statistic_id REGEXP '^finanzcheck:owner_' AND m.statistic_id <> 'finanzcheck:owner_ohne_inhaber'"), "Gemeinschaftsdepots erscheinen als eigener Inhaber (z. B. Anna+Ben).", stacked=True),
        ts("Depotwert je Depot", 12, 13, 12, rx("^finanzcheck:depot_"), stacked=True),

        ts("Plan vs. Ist: Ausgaben je Monat", 0, 22, 12, series_sql("m.statistic_id IN ('finanzcheck:plan_expense_month','finanzcheck:actual_expense_month')"),
           "Ist nur für Monate, in denen Ist-Beträge erfasst wurden (zugeordnete Umsätze oder von Hand eingetragen).", bars=True, time_from="13M"),
        ts("Plan vs. Ist: Einnahmen, Sparen, Vorsorge je Monat", 12, 22, 12,
           series_sql("m.statistic_id REGEXP '^finanzcheck:(plan|actual)_(income|saving|provision)_month$'"),
           "Plan und Ist (aus zugeordneten Umsätzen) je Richtung. Ist nur für Monate mit erfassten Beträgen.", bars=True, time_from="13M"),

        ts("Einnahmen, Ausgaben, Sparen, Vorsorge (Plan je Monat)", 0, 31, 12,
           series_sql("m.statistic_id REGEXP '^finanzcheck:plan_(expense|income|saving|provision)_month$'"), bars=True, time_from="13M"),
        ts("Saldo je Monat (Einnahmen minus Ausgaben)", 12, 31, 12, SALDO_SQL,
           "Plan: geplante Einnahmen minus geplante Ausgaben je Monat. Ist: nur für Monate, in denen Ist-Beträge für Einnahmen und Ausgaben erfasst sind. "
           "Sparen und Vorsorge zählen nicht als Ausgaben.", bars=True, time_from="13M", overrides=colors(**{"Saldo Plan": "blue", "Saldo Ist": "orange"})),

        ts("Fixkosten gegen laufende Ausgaben je Monat", 0, 40, 12, FIX_VS_VAR_SQL,
           "Fixkosten, Sparen und Vorsorge (Ist der Posten) gegen laufende Ausgaben (Umsätze ohne Posten), gestapelt. Die Summe ist alles, was vom Konto abgeht, ohne Umbuchungen auf eigene Konten.",
           stacked=True, bars=True, time_from="13M", overrides=colors(**{"Fixkosten, Sparen, Vorsorge": "blue", "Laufende Ausgaben": "purple"})),
        panel("timeseries", "Sparquote je Monat", 12, 40, 12, 9, [target(SAVING_RATE_SQL)],
              "Anteil von Sparen und Vorsorge (Ist) an den Einnahmen (Ist) je Monat. Nur Monate mit erfassten Einnahmen.",
              {"defaults": {"unit": "percent", "decimals": 0, "custom": {"drawStyle": "bars", "fillOpacity": 25, "lineWidth": 2, "showPoints": "never"}}, "overrides": []},
              {"legend": {"displayMode": "table", "placement": "bottom", "calcs": ["lastNotNull"]}, "tooltip": {"mode": "multi", "sort": "desc"}}, timeFrom="13M"),

        ts("Laufende Ausgaben pro Monat nach Kategorie", 0, 49, 16, cat_sql(LAUFEND),
           "Abgänge vom Konto je Kategorie, die nicht als Fixkosten gelten (Variable „Fixkosten-Kategorien“ oben; ohne Umbuchungen auf eigene Konten, Erstattungen mindern). "
           "Ohne Auswahl erscheinen alle Kategorien hier.", stacked=True, bars=True, time_from="13M"),
        panel("piechart", "Laufende Ausgaben nach Kategorie im Zeitraum", 16, 49, 8, 9, [target(cat_pie_sql(LAUFEND), "table")],
              "Summe je Kategorie im gewählten Zeitraum (oben rechts einstellbar), ohne die als Fixkosten gewählten Kategorien.", options=pie_opts),
        ts("Fixkosten, Sparen und Vorsorge pro Monat nach Kategorie", 0, 58, 16, cat_sql(FIXKOSTEN),
           "Die Kategorien, die oben in der Variable „Fixkosten-Kategorien“ gewählt sind (typisch: Kategorien mit Posten, Sparen und Vorsorge). "
           "Ohne Auswahl bleibt das Panel leer.", stacked=True, bars=True, time_from="13M"),
        panel("piechart", "Fixkosten, Sparen und Vorsorge nach Kategorie im Zeitraum", 16, 58, 8, 9, [target(cat_pie_sql(FIXKOSTEN), "table")],
              "Summe je gewählter Fixkosten-Kategorie im gewählten Zeitraum.", options=pie_opts),

        ts("Kontostände je Konto", 0, 67, 12, rx("^finanzcheck:account_")),
        panel("table", "Aktuelle Werte je Depot und Konto", 12, 67, 12, 9,
              [target(f"SELECT REPLACE(m.name, 'FinanzCheck ', '') AS Name, s.mean AS Wert, FROM_UNIXTIME(s.start_ts) AS Stand\n{FROM}\n"
                      f"WHERE m.statistic_id REGEXP '^finanzcheck:(depot|account)_'\n  {LAST}\n  {FRESH}\nORDER BY Wert DESC", "table")],
              fc={"defaults": {"unit": "currencyEUR", "decimals": 2}, "overrides": [{"matcher": {"id": "byName", "options": "Stand"}, "properties": [{"id": "unit", "value": "dateTimeAsLocal"}]}]},
              options={"showHeader": True, "footer": {"show": True, "reducer": ["sum"], "fields": ["Wert"]}}),

        ts("Guthaben und Schulden", 0, 76, 12, series_sql("m.statistic_id IN ('finanzcheck:accounts_assets','finanzcheck:accounts_liabilities')"),
           "Guthaben auf Konten und Schulden (Konten mit Verbindlichkeit) getrennt, beides als positiver Betrag. Das Vermögen gesamt zieht die Schulden ab. "
           "Die Reihen gibt es ab Version 0.19.0; ältere Werte entstehen mit „Statistik neu aufbauen“.", overrides=colors(**{"Guthaben auf Konten": "green", "Schulden": "red"})),
        panel("table", "Ausgaben Plan im Jahresvergleich (je Monat)", 12, 76, 12, 9,
              [target("SELECT DATE_FORMAT(FROM_UNIXTIME(s.start_ts), '%m') AS Monat,\n"
                      "  SUM(CASE WHEN YEAR(FROM_UNIXTIME(s.start_ts)) = YEAR(FROM_UNIXTIME($__unixEpochTo())) - 2 THEN s.mean END) AS Vorvorjahr,\n"
                      "  SUM(CASE WHEN YEAR(FROM_UNIXTIME(s.start_ts)) = YEAR(FROM_UNIXTIME($__unixEpochTo())) - 1 THEN s.mean END) AS Vorjahr,\n"
                      "  SUM(CASE WHEN YEAR(FROM_UNIXTIME(s.start_ts)) = YEAR(FROM_UNIXTIME($__unixEpochTo())) THEN s.mean END) AS `Dieses Jahr`\n"
                      f"{FROM}\nWHERE m.statistic_id = 'finanzcheck:plan_expense_month'\nGROUP BY Monat\nORDER BY Monat", "table")],
              "Geplante Ausgaben je Kalendermonat; Jahre relativ zum heutigen Datum.",
              fc={"defaults": {"unit": "currencyEUR", "decimals": 0}, "overrides": []},
              options={"showHeader": True, "footer": {"show": True, "reducer": ["sum"], "fields": ["Vorvorjahr", "Vorjahr", "Dieses Jahr"]}}),

        ts("Gewinne/Verluste Depot gesamt", 0, 85, 12, series_sql("m.statistic_id IN ('finanzcheck:portfolio_gain_all','finanzcheck:portfolio_unrealized','finanzcheck:portfolio_realized')"),
           "Hauptreihe „seit Kauf“ (offen plus realisiert plus manuell eingetragener historischer Gewinn/Verlust), dazu offen (Depotwert minus Einstand) und realisiert (Verkäufe). "
           "Gerechnet ab dem Startdatum der Gewinnrechnung, davor ist der Wert 0."),
        ts("Gewinne/Verluste je Depot (seit Kauf)", 12, 85, 12, series_sql("m.statistic_id REGEXP '^finanzcheck:depotgainall_'"),
           "Je Depot: offen (Depotwert minus Einstand) plus realisiert plus der manuell eingetragene historische Gewinn/Verlust. Die Kurve beginnt am Startdatum der Gewinnrechnung."),
        panel("timeseries", "Depot: Gewinn/Verlust je Monat", 0, 94, 12, 9, [target(MONTH_GAIN_SQL)],
              "Veränderung des Gewinns seit Kauf von Monatsende zu Monatsende (der laufende Monat bis heute). Käufe und Verkäufe heben sich heraus. "
              "Braucht Tageswerte der Reihe „seit Kauf“ und den Monat davor im gewählten Zeitraum.",
              {"defaults": {"unit": "currencyEUR", "decimals": 0, "custom": {"drawStyle": "bars", "fillOpacity": 25, "lineWidth": 2, "showPoints": "never"},
                            "color": {"mode": "thresholds"}, "thresholds": {"mode": "absolute", "steps": [{"color": "#c62828", "value": None}, {"color": "#2e7d32", "value": 0}]}}, "overrides": []},
              {"legend": {"displayMode": "list", "placement": "bottom"}, "tooltip": {"mode": "multi", "sort": "desc"}}),
        ts("Depot-Ausschüttungen (kumuliert)", 12, 94, 12, one("portfolio_distributions"),
           "Erhaltene Ausschüttungen und Dividenden (netto) der aktiven Positionen, aufsummiert. Reihe ab Version 0.20.0, ältere Werte entstehen mit „Statistik neu aufbauen“."),

        panel("table", "Budgets: ausgegeben und verbleibend", 0, 103, 12, 9, [target(BUDGET_TABLE_SQL, "table")],
              "Je Kategorie mit Budget der letzte Monat im gewählten Zeitraum: verfügbar (Budget plus Übertrag), ausgegeben, verbleibend (negativ = überschritten) und Prozent verbraucht. "
              "Aus den Reihen budget_<Kategorie>_month (ab Version 0.19.0, „Statistik neu aufbauen“) und cat_<Kategorie>_month.",
              fc={"defaults": {"unit": "currencyEUR", "decimals": 0}, "overrides": [
                  {"matcher": {"id": "byName", "options": "Monat"}, "properties": [{"id": "unit", "value": "dateTimeAsLocal"}]},
                  {"matcher": {"id": "byName", "options": "Verbraucht"}, "properties": [{"id": "unit", "value": "percent"}, {"id": "custom.cellOptions", "value": {"type": "color-text"}},
                   {"id": "thresholds", "value": {"mode": "absolute", "steps": [{"color": "green", "value": None}, {"color": "orange", "value": 80}, {"color": "red", "value": 100.01}]}},
                   {"id": "color", "value": {"mode": "thresholds"}}]}]},
              options={"showHeader": True}),
        ts("Budget verbleibend je Monat", 12, 103, 12, BUDGET_LEFT_SQL,
           "Verfügbares Budget minus Ausgaben je Kategorie und Monat; unter 0 ist das Budget überschritten. Monate ohne Ausgaben zählen mit 0 Ausgaben.", bars=True, time_from="13M"),
        panel("piechart", "Aufteilung nach Anlageklasse", 0, 112, 8, 9, [target(CLASS_PIE_SQL, "table")],
              "Aktueller Depotwert je Anlageklasse (Feld „Anlageklasse“ der Position, leer = „Ohne Anlageklasse“). Reihen class_<Anlageklasse> ab Version 0.19.0, „Statistik neu aufbauen“.",
              options=pie_opts),
        ts("Anlageklasse im Zeitverlauf", 8, 112, 16, rx("^finanzcheck:class_").replace("REPLACE(m.name, 'FinanzCheck ', '')", "REPLACE(m.name, 'FinanzCheck Anlageklasse ', '')"),
           "Depotwert je Anlageklasse über die Zeit, gestapelt (die Summe ist der Depotwert).", stacked=True),
    ]
    templating = {"list": [{
        "name": "fix", "label": "Fixkosten-Kategorien", "type": "query", "datasource": DS, "query": FIX_VAR_SQL, "definition": FIX_VAR_SQL,
        "multi": True, "includeAll": False, "refresh": 2, "sort": 1, "hide": 0,
        "current": {"selected": True, "text": ["(keine)"], "value": ["__keine__"]},
        "description": "Kategorien, die als Fixkosten gelten (Kategorien mit Posten, Sparen, Vorsorge). Einmal wählen und das Dashboard speichern."}]}
    return {
        "__inputs": [{"name": "DS_MARIADB", "label": "MariaDB (Home Assistant)",
                      "description": "Home Assistant Recorder DB (statistics / statistics_meta)", "type": "datasource",
                      "pluginId": "mysql", "pluginName": "MySQL"}],
        "__requires": [{"type": "grafana", "id": "grafana", "name": "Grafana", "version": "9.0.0"},
                       {"type": "datasource", "id": "mysql", "name": "MySQL", "version": "1.0.0"}],
        "title": "FinanzCheck – Vermögen & Haushalt", "uid": "finanzcheck-vermoegen",
        "tags": ["finanzcheck", "home-assistant", "privat"], "timezone": "browser", "schemaVersion": 39, "version": 8,
        "refresh": "1h", "time": {"from": "now-6M", "to": "now"}, "editable": True, "graphTooltip": 1,
        "annotations": {"list": []}, "templating": templating, "panels": panels,
    }


if __name__ == "__main__":
    dash = build()
    with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as f:
        json.dump(dash, f, ensure_ascii=False, indent=1)
    print(f"{len(dash['panels'])} Panels geschrieben: {sys.argv[1]}")
