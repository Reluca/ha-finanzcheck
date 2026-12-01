# Dienste (Aktionen)

Alle Dienste liegen unter der Domain `finanzcheck` und sind in Home Assistant unter Entwicklerwerkzeuge → Aktionen aufrufbar (Name = `finanzcheck.<dienst>`). Pflichtfelder sind **fett**. Diese Seite wird aus `services.yaml` und den Übersetzungen erzeugt, nicht von Hand ändern.

| Dienst | Zweck |
|---|---|
| [`add_category`](#add_category) | Kategorie anlegen |
| [`update_category`](#update_category) | Kategorie ändern |
| [`add_item`](#add_item) | Posten anlegen |
| [`update_item`](#update_item) | Posten ändern |
| [`set_amount`](#set_amount) | Betrag ändern |
| [`set_actual`](#set_actual) | Ist-Betrag setzen |
| [`get_month`](#get_month) | Monat abrufen |
| [`list_data`](#list_data) | Daten auflisten |
| [`add_depot`](#add_depot) | Depot anlegen |
| [`update_depot`](#update_depot) | Depot ändern |
| [`add_position`](#add_position) | Position anlegen |
| [`update_position`](#update_position) | Position ändern |
| [`set_price`](#set_price) | Kurs setzen |
| [`add_transaction`](#add_transaction) | Buchung anlegen |
| [`update_transaction`](#update_transaction) | Buchung ändern |
| [`delete_transaction`](#delete_transaction) | Buchung löschen |
| [`add_plan`](#add_plan) | Plan anlegen |
| [`update_plan`](#update_plan) | Plan ändern |
| [`run_plans`](#run_plans) | Pläne ausführen |
| [`get_portfolio`](#get_portfolio) | Depot abrufen |
| [`refresh_prices`](#refresh_prices) | Kurse abrufen |
| [`add_account`](#add_account) | Konto anlegen |
| [`update_account`](#update_account) | Konto ändern |
| [`set_balance`](#set_balance) | Kontostand setzen |
| [`delete_balance`](#delete_balance) | Kontostand löschen |
| [`get_accounts`](#get_accounts) | Konten abrufen |
| [`rebuild_statistics`](#rebuild_statistics) | Statistik neu aufbauen |
| [`import_plan`](#import_plan) | Importplan einspielen |
| [`set_pnl_start`](#set_pnl_start) | Startdatum der Gewinnrechnung |
| [`add_booking`](#add_booking) | Umsatz erfassen |
| [`update_booking`](#update_booking) | Umsatz ändern |
| [`delete_booking`](#delete_booking) | Umsatz löschen |
| [`add_rule`](#add_rule) | Regel anlegen |
| [`update_rule`](#update_rule) | Regel ändern |
| [`delete_rule`](#delete_rule) | Regel löschen |
| [`apply_rules`](#apply_rules) | Regeln anwenden |
| [`import_prices`](#import_prices) | Kurse importieren (CSV) |
| [`set_default_rules`](#set_default_rules) | Standardregeln |
| [`apply_starter_pack`](#apply_starter_pack) | Starterpaket anlegen |
| [`set_demo_data`](#set_demo_data) | Demo-Daten |
| [`dismiss_onboarding`](#dismiss_onboarding) | Erste Schritte ausblenden |
| [`import_bookings`](#import_bookings) | Umsätze importieren |
| [`post_transfers`](#post_transfers) | Umbuchungen verbuchen |

## add_category

**Kategorie anlegen** – Legt eine Kategorie für Posten und Umsätze an.

Keine Felder.

## update_category

**Kategorie ändern** – Ändert Name, Symbol oder Archivierung einer Kategorie.

Keine Felder.

## add_item

**Posten anlegen** – Legt einen regelmäßigen Posten mit Betrag, Rhythmus und Fälligkeit an.

Keine Felder.

## update_item

**Posten ändern** – Ändert einen Posten (Name, Kategorie, Rhythmus, Fälligkeit, Gültigkeit).

Keine Felder.

## set_amount

**Betrag ändern** – Setzt einen neuen Plan-Betrag ab einem Monat (frühere Monate bleiben).

Keine Felder.

## set_actual

**Ist-Betrag setzen** – Trägt den Ist-Betrag eines Postens für einen Monat ein oder entfernt ihn.

Keine Felder.

## get_month

**Monat abrufen** – Liefert Plan und Ist je Posten für einen Monat.

Keine Felder.

## list_data

**Daten auflisten** – Liefert Kategorien, Posten, Depots, Positionen, Pläne und Konten.

Keine Felder.

## add_depot

**Depot anlegen** – Legt ein Wertpapierdepot mit Inhabern an.

Keine Felder.

## update_depot

**Depot ändern** – Ändert oder archiviert ein Depot.

Keine Felder.

## add_position

**Position anlegen** – Legt eine Position (Fonds, ETF, Aktie) an, optional mit ISIN und Depot.

Keine Felder.

## update_position

**Position ändern** – Ändert oder archiviert eine Position.

Keine Felder.

## set_price

**Kurs setzen** – Setzt den Kurs einer Position für einen Tag von Hand.

Keine Felder.

## add_transaction

**Buchung anlegen** – Erfasst einen Kauf oder Verkauf einer Position (es wird keine Order ausgelöst).

Keine Felder.

## update_transaction

**Buchung ändern** – Korrigiert eine Buchung.

Keine Felder.

## delete_transaction

**Buchung löschen** – Löscht eine Buchung.

Keine Felder.

## add_plan

**Plan anlegen** – Legt einen Sparplan, eine einmalige Buchung oder eine Umschichtung an.

Keine Felder.

## update_plan

**Plan ändern** – Ändert oder archiviert einen Plan.

Keine Felder.

## run_plans

**Pläne ausführen** – Erzeugt die Buchungen aller fälligen Pläne.

Keine Felder.

## get_portfolio

**Depot abrufen** – Liefert Wert, Einstand und Gewinn/Verlust je Position und Depot.

Keine Felder.

## refresh_prices

**Kurse abrufen** – Ruft aktuelle Kurse ab (Yahoo, optional Alpha Vantage).

Keine Felder.

## add_account

**Konto anlegen** – Legt ein Konto an, optional mit aktuellem Stand.

Keine Felder.

## update_account

**Konto ändern** – Ändert oder archiviert ein Konto.

Keine Felder.

## set_balance

**Kontostand setzen** – Trägt einen neuen Kontostand ein (der Verlauf bleibt).

Keine Felder.

## delete_balance

**Kontostand löschen** – Löscht einen Stand aus dem Verlauf eines Kontos.

Keine Felder.

## get_accounts

**Konten abrufen** – Liefert Konten mit Stand und Verlauf.

Keine Felder.

## rebuild_statistics

**Statistik neu aufbauen** – Berechnet die Langzeitstatistik (finanzcheck:*) neu und importiert sie.

Keine Felder.

## import_plan

**Importplan einspielen** – Spielt Anfangsdaten aus finanzcheck_import/import_plan.json ein (Standard: Probelauf).

Keine Felder.

## set_pnl_start

**Startdatum der Gewinnrechnung** – Setzt das Startdatum der Gewinn-/Verlustrechnung (alles wird neu berechnet).

Keine Felder.

## add_booking

**Umsatz erfassen** – Erfasst eine Ausgabe oder Einnahme von Hand.

Keine Felder.

## update_booking

**Umsatz ändern** – Ändert Kategorie, Posten, Art, Konto oder Notiz eines Umsatzes.

Keine Felder.

## delete_booking

**Umsatz löschen** – Löscht einen Umsatz.

Keine Felder.

## add_rule

**Regel anlegen** – Legt eine Zuordnungsregel an (Textmuster zu Kategorie oder Posten).

Keine Felder.

## update_rule

**Regel ändern** – Ändert oder archiviert eine Regel.

Keine Felder.

## delete_rule

**Regel löschen** – Löscht eine Regel.

Keine Felder.

## apply_rules

**Regeln anwenden** – Wendet alle Regeln erneut auf vorhandene Umsätze an.

Keine Felder.

## import_prices

**Kurse importieren (CSV)** – Übernimmt Kurse einer Position aus CSV-Text (Standard: Probelauf).

Keine Felder.

## set_default_rules

**Standardregeln** – Schaltet die eingebauten Zuordnungsregeln für deutsche Händler ein oder aus.

Keine Felder.

## apply_starter_pack

**Starterpaket anlegen** – Legt die gängigen Starter-Kategorien an (deutsche oder englische Namen).

Keine Felder.

## set_demo_data

**Demo-Daten** – Lädt oder entfernt erfundene Demo-Daten (nur in einer leeren Installation).

Keine Felder.

## dismiss_onboarding

**Erste Schritte ausblenden** – Blendet die Checkliste „Erste Schritte“ aus oder ein.

Keine Felder.

## import_bookings

**Umsätze importieren** – Importiert Umsätze aus finanzcheck_import/bookings.json (Standard: Probelauf).

Keine Felder.

## post_transfers

**Umbuchungen verbuchen** – Verbucht Umbuchungen auf eigene Konten in den Kontoständen (Standard: Probelauf).

Keine Felder.

