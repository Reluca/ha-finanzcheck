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


def stat(title: str, stat_id: str, x: int, desc: str, color_mode: str = "value", thresholds: list | None = None) -> dict:
    fc = {"defaults": {"unit": "currencyEUR", "decimals": 0, "color": {"mode": "thresholds"},
                       "thresholds": {"mode": "absolute", "steps": thresholds or [{"color": "#7e57c2", "value": None}]}}, "overrides": []}
    return panel("stat", title, x, 0, 4, 4, [target(one(stat_id))], desc, fc,
                 {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}, "colorMode": color_mode,
                  "graphMode": "area", "textMode": "value", "justifyMode": "auto"})


def ts(title: str, x: int, y: int, w: int, sql: str, desc: str = "", stacked: bool = False, bars: bool = False, time_from: str | None = None) -> dict:
    custom = {"drawStyle": "bars" if bars else "line", "lineWidth": 2, "fillOpacity": 25 if (stacked or bars) else 10, "showPoints": "never",
              "stacking": {"mode": "normal" if stacked else "none", "group": "A"}, "spanNulls": True}
    fc = {"defaults": {"unit": "currencyEUR", "decimals": 0, "custom": custom}, "overrides": []}
    p = panel("timeseries", title, x, y, w, 9, [target(sql)], desc, fc,
              {"legend": {"displayMode": "table", "placement": "bottom", "calcs": ["lastNotNull"]}, "tooltip": {"mode": "multi", "sort": "desc"}})
    if time_from:
        p["timeFrom"] = time_from
    return p


