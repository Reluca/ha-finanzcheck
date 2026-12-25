# Ansicht in Home Assistant

English: [DASHBOARD.en.md](DASHBOARD.en.md)

Nach der Installation ist das **Panel „FinanzCheck“ in der Seitenleiste** sofort benutzbar, ohne weitere Einrichtung. Wer die Zahlen zusätzlich auf einem
eigenen Home-Assistant-Dashboard sehen will, kann die mitgelieferte Vorlage verwenden. Grafana ist ein weiterer, optionaler Weg ([GRAFANA.md](GRAFANA.md)).

| Ansicht | Aufwand | Voraussetzung |
|---|---|---|
| **Panel in der Seitenleiste** | keiner | Integration installiert; Zugriff für Administratoren und die in den Optionen gewählten Benutzer |
| **Eigenes HA-Dashboard** (Vorlage) | 2 Minuten, einmal einfügen | siehe Tabelle unten; **nichts aus HACS nötig** |
| **Grafana** | größerer Aufwand | Grafana, MariaDB/MySQL als Recorder-Datenbank, fertige Datei `grafana/FinanzCheck-Grafana.json` |

## Dashboard-Vorlage

1. Im Panel den Reiter **Einstellungen** öffnen, Abschnitt **Ansicht in Home Assistant** → **Dashboard-Vorlage anzeigen**.
   Die Vorlage wird dort mit den **echten Entitäts-IDs deiner Installation** erzeugt (die IDs hängen von der Sprache bei der Installation ab) und in der
   Sprache deines Benutzers beschriftet. Deshalb gibt es keine feste Datei im Repository.
2. **In Zwischenablage kopieren**.
3. Einstellungen → Dashboards → **Dashboard hinzufügen** → *Neues Dashboard von Grund auf*, Namen „FinanzCheck“ vergeben. **Nicht** die Seite „Übersicht“ bearbeiten: Der Stift öffnet dort nur die Anzeigeeinstellungen der automatischen Seite, es gibt keinen Raw-Editor.
4. Das neue Dashboard öffnen → Stift (Bearbeiten) → ⋮ → **Raw-Konfigurationseditor** → gesamten Inhalt durch die Vorlage ersetzen → Speichern. Fehlt der Punkt, im Benutzerprofil (unten links) den **Erweiterten Modus** einschalten.

Für ein **vorhandenes** Dashboard nur den Block ab `- title: FinanzCheck` unter `views:` einfügen.

### Was die Vorlage zeigt (und was bewusst fehlt)

Von oben nach unten, auf dem Handy untereinander (nur Standardkarten, helles und dunkles Design folgen Home Assistant):

1. **Budget-Ampel:** eine Kachel, rot („Budgets überschritten“), gelb („Budgets ab 80 % verbraucht“) oder grün („Budgets im Rahmen“), aus den Sensoren `budget_over_count` und `budget_warn_count`.
2. **Hinweise:** Zähler für Budgets, **Hinweise zu Fixposten** (`item_alert_count`: Betrag geändert, ausgeblieben, Kündigungsfrist, unerwartet, Vertrag abgelaufen) und **Kursalarme** (`price_alert_count`).
3. **Monatskarte** (Ausgaben nach Kategorie, Monat für Monat blättern).
4. **Aktueller Monat:** Einnahmen und Ausgaben (Plan und Ist), laufende Ausgaben, **Saldo** (Plan).
5. **Vermögen und Schulden:** Vermögen gesamt, **Guthaben auf Konten** und **Schulden** getrennt, Kontostände nach Abzug der Schulden, Depotwerte.
6. **Verläufe:** Vermögen, Guthaben und Schulden, **Einnahmen und Ausgaben je Monat (Plan)**, Ausgaben je Monat (Plan und Ist).

Bewusst **nicht** enthalten: Jahresanalyse, Kalender & Prognose, Renditen (IZF/TWR). Sie sind im Panel zu sehen und würden die Übersicht überladen. Der **Status der Posten im Monat** (gebucht, erwartet, überfällig) steht nur im Panel (Reiter Monat); dafür gibt es noch keinen Sensor.

### Kompakte Vorlage (Mushroom, ab 0.20.0)

Im Fenster der Dashboard-Vorlage gibt es den Knopf **Kompakte Vorlage (Mushroom)**. Sie erzeugt eine Ansicht mit Abschnitten:

