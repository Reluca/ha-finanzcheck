# Grafana-Dashboard (optional)

English: [GRAFANA.en.md](GRAFANA.en.md)

Das Grafana-Dashboard „FinanzCheck – Vermögen & Haushalt“ zeigt Vermögensverlauf, **Guthaben und Schulden getrennt**, Depot je Inhaber und Depot, Plan gegen Ist,
**Saldo je Monat (Einnahmen minus Ausgaben)**, **Budgets (ausgegeben und verbleibend)**, **Aufteilung nach Anlageklasse**, Ausgaben nach Kategorie und Jahresvergleich. Es liest die **Langzeitstatistik** der Integration (`finanzcheck:*`) **direkt aus der Datenbank von Home Assistant**. Es ist ein Extra für
Fortgeschrittene; das Panel und das HA-Dashboard ([DASHBOARD.md](DASHBOARD.md)) brauchen es nicht.

## Voraussetzungen

| Was | Details |
|---|---|
| **Grafana** | Version 9.0 oder neuer, erreichbar im Heimnetz (eigener Server, Docker oder Add-on). Das MySQL-Plugin ist in Grafana eingebaut. |
| **Recorder-Datenbank MariaDB oder MySQL** | In Home Assistant ist `recorder: db_url: mysql://…` eingestellt. Mit der **Standard-Datenbank SQLite funktioniert das Dashboard nicht.** |
| **Lesender Datenbank-Benutzer** | Ein eigener Benutzer nur zum Lesen (siehe unten). Keine Zugangsdaten in Dateien oder Screenshots weitergeben. |
| **Datenquelle in Grafana** | Typ **MySQL** (funktioniert auch für MariaDB) zeigt auf die Home-Assistant-Datenbank. |
| **Statistik vorhanden** | Echte Daten in FinanzCheck. Die Statistik wird nach Änderungen automatisch geschrieben (sonst im Panel „Statistik neu aufbauen“). Mit **Demo-Daten** wird nichts geschrieben. |
| **Die Datei** | `grafana/FinanzCheck-Grafana.json` aus diesem Repository (Download: Datei öffnen → „Raw“ → Speichern unter, oder das Repository als Zip laden). |

## Einrichten

1. **Lesenden Benutzer anlegen** (in MariaDB, mit einem Administrator-Konto; Datenbankname und Passwort anpassen):
   ```sql
   CREATE USER 'grafana_ro'@'%' IDENTIFIED BY 'ein-langes-passwort';
   GRANT SELECT ON homeassistant.statistics TO 'grafana_ro'@'%';
   GRANT SELECT ON homeassistant.statistics_meta TO 'grafana_ro'@'%';
   FLUSH PRIVILEGES;
   ```
   Das Dashboard braucht nur diese beiden Tabellen. Statt `%` besser die IP-Adresse des Grafana-Rechners eintragen.
2. **Datenquelle anlegen:** Grafana → Connections → Data sources → Add → **MySQL**. Host `ip-der-datenbank:3306`, Database `homeassistant`
   (oder wie bei dir eingestellt), User und Passwort wie oben → *Save & test* muss „Database Connection OK“ melden.
3. **Dashboard importieren:** Grafana → Dashboards → New → **Import** → die JSON-Datei hochladen. Im Feld **MariaDB** die Datenquelle aus Schritt 2 auswählen → Import.
4. Zeitbereich oben rechts passend wählen (zum Beispiel „Letzte 12 Monate“).

## Was das Dashboard zeigt und was fehlt
Neu in dieser Fassung: **Guthaben und Schulden** (getrennt, Schulden rot) und **Saldo je Monat** (Plan, und Ist für Monate mit erfassten Einnahmen und Ausgaben). Die Reihen für Guthaben und Schulden gibt es ab Version 0.19.0; für ältere Zeiträume einmal im Panel **Statistik neu aufbauen**. Dabei ändert sich auch der Verlauf **Kontostände gesamt** und **Vermögen gesamt**, wenn du Schulden eingetragen hast: Sie werden jetzt abgezogen (früher fälschlich addiert).