def build() -> dict:
    panels = [
        stat("Vermögen gesamt", "net_worth", 0, "Depotwert + Kontostände (Statistik finanzcheck:net_worth)."),
        stat("Depotwert", "portfolio_value", 4, "Bestand x letzter bekannter Kurs, alle aktiven Positionen."),
        stat("Kontostände", "accounts_total", 8, "Summe der letzten bekannten Stände aller aktiven Konten."),
        stat("Einstand Depot", "portfolio_cost", 12, "Kostenbasis nach FIFO ab dem Startdatum der Gewinnrechnung (Bestand zum Kurs dieses Tages, danach echte Käufe)."),
        stat("Gewinn/Verlust offen", "portfolio_unrealized", 16, "Depotwert minus Einstand, gerechnet ab dem Startdatum der Gewinnrechnung (Entität „Gewinnrechnung ab“). Davor ist der Wert 0.",
             "value", [{"color": "#c62828", "value": None}, {"color": "#2e7d32", "value": 0}]),
        stat("Ausgaben Plan (laufender Monat)", "plan_expense_month", 20, "Geplante Ausgaben des aktuellen Monats."),

        ts("Vermögensverlauf", 0, 4, 16, series_sql("m.statistic_id IN ('finanzcheck:net_worth','finanzcheck:portfolio_value','finanzcheck:accounts_total')"),
           "Tageswerte aus Kontoständen, Buchungen und Kursen. Vor dem ersten Eintrag ist der Verlauf leer."),
        panel("piechart", "Aufteilung aktuell", 16, 4, 8, 9,
              [target(f"SELECT REPLACE(m.name, 'FinanzCheck ', '') AS metric, s.mean AS value\n{FROM}\n"
                      f"WHERE m.statistic_id REGEXP '^finanzcheck:(depot|account)_'\n  {LAST}\n  {FRESH}\n  AND s.mean > 0\nORDER BY value DESC", "table")],
              "Letzte Werte je Depot und Konto.",
              options={"pieType": "donut", "legend": {"displayMode": "table", "placement": "right", "values": ["value", "percent"]},
                       "reduceOptions": {"values": True, "calcs": [], "fields": "/^value$/"}, "tooltip": {"mode": "single"}}),

        ts("Depotwert je Inhaber", 0, 13, 12,
           series_sql("m.statistic_id REGEXP '^finanzcheck:owner_' AND m.statistic_id <> 'finanzcheck:owner_ohne_inhaber'"), "Gemeinschaftsdepots erscheinen als eigener Inhaber (Anna+Ben).", stacked=True),
        ts("Depotwert je Depot", 12, 13, 12, rx("^finanzcheck:depot_"), stacked=True),

        ts("Plan vs. Ist: Ausgaben je Monat", 0, 22, 12, series_sql("m.statistic_id IN ('finanzcheck:plan_expense_month','finanzcheck:actual_expense_month')"),
           "Ist nur für Monate, in denen Ist-Beträge erfasst wurden.", bars=True, time_from="13M"),
        ts("Einnahmen, Ausgaben, Sparen, Vorsorge (Plan je Monat)", 12, 22, 12,
           series_sql("m.statistic_id REGEXP '^finanzcheck:plan_(expense|income|saving|provision)_month$'"), bars=True, time_from="13M"),

        ts("Kontostände je Konto", 0, 31, 12, rx("^finanzcheck:account_")),
        panel("table", "Aktuelle Werte je Depot und Konto", 12, 31, 12, 9,
              [target(f"SELECT REPLACE(m.name, 'FinanzCheck ', '') AS Name, s.mean AS Wert, FROM_UNIXTIME(s.start_ts) AS Stand\n{FROM}\n"
                      f"WHERE m.statistic_id REGEXP '^finanzcheck:(depot|account)_'\n  {LAST}\n  {FRESH}\nORDER BY Wert DESC", "table")],
              fc={"defaults": {"unit": "currencyEUR", "decimals": 2}, "overrides": [{"matcher": {"id": "byName", "options": "Stand"}, "properties": [{"id": "unit", "value": "dateTimeAsLocal"}]}]},
              options={"showHeader": True, "footer": {"show": True, "reducer": ["sum"], "fields": ["Wert"]}}),

        ts("Wofür geht das Geld pro Monat? (nach Kategorie)", 0, 49, 16, cat_sql("m.statistic_id REGEXP '^finanzcheck:cat_'"),
           "Alle Abgänge vom Konto je Kategorie (Fixposten und laufende Ausgaben, ohne Umbuchungen auf eigene Konten; Erstattungen mindern). "
           "Bank-Umsätze werden über Posten oder Regeln einer Kategorie zugeordnet.", stacked=True, bars=True, time_from="13M"),
        panel("piechart", "Ausgaben nach Kategorie im Zeitraum", 16, 49, 8, 9,
              [target("SELECT REPLACE(m.name, 'FinanzCheck Ausgaben: ', '') AS metric, SUM(s.mean) AS value\n"
                      f"{FROM}\nWHERE m.statistic_id REGEXP '^finanzcheck:cat_'\n  AND $__unixEpochFilter(s.start_ts)\n"
                      "GROUP BY m.id, m.name\nHAVING SUM(s.mean) > 0\nORDER BY value DESC", "table")],
              "Summe der Ausgaben je Kategorie im gewählten Zeitraum (oben rechts einstellbar).",
              options={"pieType": "donut", "legend": {"displayMode": "table", "placement": "right", "values": ["value", "percent"]},
                       "reduceOptions": {"values": True, "calcs": [], "fields": "/^value$/"}, "tooltip": {"mode": "single"}}),
        ts("Gewinne/Verluste Depot gesamt", 0, 67, 12, series_sql("m.statistic_id IN ('finanzcheck:portfolio_gain_all','finanzcheck:portfolio_gain_total','finanzcheck:portfolio_unrealized','finanzcheck:portfolio_realized')"),
           "Gerechnet ab dem Startdatum der Gewinnrechnung: offen (Depotwert minus Einstand), realisiert (Verkäufe) und die Summe. Davor ist der Wert 0. „Seit Kauf“ addiert dazu den manuell eingetragenen historischen Gewinn/Verlust je Position."),
        ts("Gewinne/Verluste je Depot (seit Kauf)", 12, 67, 12, series_sql("m.statistic_id REGEXP '^finanzcheck:depotgainall_'"),
           "Je Depot: offen (Depotwert minus Einstand) plus realisiert plus der manuell eingetragene historische Gewinn/Verlust. Die Kurve beginnt am Startdatum der Gewinnrechnung."),
        panel("table", "Ausgaben Plan im Jahresvergleich (je Monat)", 0, 58, 24, 9,
              [target("SELECT DATE_FORMAT(FROM_UNIXTIME(s.start_ts), '%m') AS Monat,\n"
                      "  SUM(CASE WHEN YEAR(FROM_UNIXTIME(s.start_ts)) = YEAR(FROM_UNIXTIME($__unixEpochTo())) - 2 THEN s.mean END) AS Vorvorjahr,\n"
                      "  SUM(CASE WHEN YEAR(FROM_UNIXTIME(s.start_ts)) = YEAR(FROM_UNIXTIME($__unixEpochTo())) - 1 THEN s.mean END) AS Vorjahr,\n"
                      "  SUM(CASE WHEN YEAR(FROM_UNIXTIME(s.start_ts)) = YEAR(FROM_UNIXTIME($__unixEpochTo())) THEN s.mean END) AS `Dieses Jahr`\n"
                      f"{FROM}\nWHERE m.statistic_id = 'finanzcheck:plan_expense_month'\nGROUP BY Monat\nORDER BY Monat", "table")],
              "Geplante Ausgaben je Kalendermonat; Jahre relativ zum heutigen Datum.",
              fc={"defaults": {"unit": "currencyEUR", "decimals": 0}, "overrides": []},
              options={"showHeader": True, "footer": {"show": True, "reducer": ["sum"], "fields": ["Vorvorjahr", "Vorjahr", "Dieses Jahr"]}}),
    ]
    return {
        "__inputs": [{"name": "DS_MARIADB", "label": "MariaDB (Home Assistant)",
                      "description": "Home Assistant Recorder DB (statistics / statistics_meta)", "type": "datasource",
                      "pluginId": "mysql", "pluginName": "MySQL"}],
        "__requires": [{"type": "grafana", "id": "grafana", "name": "Grafana", "version": "9.0.0"},
                       {"type": "datasource", "id": "mysql", "name": "MySQL", "version": "1.0.0"}],
        "title": "FinanzCheck – Vermögen & Haushalt", "uid": "finanzcheck-vermoegen",
        "tags": ["finanzcheck", "home-assistant", "privat"], "timezone": "browser", "schemaVersion": 39, "version": 5,
        "refresh": "1h", "time": {"from": "now-6M", "to": "now"}, "editable": True, "graphTooltip": 1,
        "annotations": {"list": []}, "templating": {"list": []}, "panels": panels,
    }


if __name__ == "__main__":
    dash = build()
    with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as f:
        json.dump(dash, f, ensure_ascii=False, indent=1)
    print(f"{len(dash['panels'])} Panels geschrieben: {sys.argv[1]}")