1. **Fixkosten, Sparen und Vorsorge (Monat):** geplant, bezahlt, noch offen (Posten für Ausgaben, Sparen und Vorsorge zusammen); darunter **Laufende Ausgaben** (Umsätze ohne Posten), **Depot (Gewinne/Verluste)** mit „Aktueller Monat“ und „Seit Anfang“ und Hinweis-Chips (Fixposten-Hinweise, zu bestätigende Buchungen, letzter Kurs).
2. **Depots:** Gewinne und Verluste gesamt und je Depot (Verlauf).
3. **Wohin das Geld geht:** Ausgaben je Monat (Plan und Ist) und zwei Monatskarten, **laufend** und **Fixkosten, Sparen und Vorsorge**. Die Kategorien der zweiten Karte werden aus deinen aktiven Posten erzeugt (Ausgabe, Sparen, Vorsorge); alle übrigen zählen als laufend.
4. **Gewinn/Verlust je Anlage:** die Karte `finanzcheck-gain-card` mit Umschalter Woche, Monat, Quartal und Jahr. Sie ist auch in der Standard-Vorlage enthalten.

Beträge erscheinen mit Tausenderpunkt (bei deutscher Sprache) und der Währung der Sensoren. **Voraussetzung:** die Karten „Mushroom“ (HACS) und die mitgelieferte Monatskarte. Die Standard-Vorlage bleibt unverändert und braucht nichts aus HACS.

### Enthaltene Karten und ihre Voraussetzungen

| Karte | Art | Voraussetzung |
|---|---|---|
| `custom:finanzcheck-gain-card` (Gewinn/Verlust je Anlage, umschaltbar Woche, Monat, Quartal, Jahr) | eigene Karte **dieser Integration** | Keine, die Integration lädt sie selbst. Je Anlage mit Buchungen ein Diagramm, Anlagen einer Gruppe zusammen als ein Diagramm (Balken = Gewinn oder Verlust im Zeitraum; Zukäufe zählen nicht). Optionen: `title`, `period` (`week`, `month`, `quarter`, `year`), `count` (Anzahl Balken), `include` und `exclude` (Teil des Namens). Die Daten sieht nur ein **Administrator** oder ein in FinanzCheck freigegebener Benutzer. |
| `custom:finanzcheck-month-card` (Ausgaben nach Kategorie, Monat für Monat blättern) | eigene Karte **dieser Integration** | Keine. Die Integration lädt sie selbst, es ist **keine Ressource und kein HACS-Frontend-Paket** nötig. Die Daten sieht nur ein **Administrator**. |
| `vertical-stack` mit `conditional`- und `tile`-Karten (Budget-Ampel) | Home-Assistant-Standard | Keine. Es ist immer genau eine Kachel sichtbar. Die Bedingungen nutzen die Zähler-Sensoren; sind sie nicht verfügbar, bleibt der Bereich leer. |
| `entities` (Hinweise, Monats- und Vermögenswerte) | Home-Assistant-Standard | Keine. Zeigt die Sensoren der Integration; vor dem ersten Eintragen von Daten stehen dort 0 oder leere Werte. |
| `statistics-graph` (Verlauf Vermögen, Guthaben und Schulden, Einnahmen/Ausgaben, Plan/Ist je Monat) | Home-Assistant-Standard | Der **Recorder** ist aktiv (Standard) und es gibt **Langzeitstatistik von echten Daten**. Sie entsteht automatisch kurz nach jeder Änderung; sonst im Panel „Statistik neu aufbauen“. Während **Demo-Daten** aktiv sind, wird keine Statistik geschrieben, die Verlaufsdiagramme bleiben dann leer. Funktioniert mit jeder Recorder-Datenbank (auch SQLite). |

![Karte Gewinn/Verlust je Anlage](images/gain-card.png)

Es werden keine Karten von Drittanbietern (Mushroom, ApexCharts, Mini-Graph usw.) verwendet. Wer diese mag, kann die Sensoren und die Statistik-IDs `finanzcheck:*`
(Übersicht in [RECHENREGELN.md](RECHENREGELN.md), Abschnitt „Sensoren und Statistik“) selbst darin verwenden.

### Wenn etwas fehlt
- **„Entitäten nicht gefunden“** unter der Vorlage: Die Entitäten sind noch nicht angelegt oder wurden umbenannt. Einstellungen → Geräte & Dienste → FinanzCheck → Entitäten prüfen und die IDs in der Vorlage anpassen.
- **Diagramme leer**: siehe Zeile `statistics-graph` oben. Die Reihen **Guthaben auf Konten** und **Schulden** gibt es ab Version 0.19.0; ältere Werte entstehen mit „Statistik neu aufbauen“.
- **Kontostände und Vermögen sind bei Schulden jetzt niedriger als früher im Diagramm**: Die Statistik `accounts_total` und `net_worth` zieht Schulden (Konten mit Verbindlichkeit) ab, wie der Sensor. Bis zu dieser Version wurden Schulden im Verlauf fälschlich addiert; „Statistik neu aufbauen“ korrigiert die alten Werte.
- **Monatskarte zeigt „Für dich nicht freigegeben“**: Der angemeldete Benutzer ist kein Administrator.
