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
| [`suggest_rule`](#suggest_rule) | Regel vorschlagen |
| [`move_rule`](#move_rule) | Regel verschieben |
| [`rename_csv_profile`](#rename_csv_profile) | CSV-Profil umbenennen |
| [`delete_csv_profile`](#delete_csv_profile) | CSV-Profil löschen |
| [`apply_rules`](#apply_rules) | Regeln anwenden |
| [`import_prices`](#import_prices) | Kurse importieren (CSV) |
| [`set_default_rules`](#set_default_rules) | Standardregeln |
| [`set_online_prices`](#set_online_prices) | Online-Kursabfrage |
| [`export_data`](#export_data) | Daten exportieren |
| [`apply_starter_pack`](#apply_starter_pack) | Starterpaket anlegen |
| [`set_demo_data`](#set_demo_data) | Demo-Daten |
| [`dismiss_onboarding`](#dismiss_onboarding) | Erste Schritte ausblenden |
| [`undo_import`](#undo_import) | Import rückgängig machen |
| [`forget_deleted_bookings`](#forget_deleted_bookings) | Gelöschte Umsätze vergessen |
| [`import_bookings`](#import_bookings) | Umsätze importieren |
| [`post_transfers`](#post_transfers) | Umbuchungen verbuchen |

## add_category

**Kategorie anlegen** – Legt eine Kategorie für Posten und Umsätze an.

| Feld | Typ | Beschreibung |
|---|---|---|
| `auto_actual` | Ja/Nein | Plan-Betrag gilt ab Fälligkeit als Ist. |
| **`name`** | Text | Name des Eintrags. |
| **`direction`** | Text | expense, income, saving oder provision. (Beispiel: `expense`) |
| `group` | Text | Optionaler Gruppenname. |
| `icon` | Symbol | Symbol, zum Beispiel mdi:home. |
| `color` | Text | Optionale Farbe der Kategorie. |
| `extra_fields` | Objekt (JSON/YAML) | Namen zusätzlicher Felder für Posten dieser Kategorie. |

## update_category

**Kategorie ändern** – Ändert Name, Symbol oder Archivierung einer Kategorie.

| Feld | Typ | Beschreibung |
|---|---|---|
| `auto_actual` | Ja/Nein | Plan-Betrag gilt ab Fälligkeit als Ist. |
| **`id`** | Text | Kennung des Eintrags. |
| `name` | Text | Name des Eintrags. |
| `group` | Text | Optionaler Gruppenname. |
| `icon` | Symbol | Symbol, zum Beispiel mdi:home. |
| `color` | Text | Optionale Farbe der Kategorie. |
| `extra_fields` | Objekt (JSON/YAML) | Namen zusätzlicher Felder für Posten dieser Kategorie. |
| `archived` | Ja/Nein | Archiviert den Eintrag (ausgeblendet, Verlauf bleibt). |

## add_item

**Posten anlegen** – Legt einen regelmäßigen Posten mit Betrag, Rhythmus und Fälligkeit an.

| Feld | Typ | Beschreibung |
|---|---|---|
| `auto_actual` | Ja/Nein | Plan-Betrag gilt ab Fälligkeit als Ist. |
| **`name`** | Text | Name des Eintrags. |
| **`category`** | Text | Kennung oder Name der Kategorie. |
| **`amount`** | Zahl | Betrag in der eingestellten Währung. |
| **`amount_from`** | Text | Monat (JJJJ-MM), ab dem der Betrag gilt. (Beispiel: `2026-01`) |
| **`rhythm`** | Objekt (JSON/YAML) | Rhythmus, zum Beispiel monatlich oder alle N Monate. (Beispiel: `{"every": 1}`) |
| `due_day` | Text | Tag im Monat (1–31) oder end für Monatsende. (Beispiel: `1`) |
| `direction` | Text | expense, income, saving oder provision. |
| `start` | Text | Erster Monat oder erstes Datum. |
| `end` | Text | Letzter Monat oder letztes Datum (optional). |
| `extra` | Objekt (JSON/YAML) | Freie Zusatzangaben wie die Vertragsnummer. |
| `note` | Text | Freie Notiz. |

## update_item

**Posten ändern** – Ändert einen Posten (Name, Kategorie, Rhythmus, Fälligkeit, Gültigkeit).

| Feld | Typ | Beschreibung |
|---|---|---|
| `auto_actual` | Ja/Nein | Plan-Betrag gilt ab Fälligkeit als Ist. |
| `due_day` | Text | Tag im Monat (1–31) oder end für Monatsende. (Beispiel: `1`) |
| **`id`** | Text | Kennung des Eintrags. |
| `name` | Text | Name des Eintrags. |
| `category` | Text | Kennung oder Name der Kategorie. |
| `rhythm` | Objekt (JSON/YAML) | Rhythmus, zum Beispiel monatlich oder alle N Monate. |
| `start` | Text | Erster Monat oder erstes Datum. |
| `end` | Text | Letzter Monat oder letztes Datum (optional). |
| `extra` | Objekt (JSON/YAML) | Freie Zusatzangaben wie die Vertragsnummer. |
| `note` | Text | Freie Notiz. |
| `archived` | Ja/Nein | Archiviert den Eintrag (ausgeblendet, Verlauf bleibt). |

## set_amount

**Betrag ändern** – Setzt einen neuen Plan-Betrag ab einem Monat (frühere Monate bleiben).

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |
| **`amount_from`** | Text | Monat (JJJJ-MM), ab dem der Betrag gilt. (Beispiel: `2026-07`) |
| **`amount`** | Zahl | Betrag in der eingestellten Währung. |

## set_actual

**Ist-Betrag setzen** – Trägt den Ist-Betrag eines Postens für einen Monat ein oder entfernt ihn.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |
| **`month`** | Text | Monat (JJJJ-MM). (Beispiel: `2026-11`) |
| `amount` | Zahl | Betrag in der eingestellten Währung. |

## get_month

**Monat abrufen** – Liefert Plan und Ist je Posten für einen Monat.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`month`** | Text | Monat (JJJJ-MM). (Beispiel: `2026-11`) |

## list_data

**Daten auflisten** – Liefert Kategorien, Posten, Depots, Positionen, Pläne und Konten.

Keine Felder.

## add_depot

**Depot anlegen** – Legt ein Wertpapierdepot mit Inhabern an.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`name`** | Text | Name des Eintrags. |
| **`owners`** | Objekt (JSON/YAML) | Liste der Inhaber. (Beispiel: `["Anna", "Ben"]`) |
| `number` | Text | Konto- oder Depotnummer. |
| `bank` | Text | Name der Bank. |
| `kind` | Text | Art des Eintrags. |

## update_depot

**Depot ändern** – Ändert oder archiviert ein Depot.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |
| `name` | Text | Name des Eintrags. |
| `owners` | Objekt (JSON/YAML) | Liste der Inhaber. |
| `number` | Text | Konto- oder Depotnummer. |
| `bank` | Text | Name der Bank. |
| `kind` | Text | Art des Eintrags. |
| `archived` | Ja/Nein | Archiviert den Eintrag (ausgeblendet, Verlauf bleibt). |

## add_position

**Position anlegen** – Legt eine Position (Fonds, ETF, Aktie) an, optional mit ISIN und Depot.

| Feld | Typ | Beschreibung |
|---|---|---|
| `depot` | Text | Kennung des Depots. |
| `ud` | Text | Nummer des Unterdepots. |
| `group` | Text | Optionaler Gruppenname. |
| `hist_pnl` | Zahl | Ergebnis bis zum Startdatum der Gewinnrechnung. |
| **`name`** | Text | Name des Eintrags. |
| `isin` | Text | ISIN für die automatische Kursabfrage. |
| `asset_class` | Text | Zum Beispiel Fonds, ETF oder Aktie. |
| `owner` | Text | Inhaber des Eintrags. |

## update_position

**Position ändern** – Ändert oder archiviert eine Position.

| Feld | Typ | Beschreibung |
|---|---|---|
| `depot` | Text | Kennung des Depots. |
| `ud` | Text | Nummer des Unterdepots. |
| `group` | Text | Optionaler Gruppenname. |
| `hist_pnl` | Zahl | Ergebnis bis zum Startdatum der Gewinnrechnung. |
| `symbol` | Text | Symbol für die Kursabfrage. |
| **`id`** | Text | Kennung des Eintrags. |
| `name` | Text | Name des Eintrags. |
| `isin` | Text | ISIN für die automatische Kursabfrage. |
| `asset_class` | Text | Zum Beispiel Fonds, ETF oder Aktie. |
| `owner` | Text | Inhaber des Eintrags. |
| `archived` | Ja/Nein | Archiviert den Eintrag (ausgeblendet, Verlauf bleibt). |

## set_price

**Kurs setzen** – Setzt den Kurs einer Position für einen Tag von Hand.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`position`** | Text | Kennung der Position. |
| **`date`** | Text | Datum (JJJJ-MM-TT). (Beispiel: `2026-11-28`) |
| **`price`** | Zahl | Kurs pro Stück. |

## add_transaction

**Buchung anlegen** – Erfasst einen Kauf oder Verkauf einer Position (es wird keine Order ausgelöst).

| Feld | Typ | Beschreibung |
|---|---|---|
| **`position`** | Text | Kennung der Position. |
| **`date`** | Text | Datum (JJJJ-MM-TT). (Beispiel: `2026-01-15`) |
| **`side`** | Auswahl | buy (Kauf) oder sell (Verkauf). |
| **`units`** | Zahl | Anzahl der Stücke. |
| **`price`** | Zahl | Kurs pro Stück. |
| `fees` | Zahl | Gebühren in der eingestellten Währung. |
| `tax` | Zahl | Abgerechnete Steuern (nur Information). |
| `note` | Text | Freie Notiz. |

## update_transaction

**Buchung ändern** – Korrigiert eine Buchung.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |
| `date` | Text | Datum (JJJJ-MM-TT). |
| `units` | Zahl | Anzahl der Stücke. |
| `price` | Zahl | Kurs pro Stück. |
| `fees` | Zahl | Gebühren in der eingestellten Währung. |
| `note` | Text | Freie Notiz. |
| `recompute_pair` | Ja/Nein | Berechnet den Kaufteil einer Umschichtung neu. |

## delete_transaction

**Buchung löschen** – Löscht eine Buchung.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |

## add_plan

**Plan anlegen** – Legt einen Sparplan, eine einmalige Buchung oder eine Umschichtung an.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`kind`** | Auswahl | Art des Eintrags. |
| **`position`** | Text | Kennung der Position. |
| `to_position` | Text | Ziel einer Umschichtung. |
| **`size`** | Objekt (JSON/YAML) | Betrag, Stückzahl oder Prozent. (Beispiel: `{"amount": 150}`) |
| `date` | Text | Datum (JJJJ-MM-TT). |
| `rhythm` | Objekt (JSON/YAML) | Rhythmus, zum Beispiel monatlich oder alle N Monate. (Beispiel: `{"every": 1}`) |
| `day` | Zahl | Tag im Monat. |
| `start` | Text | Erster Monat oder erstes Datum. |
| `end` | Text | Letzter Monat oder letztes Datum (optional). |
| `price_mode` | Auswahl | Welcher Kurs für den Plan gilt. |
| `overrides` | Objekt (JSON/YAML) | Einzelne vom Plan abweichende Termine. |
| `fees` | Zahl | Gebühren in der eingestellten Währung. |

## update_plan

**Plan ändern** – Ändert oder archiviert einen Plan.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |
| `size` | Objekt (JSON/YAML) | Betrag, Stückzahl oder Prozent. |
| `to_position` | Text | Ziel einer Umschichtung. |
| `date` | Text | Datum (JJJJ-MM-TT). |
| `rhythm` | Objekt (JSON/YAML) | Rhythmus, zum Beispiel monatlich oder alle N Monate. |
| `day` | Zahl | Tag im Monat. |
| `start` | Text | Erster Monat oder erstes Datum. |
| `end` | Text | Letzter Monat oder letztes Datum (optional). |
| `price_mode` | Auswahl | Welcher Kurs für den Plan gilt. |
| `overrides` | Objekt (JSON/YAML) | Einzelne vom Plan abweichende Termine. |
| `fees` | Zahl | Gebühren in der eingestellten Währung. |
| `archived` | Ja/Nein | Archiviert den Eintrag (ausgeblendet, Verlauf bleibt). |

## run_plans

**Pläne ausführen** – Erzeugt die Buchungen aller fälligen Pläne.

| Feld | Typ | Beschreibung |
|---|---|---|
| `upto` | Text | Bis zu diesem Datum berechnen. (Beispiel: `2026-12-01`) |

## get_portfolio

**Depot abrufen** – Liefert Wert, Einstand und Gewinn/Verlust je Position und Depot.

Keine Felder.

## refresh_prices

**Kurse abrufen** – Ruft aktuelle Kurse ab (Yahoo, optional Alpha Vantage).

| Feld | Typ | Beschreibung |
|---|---|---|
| `position` | Text | Kennung der Position. |

## add_account

**Konto anlegen** – Legt ein Konto an, optional mit aktuellem Stand.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`name`** | Text | Name des Eintrags. |
| `bank` | Text | Name der Bank. |
| `number` | Text | Konto- oder Depotnummer. |
| `owner` | Text | Inhaber des Eintrags. |
| `kind` | Text | Art des Eintrags. (Beispiel: `Sparkonto`) |
| `balance` | Zahl | Kontostand in der eingestellten Währung. |
| `date` | Text | Datum (JJJJ-MM-TT). |

## update_account

**Konto ändern** – Ändert oder archiviert ein Konto.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |
| `name` | Text | Name des Eintrags. |
| `bank` | Text | Name der Bank. |
| `number` | Text | Konto- oder Depotnummer. |
| `owner` | Text | Inhaber des Eintrags. |
| `kind` | Text | Art des Eintrags. |
| `archived` | Ja/Nein | Archiviert den Eintrag (ausgeblendet, Verlauf bleibt). |

## set_balance

**Kontostand setzen** – Trägt einen neuen Kontostand ein (der Verlauf bleibt).

| Feld | Typ | Beschreibung |
|---|---|---|
| **`account`** | Text | Kennung des Kontos. |
| **`balance`** | Zahl | Kontostand in der eingestellten Währung. |
| `date` | Text | Datum (JJJJ-MM-TT). (Beispiel: `2026-11-29`) |

## delete_balance

**Kontostand löschen** – Löscht einen Stand aus dem Verlauf eines Kontos.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`account`** | Text | Kennung des Kontos. |
| **`date`** | Text | Datum (JJJJ-MM-TT). |

## get_accounts

**Konten abrufen** – Liefert Konten mit Stand und Verlauf.

| Feld | Typ | Beschreibung |
|---|---|---|
| `upto` | Text | Bis zu diesem Datum berechnen. |

## rebuild_statistics

**Statistik neu aufbauen** – Berechnet die Langzeitstatistik (finanzcheck:*) neu und importiert sie.

Keine Felder.

## import_plan

**Importplan einspielen** – Spielt Anfangsdaten aus finanzcheck_import/import_plan.json ein (Standard: Probelauf).

| Feld | Typ | Beschreibung |
|---|---|---|
| `dry_run` | Ja/Nein | Nur prüfen und berichten, nichts schreiben. |
| `delete_file` | Ja/Nein | Löscht die Importdatei nach erfolgreichem Import. |

## set_pnl_start

**Startdatum der Gewinnrechnung** – Setzt das Startdatum der Gewinn-/Verlustrechnung (alles wird neu berechnet).

| Feld | Typ | Beschreibung |
|---|---|---|
| **`date`** | Text | Datum (JJJJ-MM-TT). (Beispiel: `2026-11-29`) |

## add_booking

**Umsatz erfassen** – Erfasst eine Ausgabe oder Einnahme von Hand.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`description`** | Text | Kurzbeschreibung des Umsatzes. (Beispiel: `Einkaufen Edeka`) |
| **`amount`** | Zahl | Betrag in der eingestellten Währung. |
| **`date`** | Text | Datum (JJJJ-MM-TT). (Beispiel: `2026-11-20`) |
| `direction` | Auswahl | expense, income, saving oder provision. |
| `category` | Text | Kennung oder Name der Kategorie. |
| `note` | Text | Freie Notiz. |

## update_booking

**Umsatz ändern** – Ändert Kategorie, Posten, Art, Konto oder Notiz eines Umsatzes.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |
| `description` | Text | Kurzbeschreibung des Umsatzes. |
| `amount` | Zahl | Betrag in der eingestellten Währung. |
| `direction` | Auswahl | expense, income, saving oder provision. |
| `date` | Text | Datum (JJJJ-MM-TT). |
| `category` | Text | Kennung oder Name der Kategorie. |
| `item` | Text | Kennung des Fixpostens. |
| `kind` | Auswahl | Art des Eintrags. |
| `account` | Text | Kennung des Kontos. |
| `note` | Text | Freie Notiz. |

## delete_booking

**Umsatz löschen** – Löscht einen Umsatz.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |

## add_rule

**Regel anlegen** – Legt eine Zuordnungsregel an (Textmuster zu Kategorie oder Posten).

| Feld | Typ | Beschreibung |
|---|---|---|
| **`pattern`** | Text | Text, der in Gegenseite oder Verwendungszweck vorkommen muss. (Beispiel: `edeka`) |
| `category` | Text | Kennung oder Name der Kategorie. |
| `item` | Text | Kennung des Fixpostens. |
| `sign` | Auswahl | out = nur Ausgaben, in = nur Einnahmen. |
| `fallback` | Ja/Nein | Regel nur anwenden, wenn kein Fixposten passt. |

## update_rule

**Regel ändern** – Ändert oder archiviert eine Regel.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |
| `pattern` | Text | Text, der in Gegenseite oder Verwendungszweck vorkommen muss. |
| `category` | Text | Kennung oder Name der Kategorie. |
| `item` | Text | Kennung des Fixpostens. |
| `sign` | Auswahl | out = nur Ausgaben, in = nur Einnahmen. |
| `fallback` | Ja/Nein | Regel nur anwenden, wenn kein Fixposten passt. |
| `archived` | Ja/Nein | Archiviert den Eintrag (ausgeblendet, Verlauf bleibt). |

## delete_rule

**Regel löschen** – Löscht eine Regel.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |

## suggest_rule

**Regel vorschlagen** – Schlägt zu einem von Hand zugeordneten Umsatz eine Regel für ähnliche Umsätze derselben Gegenseite vor. Ändert nichts.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |

## move_rule

**Regel verschieben** – Schiebt eine Regel eine Stelle nach oben oder unten. Die erste passende Regel gilt.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |
| **`direction`** | Auswahl | up (wird früher geprüft) oder down (wird später geprüft). |

## rename_csv_profile

**CSV-Profil umbenennen** – Gibt einer gemerkten CSV-Spaltenzuordnung einen frei gewählten Namen.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Profils (steht in den Panel-Daten). |
| **`name`** | Text | Neuer Name. |

## delete_csv_profile

**CSV-Profil löschen** – Vergisst eine gemerkte CSV-Spaltenzuordnung; die nächste Datei mit diesen Spalten wird wieder automatisch erkannt.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Profils (steht in den Panel-Daten). |

## apply_rules

**Regeln anwenden** – Wendet alle Regeln erneut auf vorhandene Umsätze an. Mit Probelauf wird nur aufgelistet, was sich ändern würde; mit IDs werden nur diese Umsätze geändert.

| Feld | Typ | Beschreibung |
|---|---|---|
| `dry_run` | Ja/Nein | Nur berichten, welche Umsätze sich ändern würden, nichts ändern. |
| `ids` | Objekt (JSON/YAML) | Nur diese Umsatz-IDs ändern (Standard: alle). |
| `date_from` | Text | Nur Umsätze ab diesem Tag (JJJJ-MM-TT, inklusive). |
| `date_to` | Text | Nur Umsätze bis zu diesem Tag (JJJJ-MM-TT, inklusive). |

## import_prices

**Kurse importieren (CSV)** – Übernimmt Kurse einer Position aus CSV-Text (Standard: Probelauf).

| Feld | Typ | Beschreibung |
|---|---|---|
| **`position`** | Text | Kennung der Position. |
| **`csv`** | Text | Inhalt der CSV-Datei. |
| `dry_run` | Ja/Nein | Nur prüfen und berichten, nichts schreiben. |
| `date_col` | Zahl | Nummer der Datumsspalte (ab 0); leer = automatisch erkennen. |
| `price_col` | Zahl | Nummer der Kursspalte (ab 0); leer = automatisch erkennen. |
| `date_order` | Auswahl | dmy = Tag.Monat.Jahr, mdy = Monat/Tag/Jahr. |

## set_default_rules

**Standardregeln** – Schaltet die eingebauten Zuordnungsregeln für deutsche Händler ein oder aus.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`enabled`** | Ja/Nein | Ein- oder ausschalten. |

## set_online_prices

**Online-Kursabfrage** – Schaltet die Online-Kursabfrage (Yahoo, OpenFIGI, optional Alpha Vantage) ein oder aus. Ausgeschaltet geht nichts ins Internet.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`enabled`** | Ja/Nein | Ein- oder ausschalten. |

## export_data

**Daten exportieren** – Schreibt alle FinanzCheck-Daten als ZIP (JSON und je Tabelle eine CSV) in den Ordner finanzcheck_export der Home-Assistant-Konfiguration und gibt den Dateinamen zurück. Die Datei ist nicht verschlüsselt.

Keine Felder.

## apply_starter_pack

**Starterpaket anlegen** – Legt die gängigen Starter-Kategorien an (deutsche oder englische Namen).

| Feld | Typ | Beschreibung |
|---|---|---|
| `names` | Objekt (JSON/YAML) | Nur diese Starter-Kategorien (leer = alle). (Beispiel: `["Lebensmittel", "Gehalt"]`) |
| `language` | Text | de oder en: Sprache der angelegten Namen. (Beispiel: `en`) |

## set_demo_data

**Demo-Daten** – Lädt oder entfernt erfundene Demo-Daten (nur in einer leeren Installation).

| Feld | Typ | Beschreibung |
|---|---|---|
| **`enabled`** | Ja/Nein | Ein- oder ausschalten. |
| `language` | Text | de oder en: Sprache der angelegten Namen. (Beispiel: `en`) |

## dismiss_onboarding

**Erste Schritte ausblenden** – Blendet die Checkliste „Erste Schritte“ aus oder ein.

| Feld | Typ | Beschreibung |
|---|---|---|
| `dismissed` | Ja/Nein | true blendet die Checkliste aus, false wieder ein. |

## undo_import

**Import rückgängig machen** – Entfernt genau die Umsätze eines Imports und stellt die dabei zusammengeführten manuellen Einträge wieder her (Standard: Probelauf). Die Import-Kennung steht im Importprotokoll.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Imports aus dem Importprotokoll. |
| `dry_run` | Ja/Nein | Nur prüfen und berichten, nichts ändern. |

## forget_deleted_bookings

**Gelöschte Umsätze vergessen** – Vergisst die gemerkten gelöschten Bank-Umsätze. Sie kommen beim nächsten Import derselben Datei wieder.

Keine Felder.

## import_bookings

**Umsätze importieren** – Importiert Umsätze aus finanzcheck_import/bookings.json (Standard: Probelauf).

| Feld | Typ | Beschreibung |
|---|---|---|
| `dry_run` | Ja/Nein | Nur prüfen und berichten, nichts schreiben. |
| `delete_file` | Ja/Nein | Löscht die Importdatei nach erfolgreichem Import. |

## post_transfers

**Umbuchungen verbuchen** – Verbucht Umbuchungen auf eigene Konten in den Kontoständen (Standard: Probelauf).

| Feld | Typ | Beschreibung |
|---|---|---|
| `dry_run` | Ja/Nein | Nur prüfen und berichten, nichts schreiben. |

