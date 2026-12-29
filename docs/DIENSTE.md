# Dienste (Aktionen)

Alle Dienste liegen unter der Domain `finanzcheck` und sind in Home Assistant unter Entwicklerwerkzeuge → Aktionen aufrufbar (Name = `finanzcheck.<dienst>`). Pflichtfelder sind **fett**. Diese Seite wird aus `services.yaml` und den Übersetzungen erzeugt, nicht von Hand ändern.

| Dienst | Zweck |
|---|---|
| [`add_category`](#add_category) | Kategorie anlegen |
| [`update_category`](#update_category) | Kategorie ändern |
| [`delete_category`](#delete_category) | Kategorie löschen |
| [`merge_categories`](#merge_categories) | Kategorien zusammenführen |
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
| [`add_distribution`](#add_distribution) | Ausschüttung erfassen |
| [`delete_distribution`](#delete_distribution) | Ausschüttung löschen |
| [`get_position_history`](#get_position_history) | Positionsverlauf abrufen |
| [`get_returns`](#get_returns) | Renditen abrufen |
| [`get_benchmark`](#get_benchmark) | Depot mit Vergleichswert vergleichen |
| [`get_allocation`](#get_allocation) | Aufteilung und Kursalarme abrufen |
| [`get_year_analysis`](#get_year_analysis) | Jahresanalyse abrufen |
| [`set_tax_relevant`](#set_tax_relevant) | Umsatz als steuerrelevant markieren (Abkürzung) |
| [`export_tax_year`](#export_tax_year) | Steuerjahr exportieren |
| [`get_tax_report`](#get_tax_report) | Auswertung Steuerjahr abrufen |
| [`save_tax_type`](#save_tax_type) | Steuerart anlegen oder umbenennen |
| [`delete_tax_type`](#delete_tax_type) | Steuerart löschen |
| [`set_tax_link`](#set_tax_link) | Posten oder Kategorie einer Steuerart zuordnen |
| [`set_booking_tax`](#set_booking_tax) | Steuerdaten eines Umsatzes setzen |
| [`get_outlook`](#get_outlook) | Kalender, Prognose und Ausreißer abrufen |
| [`set_budget`](#set_budget) | Budget setzen |
| [`get_budgets`](#get_budgets) | Budgets abrufen |
| [`suggest_fixed_items`](#suggest_fixed_items) | Wiederkehrende Zahlungen erkennen |
| [`get_item_alerts`](#get_item_alerts) | Hinweise zu Fixposten abrufen |
| [`get_depot_history`](#get_depot_history) | Depotentwicklung je Jahr abrufen |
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
| [`split_booking`](#split_booking) | Umsatz aufteilen |
| [`get_collective_split`](#get_collective_split) | Sammelabbuchung: Aufteilung vorschlagen |
| [`end_item_at_contract_end`](#end_item_at_contract_end) | Posten zum Vertragsende beenden |
| [`ignore_contract_end`](#ignore_contract_end) | Abgelaufenen Vertrag ignorieren |
| [`set_contract_end_auto`](#set_contract_end_auto) | Posten zum Vertragsende automatisch beenden |
| [`unsplit_booking`](#unsplit_booking) | Aufteilung aufheben |
| [`add_rule`](#add_rule) | Regel anlegen |
| [`update_rule`](#update_rule) | Regel ändern |
| [`delete_rule`](#delete_rule) | Regel löschen |
| [`suggest_rule`](#suggest_rule) | Regel vorschlagen |
| [`preview_rule`](#preview_rule) | Regel prüfen |
| [`get_rule_overview`](#get_rule_overview) | Regelübersicht |
| [`explain_booking`](#explain_booking) | Zuordnung erklären |
| [`suggest_categories`](#suggest_categories) | Kategorien vorschlagen |
| [`suggest_transfers`](#suggest_transfers) | Umbuchungen vorschlagen |
| [`suggest_plans`](#suggest_plans) | Sparpläne vorschlagen |
| [`set_learn_threshold`](#set_learn_threshold) | Schwelle für Kategorievorschläge |
| [`set_default_account`](#set_default_account) | Standardkonto für Umsätze |
| [`assign_bookings`](#assign_bookings) | Kategorie zu Umsätzen zuordnen |
| [`assign_booking_account`](#assign_booking_account) | Konto zu Umsätzen zuordnen |
| [`add_partial_payment`](#add_partial_payment) | Teilzahlung erfassen |
| [`undo_partial_payment`](#undo_partial_payment) | Teilzahlung rückgängig |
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
| [`import_transactions`](#import_transactions) | Umsätze von einem Add-on übernehmen |
| [`import_amazon`](#import_amazon) | Amazon-Bestellungen importieren |
| [`amazon_groups`](#amazon_groups) | Amazon-Warengruppen |
| [`set_amazon_groups`](#set_amazon_groups) | Kategorien der Amazon-Warengruppen setzen |
| [`amazon_learn`](#amazon_learn) | Amazon-Artikelregeln vorschlagen |
| [`add_amazon_rules`](#add_amazon_rules) | Amazon-Artikelregeln anlegen |
| [`clear_amazon`](#clear_amazon) | Amazon-Daten entfernen |
| [`import_depot_statements`](#import_depot_statements) | Wertpapierabrechnungen importieren |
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

## delete_category

**Kategorie löschen** – Löscht eine Kategorie, die nirgends verwendet wird (keine Umsätze, Posten, Regeln und kein Budget).

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung der Kategorie. |

## merge_categories

**Kategorien zusammenführen** – Überträgt alle Umsätze, Posten und Regeln einer Kategorie auf eine andere Kategorie gleicher Richtung und löscht die erste. Standardmäßig nur Vorschau.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`source`** | Text | Kategorie, die zusammengeführt und danach gelöscht wird. |
| **`target`** | Text | Kategorie, die alles übernimmt. |
| `dry_run` | Ja/Nein | Nur zählen, was sich ändern würde. |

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
| `units` | Zahl | Optional: aktueller Bestand. Legt zusammen mit Kaufkurs und Kaufdatum gleich eine erste Kaufbuchung an. |
| `buy_price` | Zahl | Kurs pro Stück der ersten Kaufbuchung (mit Bestand erforderlich). |
| `buy_date` | date | Datum der ersten Kaufbuchung (Standard: heute). |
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
| `alert_low` | Zahl | Alarm, wenn der letzte Kurs diesen Wert erreicht oder unterschreitet (leer = aus) |
| `alert_high` | Zahl | Alarm, wenn der letzte Kurs diesen Wert erreicht oder überschreitet (leer = aus) |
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

## add_distribution

**Ausschüttung erfassen** – Erfasst eine Ausschüttung oder Dividende einer Position (Nettobetrag, der auf dem Konto ankam). Sie zählt in Verlauf und Wertentwicklung der Position, ändert aber Bestand, Einstand und „G/V gesamt“ nicht.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`position`** | Text | Kennung der Position |
| **`date`** | date | Zahltag |
| **`amount`** | Zahl | Betrag, der gutgeschrieben wurde |
| `tax` | Zahl | Abgeführte Steuern, nur zur Information |
| `note` | Text | Freitext |

## delete_distribution

**Ausschüttung löschen** – Entfernt eine erfasste Ausschüttung.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`position`** | Text | Kennung der Position |
| **`id`** | Text | Kennung der Ausschüttung |

## get_position_history

**Positionsverlauf abrufen** – Liefert alle Buchungen und Ausschüttungen einer Position in zeitlicher Reihenfolge mit laufendem Bestand sowie Einzahlungen, Erlösen, Erträgen und Wertentwicklung.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`position`** | Text | Kennung der Position |

## get_returns

**Renditen abrufen** – Liefert je Position die geldgewichtete (IZF/XIRR, % p.a.) und zeitgewichtete Rendite (TWR) sowie die geldgewichtete Rendite aller Positionen zusammen. Nicht berechenbare Werte sind leer (nie 0).

Keine Felder.

## get_benchmark

**Depot mit Vergleichswert vergleichen** – Vergleicht die Rendite des Depots mit der Kursentwicklung einer Position (z. B. Welt-ETF auf der Watchlist) seit dem ersten Kauf.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`position`** | Text | Position-ID mit Kursen. |
| `from` | Text | JJJJ-MM-TT; Standard: erste Buchung des Depots. |

## get_allocation

**Aufteilung und Kursalarme abrufen** – Liefert die Aufteilung des Depotwerts nach Anlageklasse, Depot und Anbieter sowie Positionen mit ausgelöstem Kursalarm. Ändert nichts.

Keine Felder.

## get_year_analysis

**Jahresanalyse abrufen** – Liefert für ein Jahr Einnahmen, Ausgaben und Saldo je Monat, Fixkostenanteil, Ausgaben je Kategorie und die Hochrechnung.

| Feld | Typ | Beschreibung |
|---|---|---|
| `year` | Zahl | Standard: laufendes Jahr |

## set_tax_relevant

**Umsatz als steuerrelevant markieren (Abkürzung)** – Abkürzung aus früheren Versionen: ein = Steuerart „Sonstiges“ von Hand, aus = Markierung entfernen (bei einer Zuordnung: keine Steuerart). Alle Möglichkeiten bietet set_booking_tax.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Umsatzes |
| **`value`** | Ja/Nein | Ein oder aus |

## export_tax_year

**Steuerjahr exportieren** – Liefert das Steuerjahr (Ausgaben mit Steuerart, Buchungsdatum im Kalenderjahr) als CSV-Text (Semikolon) oder als PDF (Base64), mit Brutto, Anteil und absetzbarem Betrag je Buchung.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`year`** | Zahl | Kalenderjahr |
| `format` | Auswahl | csv (Standard) oder pdf |

## get_tax_report

**Auswertung Steuerjahr abrufen** – Liefert die Auswertung eines Kalenderjahres: Summe je Steuerart, Einzelbuchungen, Hinweise (unmarkierte Kandidaten, Posten ohne Zahlung in diesem Jahr) sowie Steuerarten und Zuordnungen. Ändert nichts.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`year`** | Zahl | Kalenderjahr |

## save_tax_type

**Steuerart anlegen oder umbenennen** – Legt eine Steuerart für das Steuerjahr an (ohne Kennung) oder benennt eine vorhandene um. Namen müssen eindeutig sein.

| Feld | Typ | Beschreibung |
|---|---|---|
| `id` | Text | Kennung der umzubenennenden Steuerart (leer = neu anlegen) |
| **`name`** | Text | Name der Steuerart |

## delete_tax_type

**Steuerart löschen** – Löscht eine Steuerart, die nirgends mehr verwendet wird (keine Zuordnung, kein markierter Umsatz).

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung der Steuerart |

## set_tax_link

**Posten oder Kategorie einer Steuerart zuordnen** – Markiert alle Umsätze eines Postens oder einer Kategorie (auch künftige) mit einer Steuerart; ohne Steuerart wird die Zuordnung entfernt. Eine Einzelmarkierung am Umsatz hat Vorrang.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`kind`** | Auswahl | item (Posten) oder category (Kategorie) |
| **`target`** | Text | Kennung des Postens oder der Kategorie |
| `type` | Text | Kennung der Steuerart (leer = Zuordnung entfernen) |
| `share` | Zahl | 0 bis 100, Standard 100 |

## set_booking_tax

**Steuerdaten eines Umsatzes setzen** – Setzt die Steuerart eines einzelnen Umsatzes (Modus type), entfernt sie auch bei zutreffender Zuordnung (Modus off) oder kehrt zur Zuordnung zurück (Modus auto). Außerdem den eigenen Anteil absetzbar und den Beleghinweis. Nicht angegebene Werte bleiben unverändert.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Umsatzes |
| `mode` | Auswahl | auto, type oder off |
| `type` | Text | Kennung der Steuerart (bei Modus type) |
| `share` | Zahl | 0 bis 100 nur für diesen Umsatz; leer = Anteil der Zuordnung |
| `note` | Text | Freitext, z. B. Ablageort des Belegs (leer = löschen) |

## get_outlook

**Kalender, Prognose und Ausreißer abrufen** – Liefert für einen Monat den Zahlungskalender der Fixposten, die Prognose der Monatsausgaben und Kategorien mit ungewöhnlich hohen Ausgaben. Ändert nichts.

| Feld | Typ | Beschreibung |
|---|---|---|
| `month` | Text | JJJJ-MM, Standard: laufender Monat |

## set_budget

**Budget setzen** – Setzt das Monatsbudget einer Ausgaben-Kategorie (0 entfernt es). Optional wird Nicht-Verbrauchtes in den Folgemonat übertragen.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`category`** | Text | Kennung der Kategorie |
| **`amount`** | Zahl | 0 entfernt das Budget |
| `carry` | Ja/Nein | Nicht verbrauchtes Budget in den Folgemonat übertragen |
| `from` | Text | JJJJ-MM, Standard: laufender Monat |

## get_budgets

**Budgets abrufen** – Liefert je Kategorie mit Budget Budget, Übertrag, Ausgaben, Rest, Prozent, Ampel (ok/Warnung ab 80 %/überschritten) und den Verlauf der letzten 12 Monate.

| Feld | Typ | Beschreibung |
|---|---|---|
| `month` | Text | JJJJ-MM, Standard: laufender Monat |

## suggest_fixed_items

**Wiederkehrende Zahlungen erkennen** – Erkennt in der Buchungshistorie wiederkehrende Zahlungen (monatlich, vierteljährlich, jährlich) und schlägt sie als Fixposten vor. Ändert nichts.

Keine Felder.

## get_item_alerts

**Hinweise zu Fixposten abrufen** – Meldet geänderte Beträge und ausgebliebene Zahlungen bei Fixposten. Ändert nichts.

Keine Felder.

## get_depot_history

**Depotentwicklung je Jahr abrufen** – Liefert je Jahr Einzahlungen (davon Sparplan), Erlöse, Ausschüttungen, Wert zum Jahresende und den reinen Wertzuwachs. Optional für eine einzelne Position.

| Feld | Typ | Beschreibung |
|---|---|---|
| `position` | Text | Kennung der Position (leer = alle) |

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
| `liability` | Ja/Nein | Der Stand ist eine Schuld und zählt in der Summe negativ |
| `rate` | Zahl | Der Stand erhöht sich zum Monatswechsel automatisch um diese Rate |
| `cap` | Zahl | Die Rate erhöht den Stand höchstens bis hierhin (zum Beispiel Bausparsumme) |
| `interest` | Zahl | Zinssatz für Guthaben, wird monatlich auf den Stand gebucht (nicht bei Schulden). |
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
| `liability` | Ja/Nein | Der Stand ist eine Schuld und zählt in der Summe negativ |
| `rate` | Zahl | Der Stand erhöht sich zum Monatswechsel automatisch um diese Rate |
| `cap` | Zahl | Die Rate erhöht den Stand höchstens bis hierhin (zum Beispiel Bausparsumme) |
| `interest` | Zahl | Zinssatz für Guthaben, wird monatlich auf den Stand gebucht (nicht bei Schulden). |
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
| `own_account` | Text | Konto, zu dem der Umsatz gehört (optional). |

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
| `own_account` | Text | Konto, zu dem der Umsatz gehört (leer = ohne Konto). Ändert keinen Kontostand. |
| `note` | Text | Freie Notiz. |

## delete_booking

**Umsatz löschen** – Löscht einen Umsatz.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |

## split_booking

**Umsatz aufteilen** – Teilt einen Umsatz auf mehrere Kategorien auf (2 bis 20 Teile, Summe muss dem Betrag entsprechen).

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Umsatzes. |
| **`parts`** | Objekt (JSON/YAML) | Liste aus category (Kategorie-Kennung), amount (mit Vorzeichen wie der Umsatz) und optional note, item (Fixposten-Kennung) und contract (Vertragsnummer). |
| `collective` | Ja/Nein | Erlaubt, dass der Umsatz schon einen Fixposten hat; er wird durch die Posten der Teile ersetzt. |

## get_collective_split

**Sammelabbuchung: Aufteilung vorschlagen** – Erkennt eine Sammelabbuchung (mehrere Vertragsnummern mit Beträgen im Verwendungszweck, Summe gleich dem Betrag) und liefert die vorgeschlagenen Teile; ändert nichts.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Umsatzes. |

## end_item_at_contract_end

**Posten zum Vertragsende beenden** – Setzt das Ende eines Fixpostens auf den Monat seines Vertragsendes (Feld Vertragsende). Danach plant er nicht mehr; zum Rückgängigmachen das Ende im Posten entfernen.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Fixpostens. |

## ignore_contract_end

**Abgelaufenen Vertrag ignorieren** – Blendet den Hinweis „Vertrag abgelaufen“ für das jetzige Vertragsende eines Fixpostens aus. Ein geändertes Vertragsende meldet sich wieder.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Fixpostens. |

## set_contract_end_auto

**Posten zum Vertragsende automatisch beenden** – Schaltet ein oder aus, dass Fixposten mit abgelaufenem Vertragsende automatisch ein Ende bekommen (Standard aus).

| Feld | Typ | Beschreibung |
|---|---|---|
| **`enabled`** | Ja/Nein | Wahr: Posten zum Vertragsende automatisch beenden. |

## unsplit_booking

**Aufteilung aufheben** – Hebt die Aufteilung eines Umsatzes auf; er wird wie ein neuer Umsatz zugeordnet.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Umsatzes. |

## add_rule

**Regel anlegen** – Legt eine Zuordnungsregel an (Textmuster zu Kategorie oder Posten).

| Feld | Typ | Beschreibung |
|---|---|---|
| **`pattern`** | Text | Text, der in Gegenseite oder Verwendungszweck vorkommen muss. (Beispiel: `edeka`) |
| `pattern_in` | Auswahl | Wo das Muster gesucht wird: both (Gegenseite und Verwendungszweck, Standard), counterparty (nur Gegenseite) oder purpose (nur Verwendungszweck). |
| `and_pattern` | Text | Optionaler zweiter Text; die Regel greift nur, wenn Muster und dieser Text vorkommen. Mit | trennst du Alternativen. |
| `and_in` | Auswahl | both, counterparty oder purpose (Standard both). |
| `not_pattern` | Text | Optionaler Text; die Regel greift nicht, wenn er vorkommt. Mit | trennst du mehrere. |
| `not_in` | Auswahl | both, counterparty oder purpose (Standard both). |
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
| `pattern_in` | Auswahl | Wo das Muster gesucht wird: both (Gegenseite und Verwendungszweck, Standard), counterparty (nur Gegenseite) oder purpose (nur Verwendungszweck). |
| `and_pattern` | Text | Optionaler zweiter Text; die Regel greift nur, wenn Muster und dieser Text vorkommen. Mit | trennst du Alternativen. |
| `and_in` | Auswahl | both, counterparty oder purpose (Standard both). |
| `not_pattern` | Text | Optionaler Text; die Regel greift nicht, wenn er vorkommt. Mit | trennst du mehrere. |
| `not_in` | Auswahl | both, counterparty oder purpose (Standard both). |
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

## preview_rule

**Regel prüfen** – Zeigt, welche Umsätze eine (noch nicht gespeicherte) Regel treffen würde, wie viele sich bei „Regeln neu anwenden“ ändern und Warnungen (trifft viele anders zugeordnete Umsätze, Regel wird nie erreicht). Ändert nichts.

| Feld | Typ | Beschreibung |
|---|---|---|
| `id` | Text | Kennung der Regel, die bearbeitet wird; bei einer neuen Regel leer lassen. |
| **`pattern`** | Text | Text, der vorkommen muss. | trennt Alternativen. |
| `pattern_in` | Auswahl | both, counterparty oder purpose (Standard both). |
| `and_pattern` | Text | Optionaler zweiter Text. |
| `and_in` | Auswahl | both, counterparty oder purpose (Standard both). |
| `not_pattern` | Text | Optionaler Ausschlusstext. |
| `not_in` | Auswahl | both, counterparty oder purpose (Standard both). |
| `sign` | Auswahl | out = Ausgaben, in = Einnahmen, leer = alle. |
| `category` | Text | Kennung der Kategorie (nur für die Beispiele). |
| `item` | Text | Kennung des Fixpostens. |
| `limit` | Zahl | Höchstzahl der Beispiel-Umsätze (1 bis 25, Standard 8). |

## get_rule_overview

**Regelübersicht** – Je aktiver Regel: wie viele Umsätze passen, bei wie vielen sie die erste passende Regel ist und welche Regel oder welcher Fixposten sie verdeckt. Eine Regel mit Treffern, aber ohne Geltung, kann nie greifen. Ändert nichts.

Keine Felder.

## explain_booking

**Zuordnung erklären** – Erklärt, warum ein Umsatz so zugeordnet ist: eigene Regel (mit dem getroffenen Text), Fixposten (Vertragsnummer, Name oder Wörter und Betrag), Standardregel oder eigenes Konto. Ändert nichts.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Kennung des Eintrags. |

## suggest_categories

**Kategorien vorschlagen** – Schlägt Regeln aus bisherigen Zuordnungen vor: gleiche Gegenseite mehrfach gleich zugeordnet, aber weitere Umsätze noch offen. Ändert nichts.

Keine Felder.

## suggest_transfers

**Umbuchungen vorschlagen** – Findet mögliche Umbuchungen zwischen eigenen Konten (gleicher Betrag mit Gegenvorzeichen, wenige Tage auseinander). Ändert nichts.

Keine Felder.

## suggest_plans

**Sparpläne vorschlagen** – Findet regelmäßige Käufe oder Verkäufe je Position (gleicher Betrag in gleichmäßigem Abstand), die ein Sparplan sein könnten. Ändert nichts.

Keine Felder.

## set_learn_threshold

**Schwelle für Kategorievorschläge** – Wie oft eine Gegenseite gleich zugeordnet sein muss, bevor ein Vorschlag erscheint (2 bis 50). 0 schaltet die Vorschläge aus.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`threshold`** | Zahl | Anzahl gleicher Zuordnungen, 0 = aus |

## set_default_account

**Standardkonto für Umsätze** – Konto, das im Reiter Umsätze vorausgewählt ist (leer = alle Konten).

| Feld | Typ | Beschreibung |
|---|---|---|
| `account` | Text | Konto-ID oder leer. |

## assign_bookings

**Kategorie zu Umsätzen zuordnen** – Ordnet mehreren Umsätzen auf einmal eine Kategorie zu (wie eine Handzuordnung: die Umsätze sind gegen Regeln gesperrt). Aufgeteilte Umsätze werden übersprungen.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`ids`** | Objekt (JSON/YAML) | Liste der Umsatz-IDs. |
| `category` | Text | Kategorie-ID (leer entfernt die Zuordnung). |

## assign_booking_account

**Konto zu Umsätzen zuordnen** – Ordnet Umsätze nachträglich einem Konto zu (Auswahl, alle eines Imports oder alle ohne Konto). Ändert keine Beträge und keinen Kontostand.

| Feld | Typ | Beschreibung |
|---|---|---|
| `account` | Text | Konto-ID; leer löscht die Zuordnung. |
| `ids` | Objekt (JSON/YAML) | Liste der Umsatz-IDs. |
| `import_id` | Text | Alle Umsätze dieses Imports. |
| `only_unassigned` | Ja/Nein | Umsätze mit Konto nicht ändern. |

## add_partial_payment

**Teilzahlung erfassen** – Erfasst eine Teilzahlung zu einem Posten im Monat; das Ist ist die Summe der Teilzahlungen.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Posten-ID. |
| **`month`** | Text | JJJJ-MM. (Beispiel: `2026-12`) |
| **`amount`** | Zahl | Betrag der Teilzahlung. |
| `date` | Text | Datum der Zahlung (optional). |

## undo_partial_payment

**Teilzahlung rückgängig** – Nimmt die letzte Teilzahlung eines Postens im Monat zurück.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`id`** | Text | Posten-ID. |
| **`month`** | Text | JJJJ-MM. (Beispiel: `2026-12`) |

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
| `account` | Text | Konto-ID für alle Dateien dieses Imports (sonst Erkennung über die eigene IBAN oder file_accounts). |
| `file_accounts` | Objekt (JSON/YAML) | Zuordnung Dateiname → Konto-ID. |
| `without_account` | Ja/Nein | Bewusst ohne Kontozuordnung importieren, wenn für Dateien kein Konto feststeht. |
| `set_balances` | Ja/Nein | Trägt den Endsaldo jedes Auszugs zusätzlich als Kontostand zum Datum des Auszugs ein (mit dem Import rückgängig zu machen). |

## import_transactions

**Umsätze von einem Add-on übernehmen** – Nimmt Umsätze und Salden von einer Add-on-Integration entgegen (Standard: Probelauf). Legt nie Konten an.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`version`** | Zahl | Version der Schnittstelle, derzeit 1. (Beispiel: `1`) |
| **`source`** | Text | Name des Add-ons, erscheint im Importprotokoll. (Beispiel: `mein-addon`) |
| **`accounts`** | Objekt (JSON/YAML) | Je eigenem Konto: IBAN, Umsätze und optional Saldo. Siehe Schnittstellen-Dokumentation. |
| `dry_run` | Ja/Nein | Nur prüfen und berichten, nichts schreiben. |
| `set_balances` | Ja/Nein | Auch die gelieferten Kontostände speichern. |

## import_amazon

**Amazon-Bestellungen importieren** – Liest Amazon-Bestellungen (Order History.csv aus dem Datenexport, optional Refund Details.csv, oder den kopierten Text der Bestellseite) und ordnet sie Umsätzen mit Bestellnummer zu (Standard: Probelauf).

| Feld | Typ | Beschreibung |
|---|---|---|
| `dry_run` | Ja/Nein | Nur prüfen und berichten, nichts schreiben. |
| `orders_csv` | Text | Inhalt der Datei Order History.csv aus dem Amazon-Datenexport. |
| `refunds_csv` | Text | Inhalt der Datei Refund Details.csv aus dem Amazon-Datenexport (optional). |
| `page_text` | Text | Kopierter Text der Amazon-Seite Ihre Bestellungen (optional). |

## amazon_groups

**Amazon-Warengruppen** – Listet die Warengruppen der gespeicherten Amazon-Bestellungen mit Anzahl, gewählter Kategorie und Vorschlag.

Keine Felder.

## set_amazon_groups

**Kategorien der Amazon-Warengruppen setzen** – Speichert die Kategorie je Amazon-Warengruppe (leer = keine).

| Feld | Typ | Beschreibung |
|---|---|---|
| **`groups`** | Objekt (JSON/YAML) | Warengruppe und Kategorie-Kennung. |

## amazon_learn

**Amazon-Artikelregeln vorschlagen** – Schlägt Regeln auf Artikelnamen vor, gelernt aus deinen bisherigen Zuordnungen (nur Vorschau).

| Feld | Typ | Beschreibung |
|---|---|---|
| `threshold` | Zahl | Mindestzahl gleicher Zuordnungen. |

## add_amazon_rules

**Amazon-Artikelregeln anlegen** – Legt mehrere Regeln an, die in den Artikelnamen der Amazon-Bestellungen suchen.

| Feld | Typ | Beschreibung |
|---|---|---|
| **`rules`** | Objekt (JSON/YAML) | Liste aus Suchtext und Kategorie. |

## clear_amazon

**Amazon-Daten entfernen** – Entfernt die gespeicherten Amazon-Bestellungen und die Zuordnungen an den Umsätzen; automatische Aufteilungen werden aufgehoben (Standard: Probelauf).

| Feld | Typ | Beschreibung |
|---|---|---|
| `dry_run` | Ja/Nein | Nur berichten, nichts ändern. |

## import_depot_statements

**Wertpapierabrechnungen importieren** – Importiert Käufe, Wiederanlagen und Verkäufe aus den hochgeladenen Wertpapierabrechnungen (PDF) in finanzcheck_import/depot_statements.json (Standard: Probelauf).

| Feld | Typ | Beschreibung |
|---|---|---|
| `dry_run` | Ja/Nein | Nur prüfen und berichten, nichts schreiben. |
| `delete_file` | Ja/Nein | Löscht die Importdatei nach erfolgreichem Import. |
| `create_positions` | Ja/Nein | Legt Positionen für unbekannte ISIN im Unterdepot an (sonst werden diese Buchungen übersprungen). |

## post_transfers

**Umbuchungen verbuchen** – Verbucht Umbuchungen auf eigene Konten in den Kontoständen (Standard: Probelauf).

| Feld | Typ | Beschreibung |
|---|---|---|
| `dry_run` | Ja/Nein | Nur prüfen und berichten, nichts schreiben. |

