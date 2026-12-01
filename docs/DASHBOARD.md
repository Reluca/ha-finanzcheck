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

1. Im Panel den Reiter **Kurse & Import** öffnen, Abschnitt **Ansicht in Home Assistant** → **Dashboard-Vorlage anzeigen**.
   Die Vorlage wird dort mit den **echten Entitäts-IDs deiner Installation** erzeugt (die IDs hängen von der Sprache bei der Installation ab) und in der
   Sprache deines Benutzers beschriftet. Deshalb gibt es keine feste Datei im Repository.
2. **In Zwischenablage kopieren**.
3. Einstellungen → Dashboards → **Dashboard hinzufügen** → *Neues Dashboard von Grund auf*, Namen „FinanzCheck“ vergeben. **Nicht** die Seite „Übersicht“ bearbeiten: Der Stift öffnet dort nur die Anzeigeeinstellungen der automatischen Seite, es gibt keinen Raw-Editor.
4. Das neue Dashboard öffnen → Stift (Bearbeiten) → ⋮ → **Raw-Konfigurationseditor** → gesamten Inhalt durch die Vorlage ersetzen → Speichern. Fehlt der Punkt, im Benutzerprofil (unten links) den **Erweiterten Modus** einschalten.

Für ein **vorhandenes** Dashboard nur den Block ab `- title: FinanzCheck` unter `views:` einfügen.

### Enthaltene Karten und ihre Voraussetzungen

| Karte | Art | Voraussetzung |
|---|---|---|
| `custom:finanzcheck-month-card` (Ausgaben nach Kategorie, Monat für Monat blättern) | eigene Karte **dieser Integration** | Keine. Die Integration lädt sie selbst, es ist **keine Ressource und kein HACS-Frontend-Paket** nötig. Die Daten sieht nur ein **Administrator**. |
| `entities` (Monats- und Vermögenswerte) | Home-Assistant-Standard | Keine. Zeigt die Sensoren der Integration; vor dem ersten Eintragen von Daten stehen dort 0 oder leere Werte. |
| `statistics-graph` (Verlauf Vermögen, Plan/Ist je Monat) | Home-Assistant-Standard | Der **Recorder** ist aktiv (Standard) und es gibt **Langzeitstatistik von echten Daten**. Sie entsteht automatisch kurz nach jeder Änderung; sonst im Panel „Statistik neu aufbauen“. Während **Demo-Daten** aktiv sind, wird keine Statistik geschrieben, die Verlaufsdiagramme bleiben dann leer. Funktioniert mit jeder Recorder-Datenbank (auch SQLite). |

Es werden keine Karten von Drittanbietern (Mushroom, ApexCharts, Mini-Graph usw.) verwendet. Wer diese mag, kann die Sensoren und die Statistik-IDs `finanzcheck:*`
(Übersicht in [RECHENREGELN.md](RECHENREGELN.md), Abschnitt „Sensoren und Statistik“) selbst darin verwenden.

### Wenn etwas fehlt
- **„Entitäten nicht gefunden“** unter der Vorlage: Die Entitäten sind noch nicht angelegt oder wurden umbenannt. Einstellungen → Geräte & Dienste → FinanzCheck → Entitäten prüfen und die IDs in der Vorlage anpassen.
- **Diagramme leer**: siehe Zeile `statistics-graph` oben.
- **Monatskarte zeigt „Für dich nicht freigegeben“**: Der angemeldete Benutzer ist kein Administrator.
