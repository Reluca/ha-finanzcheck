# Schnittstellen: Sensoren, Statistik und Dienste

English: [API.en.md](API.en.md)

FinanzCheck bietet drei Wege, Daten in andere Systeme zu bringen. **MQTT gibt es bewusst nicht**: Home Assistant kann Sensoren und Dienste ohnehin selbst
weitergeben, und eine zusätzliche Verbindung würde Finanzdaten ohne Not an einen weiteren Dienst schicken.

## 1. Sensoren (nur Summen)
Alle Sensoren zeigen **nur Summen und Zähler**, keine Einzelumsätze. Sie sind Messwerte in der HA-Währung (EUR), außer den Zählern.

| Sensor (Schlüssel) | Bedeutung |
|---|---|
| `plan_expense`, `actual_expense`, `plan_income`, `actual_income`, `plan_balance` | Plan und Ist des Monats |
| `plan_provision`, `actual_provision`, `plan_expense_next` | Sparen/Vorsorge (Plan und Ist des Monats) und Ausgaben-Plan des nächsten Monats |
| `variable_expense`, `upcoming_expense_open`, `forecast_expense` | laufende Ausgaben, noch offene fällige Ausgaben, Prognose |
| `portfolio_value`, `portfolio_cost`, `portfolio_unrealized`, `portfolio_realized`, `portfolio_hist`, `portfolio_gain_all`, `portfolio_month_gain` (Ergebnis im aktuellen Monat), `portfolio_distributions` | Depot |
| `accounts_total`, `net_worth` | Konten (nach Abzug der Schulden) und Vermögen |
| `accounts_assets`, `accounts_liabilities` | Guthaben auf Konten und Schulden (Konten mit Verbindlichkeit) getrennt, beides als positiver Betrag |
| `budget_over_count`, `budget_warn_count` | Zahl der Kategorien über Budget bzw. ab 80 % |
| `item_alert_count` | Zahl der Hinweise zu Fixposten (Betrag geändert, ausgeblieben, Kündigungsfrist, unerwartet, Vertrag abgelaufen) |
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
| `finanzcheck:accounts_total`, `finanzcheck:net_worth` | Kontostände gesamt (Schulden abgezogen), Vermögen |
| `finanzcheck:accounts_assets`, `finanzcheck:accounts_liabilities` | Guthaben auf Konten, Schulden (positiver Betrag), ab 0.19.0 |
| `finanzcheck:portfolio_value`, `_cost`, `_unrealized`, `_realized`, `_gain_total`, `_gain_all` | Depot gesamt (Wert, Einstand, Gewinne) |
| `finanzcheck:portfolio_distributions` | erhaltene Ausschüttungen (netto) kumuliert |
| `finanzcheck:depot_<id>`, `depotgain_<id>`, `depotgainall_<id>` | je Depot |
| `finanzcheck:owner_<name>` | Depotwert je Inhaber |
| `finanzcheck:class_<anlageklasse>` | Depotwert je Anlageklasse (Feld „Anlageklasse“ der Position, leer = „Ohne Anlageklasse“; Name = Kleinschreibung ohne Sonderzeichen, z. B. `class_aktien`), ab 0.19.0 |
| `finanzcheck:account_<id>` | je Konto |
| `finanzcheck:plan_<richtung>_month`, `actual_<richtung>_month` | Plan/Ist je Richtung und Monat |
| `finanzcheck:variable_expense_month` | laufende Ausgaben je Monat |
| `finanzcheck:cat_<kategorie>_month` | Ausgaben je Kategorie und Monat (Erstattungen mindern, Umbuchungen zählen nicht) |
| `finanzcheck:budget_<kategorie>_month` | verfügbares Budget (Budget plus Übertrag) je Kategorie und Monat, ab Budgetbeginn (`budget_from`, sonst ab dem ersten Monat mit Ausgaben) bis heute; nur Ausgaben-Kategorien mit Budget, nicht archiviert; gleicher Namensteil wie `cat_<kategorie>_month`, ab 0.19.0 |

