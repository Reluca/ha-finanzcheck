# FinanzCheck für Home Assistant

[English](README.en.md) · **Deutsch**

**Dokumentation:** [Benutzerhandbuch](docs/HANDBUCH.md) · [Installation](#installation) · [Erste Schritte](#erste-schritte) · [Rechenregeln](docs/RECHENREGELN.md) · [Dienste](docs/DIENSTE.md) · [Beta-Leitfaden](docs/BETA.md)

> **Status: Beta.** Funktioniert im Dauerbetrieb beim Autor, ist aber noch nicht für fremde Installationen gehärtet (siehe [CHANGELOG](CHANGELOG.md)).
> Bitte vor der Nutzung ein Backup von `/config/.storage/finanzcheck.data` anlegen. **Tester:** Anleitung, Testwünsche und bekannte Grenzen in [docs/BETA.md](docs/BETA.md).

Persönliche Finanzübersicht **komplett lokal** in Home Assistant, ohne Cloud und ohne Konto: Fixkosten und Einnahmen mit Plan/Ist, Depots mit
FIFO-Gewinnrechnung und Sparplänen, Konten, Kontoumsätze mit Regelzuordnung, Sensoren, Langzeitstatistik und ein Grafana-Dashboard.

## Funktionen
- **Posten und Plan/Ist:** Kategorien und Posten (Ausgabe, Einnahme, Sparen, Vorsorge) mit Rhythmus, Fälligkeit und Betragshistorie.
- **Depot:** Depots, Positionen, Käufe/Verkäufe, Sparpläne, Kurse per Yahoo (ISIN-Suche) mit OpenFIGI als Rückfall, Gewinn/Verlust nach FIFO ab einem Startdatum.
- **Konten:** Kontostände mit Verlauf.
- **Währung und Sprache:** Oberfläche auf Deutsch und Englisch (nach der Sprache des Benutzers), Währung aus Home Assistant, Zahlen- und Datumsformat nach der Sprache des Benutzers; Kurse von Yahoo, optional Alpha Vantage als Rückfall, oder per CSV-Import.
- **Umsätze:** manuell erfassen oder Kontoauszüge importieren (CSV-Export jeder Bank mit Spaltenzuordnung, zusätzlich PDF-Auszüge der VR-Banken), automatische Zuordnung zu Fixposten, Umbuchungen und Kategorien.
- **Auswertung:** Sensoren, Langzeitstatistik (`finanzcheck:*`), Dashboard-Karte zum Blättern durch die Monate, Grafana-Dashboard.
- **Bedienung:** ein eigenes Panel in der Seitenleiste, Pflege ohne YAML. Eine Willkommenskarte mit geführter Einrichtung (Assistent für Kategorien, Konten, Depot mit Anfangsbeständen, Posten und Kontoauszug), Starterpaket, Demo-Daten und der Checkliste „Erste Schritte“ erleichtert den Einstieg.

## Installation
1. Einstellungen → **Marketplace** → *Durchstöbern* → oben rechts **Über Link hinzufügen** → `https://github.com/Reluca/ha-finanzcheck` eintragen und hinzufügen.
2. Nach **FinanzCheck** suchen, **Installieren** wählen und Home Assistant neu starten.
3. Einstellungen → Geräte & Dienste → **Integration hinzufügen** → *FinanzCheck*.
4. Unter **Konfigurieren** festlegen, welche normalen Benutzer neben den Administratoren Zugriff haben.

*Ältere Home-Assistant-Versionen mit HACS:* HACS → Integrationen → Menü → **Benutzerdefinierte Repositories** → dieselbe URL, Kategorie *Integration*.

## Erste Schritte
1. Nach der Installation das Panel **FinanzCheck** in der Seitenleiste öffnen (nach dem ersten Start einmal Strg+F5).
2. Auf der Willkommenskarte entweder die **geführte Einrichtung** starten (Kategorien, Konto, Depot mit Anfangsbestand, Posten, Kontoauszug),
   das **Starterpaket** (typische Kategorien) anwenden oder zum Ausprobieren die **Demo-Daten** laden. Demo-Daten sind frei erfunden und lassen sich
   mit einem Klick restlos wieder entfernen; solange sie aktiv sind, wird keine Langzeitstatistik geschrieben.
3. Die Checkliste „Erste Schritte“ führt durch den Rest (Konten, Depot, Posten, Kontoumsätze importieren).
4. Kontoumsätze: im Reiter *Kurse & Import* eine CSV-Datei der Bank hochladen und die Spalten zuordnen (Probelauf zuerst), oder einen PDF-Auszug der VR-Banken.

## Screenshots
Alle Bilder zeigen erfundene Demo-Daten.

| | |
|---|---|
| ![Übersicht](docs/images/overview.png)<br>**Übersicht** mit Summen, Vermögensverlauf und Depot | ![Monat](docs/images/month.png)<br>**Monat:** Plan und Ist je Posten |
| ![Umsätze](docs/images/bookings.png)<br>**Umsätze** mit Kategorien, Sortierung und Import | ![Posten](docs/images/items.png)<br>**Posten** und Kategorien |
| ![Depot](docs/images/depot.png)<br>**Depot** mit Positionen, Gewinn/Verlust nach FIFO | ![Konten](docs/images/accounts.png)<br>**Konten** mit Verlauf |
| ![Willkommen](docs/images/welcome.png)<br>**Willkommenskarte** bei leerer Installation | ![CSV-Import](docs/images/csv-mapping.png)<br>**CSV-Import:** Spalten zuordnen |
| ![Kurse per CSV](docs/images/csv-prices.png)<br>**Kurse per CSV** mit Probelauf | ![Optionen](docs/images/options.png)<br>**Optionen** der Integration |
| ![Geführte Einrichtung](docs/images/wizard.png)<br>**Geführte Einrichtung** (Schritt für Schritt) | |


## Ansicht in Home Assistant
- **Panel in der Seitenleiste:** funktioniert sofort nach der Installation.
- **Eigenes Dashboard:** Im Panel unter *Kurse & Import* → *Ansicht in Home Assistant* → *Dashboard-Vorlage anzeigen* kopieren und im Raw-Editor einfügen. Nur Standardkarten von Home Assistant und die mitgelieferte Monatskarte, **nichts aus HACS nötig**. Voraussetzungen je Karte: [DASHBOARD.md](docs/DASHBOARD.md).
- **Grafana (optional):** fertige Datei [`grafana/FinanzCheck-Grafana.json`](grafana/FinanzCheck-Grafana.json); braucht Grafana und MariaDB/MySQL als Recorder-Datenbank. Anleitung: [GRAFANA.md](docs/GRAFANA.md).

![Dashboard aus der Vorlage](docs/images/dashboard.png)
*Dashboard aus der Vorlage mit Monatskarte, Entitätskarten und Verlaufsdiagrammen (Demo-Daten).*

## Dokumentation
- [**Benutzerhandbuch**](docs/HANDBUCH.md) – was du in welchem Reiter mit welcher Schaltfläche tun kannst, mit typischen Abläufen
- [Rechenregeln](docs/RECHENREGELN.md) – Plan/Ist, Zuordnung der Umsätze, FIFO, Kurse, Statistik
- [Ansicht in Home Assistant](docs/DASHBOARD.md) · [Grafana](docs/GRAFANA.md)
- [Dienste](docs/DIENSTE.md) – alle Aktionen mit Feldern (für Automationen und Skripte)
- [Änderungen](CHANGELOG.md)
- [Blogbeitrag: Wie FinanzCheck mit Claude Code entstanden ist](https://blog.reluca-ha-v8.de/finanzcheck-integration/)

## Datenschutz
Alle Daten liegen in `/config/.storage/finanzcheck.data`. Es werden keine Beträge ins Internet gesendet; für Kurse gehen nur ISIN und Börsenkürzel an Yahoo bzw. OpenFIGI.
Zugriff haben Administratoren und die in den Optionen gewählten Benutzer. Die Sensorwerte (nur Summen) kann technisch jeder HA-Benutzer lesen.

## Haftungsausschluss
FinanzCheck ist ein Hilfsmittel zur privaten Übersicht. Es bietet **keine Anlage-, Steuer- oder Rechtsberatung**. Kurse stammen von Drittanbietern ohne Gewähr.
Steuern fließen nicht in die Gewinnrechnung ein. Die Nutzung erfolgt auf eigene Verantwortung (siehe [LICENSE](LICENSE)).

## Entwicklung
Reine Logik ohne Home Assistant liegt in `custom_components/finanzcheck/*.py` und hat Tests: `python -X utf8 -I tests/test_<name>.py`.
