# Schnittstellen: Sensoren, Statistik und Dienste

English: [API.en.md](API.en.md)

FinanzCheck bietet drei Wege, Daten in andere Systeme zu bringen. **MQTT gibt es bewusst nicht**: Home Assistant kann Sensoren und Dienste ohnehin selbst
weitergeben, und eine zusätzliche Verbindung würde Finanzdaten ohne Not an einen weiteren Dienst schicken.

## 1. Sensoren (nur Summen)
Alle Sensoren zeigen **nur Summen und Zähler**, keine Einzelumsätze. Sie sind Messwerte in der HA-Währung (EUR), außer den Zählern.

| Sensor (Schlüssel) | Bedeutung |
|---|---|
| `plan_expense`, `actual_expense`, `plan_income`, `actual_income`, `plan_balance` | Plan und Ist des Monats |
| `plan_provision`, `plan_expense_next` | Sparen/Vorsorge und Ausgaben-Plan des nächsten Monats |
| `variable_expense`, `upcoming_expense_open`, `forecast_expense` | laufende Ausgaben, noch offene fällige Ausgaben, Prognose |
| `portfolio_value`, `portfolio_cost`, `portfolio_unrealized`, `portfolio_realized`, `portfolio_hist`, `portfolio_gain_all`, `portfolio_distributions` | Depot |
| `accounts_total`, `net_worth` | Konten und Vermögen |
| `budget_over_count`, `budget_warn_count` | Zahl der Kategorien über Budget bzw. ab 80 % |
| `item_alert_count` | Zahl der Hinweise zu Fixposten (Betrag geändert, ausgeblieben, Kündigungsfrist, unerwartet) |
| `price_alert_count` | Zahl der Positionen außerhalb ihres Kursziels |
| `pending_confirm`, `price_date` | unbestätigte Umsätze, Datum des letzten Kurses |

### Beispiel: Benachrichtigung als Automation
```yaml
automation:
  - alias: FinanzCheck Hinweise
    trigger:
      - platform: numeric_state
        entity_id: sensor.finanzcheck_item_alert_count
        above: 0
    action:
      - service: notify.notify
        data:
          message: "FinanzCheck: Es gibt Hinweise zu Fixposten."
```
(Der Entitätsname hängt von deiner Installation ab; in den Entwicklerwerkzeugen unter *Zustände* nach `finanzcheck` suchen. Die Nachricht enthält bewusst keine Beträge.)

## 2. Langzeitstatistik `finanzcheck:*`
Tageswerte (Wert am Tagesende) und Monatswerte (Wert zum Monatsersten) in der Recorder-Datenbank. Archivierte Konten, Positionen und Posten sind ausgeschlossen.

| Statistik-ID | Inhalt |
|---|---|
| `finanzcheck:accounts_total`, `finanzcheck:net_worth` | Kontostände gesamt, Vermögen |
| `finanzcheck:portfolio_value`, `_cost`, `_unrealized`, `_realized`, `_gain_total`, `_gain_all` | Depot gesamt (Wert, Einstand, Gewinne) |
| `finanzcheck:depot_<id>`, `depotgain_<id>`, `depotgainall_<id>` | je Depot |
| `finanzcheck:owner_<name>` | Depotwert je Inhaber |
| `finanzcheck:account_<id>` | je Konto |
| `finanzcheck:plan_<richtung>_month`, `actual_<richtung>_month` | Plan/Ist je Richtung und Monat |
| `finanzcheck:variable_expense_month` | laufende Ausgaben je Monat |

Ein Neuaufbau (Panel „Statistik neu aufbauen“ oder Dienst `rebuild_statistics`) überschreibt dieselben Punkte und ist harmlos. Mit Demo-Daten wird nichts geschrieben.
Grafana: siehe [GRAFANA.md](GRAFANA.md).

## 3. Dienste
Alle Dienste mit Feldern und Rückgabewerten stehen in [DIENSTE.md](DIENSTE.md) (aus `services.yaml` erzeugt). Dienste mit Antwort (`SupportsResponse`) lassen sich in
Automationen mit `response_variable` auswerten. Dienste ändern Daten nur über dieselben Prüfungen wie das Panel.