Ein Neuaufbau (Panel „Statistik neu aufbauen“ oder Dienst `rebuild_statistics`) überschreibt dieselben Punkte und ist harmlos. Mit Demo-Daten wird nichts geschrieben.
Grafana: siehe [GRAFANA.md](GRAFANA.md).

## 3. Dienste
Alle Dienste mit Feldern und Rückgabewerten stehen in [DIENSTE.md](DIENSTE.md) (aus `services.yaml` erzeugt). Dienste mit Antwort (`SupportsResponse`) lassen sich in
Automationen mit `response_variable` auswerten. Dienste ändern Daten nur über dieselben Prüfungen wie das Panel. Nur lesende Dienste zur Regelerklärung (ab 0.19.0): `preview_rule` (Trefferliste einer noch nicht gespeicherten Regel), `get_rule_overview` (Treffer und „greift nie“ je Regel), `explain_booking` (warum ein Umsatz so zugeordnet ist).

## 4. Schnittstelle für Add-ons: `finanzcheck.import_transactions`
Ein Add-on (eigene Integration, z. B. ein Bankabruf) übergibt Umsätze und Salden direkt als Dienstdaten. Zugangsdaten bleiben beim Add-on. Die Verarbeitung ist dieselbe wie beim Datei-Import: Dubletten, gelöschte Umsätze, Regeln, Fixposten, Importprotokoll und Rückgängig. Der Dienst legt nie Konten an. **Standard ist der Probelauf** (`dry_run: true`).

```yaml
action: finanzcheck.import_transactions
data:
  version: 1
  source: mein-addon
  dry_run: true
  accounts:
    - iban: DE00123456780000000001
      transactions:
        - date: "2026-11-10"
          amount: -12.5
          counterparty: Testladen
          purpose: Einkauf
          type: Lastschrift
      balance:
        date: "2026-11-30"
        amount: 100.0
response_variable: ergebnis
```

| Feld | Pflicht | Bedeutung |
|---|---|---|
| `version` | ja | Version der Schnittstelle, derzeit `1` |
| `source` | ja | Name des Add-ons (bis 30 Zeichen), erscheint im Importprotokoll |
| `accounts` | ja | 1 bis 20 eigene Konten |
| `accounts[].iban` | ja | IBAN des eigenen Kontos, muss als Kontonummer in FinanzCheck stehen |
| `accounts[].transactions` | nein | Umsätze, zusammen höchstens 5000 je Aufruf |
| `accounts[].balance` | nein | `date`, `amount`, optional `currency` |
| `dry_run` | nein | Standard `true`: nur prüfen und berichten |
| `set_balances` | nein | Standard `false`: Salden nur anzeigen |

Je Umsatz: `date` (Buchungsdatum, `JJJJ-MM-TT`) und `amount` (Zahl, Ausgaben negativ) sind Pflicht. Optional: `valuta`, `currency`, `counterparty` (auf 70 Zeichen gekürzt), `purpose` (400), `iban` der Gegenseite, `type` (60), `status` (`booked` oder `pending`). Andere Felder werden abgelehnt.

- Vorgemerkte Umsätze (`pending`) und fremde Währungen werden gezählt und nicht übernommen.
- Den Dubletten-Schlüssel bildet FinanzCheck. Ein Add-on sollte deshalb Gegenseite und Zweck bei jedem Abruf gleich liefern.
- Liefern Sie je Konto alle Umsätze eines Tages gemeinsam: Zwei gleiche Umsätze werden nur so als zwei erkannt.
- Antwort u. a.: `neu`, `duplikate`, `konten`, `unbekannte_konten` (nur die letzten 4 Stellen), `unbekannte_konten_iban` (volle IBAN), `vorgemerkt_uebersprungen`, `fremdwaehrung_uebersprungen`, `staende`, `staende_zu_setzen`, `protokoll_id` (nur wenn etwas geschrieben wurde).