Ab Version 0.19.0 (Dashboard-Version 7) kommen dazu: **Budgets: ausgegeben und verbleibend** (Tabelle mit dem letzten Monat im gewählten Zeitraum: verfügbar inklusive Übertrag, ausgegeben, verbleibend, Prozent verbraucht; daneben **Budget verbleibend je Monat**, unter 0 ist das Budget überschritten) und **Aufteilung nach Anlageklasse** (Kreisdiagramm der letzten Werte und gestapelter Verlauf). Dafür gibt es die neuen Reihen `finanzcheck:budget_<kategorie>_month` und `finanzcheck:class_<anlageklasse>`; für ältere Zeiträume einmal im Panel **Statistik neu aufbauen**. Eine Kategorie ohne Anlageklasse erscheint als „Ohne Anlageklasse“. Die Tafeln erscheinen erst, wenn Budgets (Reiter Posten, Budgets) bzw. Anlageklassen an den Positionen eingetragen sind.

Ab Version 0.20.0 (Dashboard-Version 8) kommen dazu: die Variable **Fixkosten-Kategorien** (oben im Dashboard, Mehrfachauswahl: Kategorien mit Posten, Sparen und Vorsorge wählen und das Dashboard speichern). Sie trennt **Laufende Ausgaben pro Monat nach Kategorie** von **Fixkosten, Sparen und Vorsorge pro Monat nach Kategorie** (je mit Kreisdiagramm). Neu sind außerdem **Fixkosten gegen laufende Ausgaben je Monat**, **Sparquote je Monat**, **Plan vs. Ist: Einnahmen, Sparen, Vorsorge**, **Depot: Gewinn/Verlust je Monat**, **Depot-Ausschüttungen (kumuliert)** und die Kacheln „Gewinn/Verlust seit Kauf“, „Gewinn/Verlust im Monat“ und „Ausgaben Ist“. Die Reihe der Ausschüttungen entsteht nach „Statistik neu aufbauen“. „Depot: Gewinn/Verlust je Monat“ nutzt eine Fensterfunktion und braucht **MariaDB 10.2 oder neuer** beziehungsweise MySQL 8.

Bewusst **nicht** enthalten: Renditen (IZF/TWR) und Jahresanalyse.

## Weitere Reihen
Neben den Reihen des Dashboards gibt es weitere Statistik-IDs (Konten je Konto, Depot je Inhaber, laufende Ausgaben je Monat). Eine vollständige Liste steht in [API.md](API.md). Eigene Panels lassen sich mit denselben SQL-Abfragen anlegen (Tabellen `statistics_meta` und `statistics`, Filter `statistic_id LIKE 'finanzcheck:%'`). Die Sensoren der Budget- und Hinweiszähler (`budget_over_count` u. a.) sind **keine** Statistik-Reihen; sie stehen im normalen Zustandsverlauf von Home Assistant.

## Fehlersuche

| Symptom | Ursache und Abhilfe |
|---|---|
| Alle Panels leer („No data“) | Gibt es Statistik? In der Datenbank prüfen: `SELECT statistic_id FROM statistics_meta WHERE statistic_id LIKE 'finanzcheck:%';` Leer → echte Daten eintragen oder im Panel „Statistik neu aufbauen“. Demo-Daten schreiben nichts. |
| „Datasource not found“ | Beim Import wurde keine Datenquelle gewählt, oder sie ist nicht vom Typ MySQL. Dashboard erneut importieren. |
| „Access denied“ / „Table doesn't exist“ | Der Benutzer darf `statistics` und `statistics_meta` nicht lesen, oder der Datenbankname stimmt nicht. |
| Verbindung schlägt fehl | Home Assistant nutzt SQLite (Standard) oder die Datenbank lässt keine Verbindungen von außen zu (`bind-address` in der MariaDB-Konfiguration, Firewall). |
| Zeiten verschoben | Die Zeitzone der Datenbank weicht von Grafana ab; in den Dashboard-Einstellungen die Zeitzone anpassen. |
| Einzelne Reihen fehlen | Nur aktuell geführte Reihen werden gezeigt (innerhalb der letzten 3 Tage geschrieben). Archivierte Konten, Positionen und Posten zählen nicht. |

## Dashboard neu erzeugen

Die Datei wird beim Veröffentlichen aus `dashboard/build_grafana.py` erzeugt. Selbst erzeugen: `python dashboard/build_grafana.py FinanzCheck-Grafana.json`.
Die Titel im Dashboard sind deutsch.
