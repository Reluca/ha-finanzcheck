# FinanzCheck für Home Assistant

[English](README.en.md) · **Deutsch**

**Dokumentation:** [Benutzerhandbuch](docs/HANDBUCH.md) · [Installation](#installation) · [Erste Schritte](#erste-schritte) · [Rechenregeln](docs/RECHENREGELN.md) · [Dienste](docs/DIENSTE.md) · [Beta-Leitfaden](docs/BETA.md)

> **Status: Beta.** Funktioniert im Dauerbetrieb beim Autor, ist aber noch nicht für fremde Installationen gehärtet (siehe [CHANGELOG](CHANGELOG.md)).
> Bitte vor der Nutzung ein Backup von `/config/.storage/finanzcheck.data` anlegen. **Tester:** Anleitung, Testwünsche und bekannte Grenzen in [docs/BETA.md](docs/BETA.md).

Persönliche Finanzübersicht **komplett lokal** in Home Assistant, ohne Cloud und ohne Konto: Fixkosten und Einnahmen mit Plan/Ist, Depots mit
FIFO-Gewinnrechnung und Sparplänen, Konten, Kontoumsätze mit Regelzuordnung, Sensoren, Langzeitstatistik und ein Grafana-Dashboard.

## Vision
FinanzCheck ist eine **lokale Finanzintegration für Home Assistant**: ein Überblick über Haushaltsbuch, Fixkosten und Depot dort, wo man ohnehin sein Zuhause steuert. Alles bleibt lokal, ohne Pflicht zu Cloud oder KI. Es will **kein vollständiges Haushaltsbuch und keine vollwertige Depotverwaltung** sein.
**Bewusst nicht vorgesehen:** Steuerberechnung, Darlehen mit Tilgungsplan, Vorsorge- und Rentensimulation, OCR für Belege. Was geplant ist, was nur bei Nachfrage kommt und wann FinanzCheck „stabil“ heißt: [Vision, Roadmap und Weg zur stabilen Version](docs/ROADMAP.md).

## Funktionen
- **Posten und Plan/Ist:** Kategorien und Posten (Ausgabe, Einnahme, Sparen, Vorsorge) mit Rhythmus, Fälligkeit und Betragshistorie.
- **Depot:** Depots, Positionen, Käufe/Verkäufe, Sparpläne, Kurse per Yahoo (ISIN-Suche) mit OpenFIGI als Rückfall, Gewinn/Verlust nach FIFO ab einem Startdatum.
- **Konten:** Kontostände mit Verlauf.
- **Währung und Sprache:** Oberfläche auf Deutsch und Englisch (nach der Sprache des Benutzers), Währung aus Home Assistant, Zahlen- und Datumsformat nach der Sprache des Benutzers; Kurse von Yahoo, optional Alpha Vantage als Rückfall, oder per CSV-Import.
- **Umsätze:** manuell erfassen oder Kontoauszüge importieren (CSV-Export jeder Bank mit Spaltenzuordnung, zusätzlich PDF-Auszüge bekannter Layouts: VR-Banken, Sparkasse), automatische Zuordnung zu Fixposten, Umbuchungen und Kategorien.
- **Auswertung:** Sensoren, Langzeitstatistik (`finanzcheck:*`), Dashboard-Karte zum Blättern durch die Monate, Grafana-Dashboard.
- **Export:** alle Daten als ZIP (JSON und CSV je Tabelle) herunterladen, auch als Dienst für Automationen.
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
4. Kontoumsätze: im Reiter *Import* eine CSV-Datei der Bank hochladen und die Spalten zuordnen (Probelauf zuerst), oder (nur für bekannte Layouts) einen PDF-Auszug.

## Kontoumsätze importieren
| Weg | Stand | Hinweise |
|---|---|---|
| **CSV-Export jeder Bank** | vorhanden (seit 0.10.0) | Erkennt Zeichensatz, Trennzeichen und Kopfzeile automatisch, du ordnest die Spalten zu (auch frei von Hand), siehst eine Vorschau, danach einen Probelauf. Die Zuordnung wird für Dateien mit gleichen Spaltenköpfen gemerkt. |
| **PDF-Kontoauszug** | vorhanden, nur bekannte Layouts | Gelesen werden VR-Banken und Sparkasse (Layout mit getrennten Spalten Soll/Haben). **Wichtig:** PDF-Auszüge sind von Bank zu Bank und sogar zwischen Filialen derselben Bank verschieden aufgebaut; wir können nicht zusichern, dass dein PDF gelesen wird. **Dein PDF wird nicht gelesen?** Schick uns ein anonymisiertes Muster als Issue (alle Namen, IBANs, Kontonummern, Beträge und Verwendungszwecke ersetzt, Aufbau und Spalten unverändert, nie ein echter Auszug); dann bauen wir den Leser für eine kommende Version. Wird es nicht erkannt, exportiere die Umsätze als CSV aus dem Online-Banking oder wandle das PDF mit einem Konverter in CSV um und lade die CSV hoch. Streng geprüft (Salden müssen aufgehen, Auszüge müssen lückenlos folgen), mit Probelauf. |
| **Von Hand erfassen** | vorhanden | Ausgaben und Einnahmen schnell im Reiter *Umsätze*; wird beim späteren Import dem Bankumsatz zugeordnet. |
| **CAMT.053 und MT940** | geplant | Strukturierte Bankformate. |
| **Sparkasse und VR-Banken (CSV)** | vorhanden | Die CSV-Exporte der Sparkasse (CSV-CAMT in zwei Fassungen und CSV-MT940) und der VR-Banken werden ohne Zuordnung von Hand erkannt. Vorgemerkte Umsätze werden übersprungen, bei CSV-MT940 wird die IBAN der Gegenseite aus Kontonummer und BLZ gebildet. Geprüft mit erfundenen Beispieldateien. |
| **Weitere PDF-Layouts** | nach Beispiel | Je Layout braucht es ein echtes, anonymisiertes Beispiel (siehe CONTRIBUTING). Die anderen Sparkassen-Layouts sind bisher nur von Bildern bekannt. |
| **OFX, QIF, XLSX** | nur bei Nachfrage | |
| **Foto/OCR von Belegen** | bewusst nicht vorgesehen | Schwere Zusatzbausteine, passt nicht zu einer schlanken lokalen Lösung. |

Für alle Wege gilt: Probelauf zuerst, doppelte Umsätze werden erkannt (Wiederholen ist unkritisch), danach ordnen Regeln, Fixposten und Umbuchungs-Erkennung die Umsätze zu. Alles läuft lokal. Ablauf im Detail: [Benutzerhandbuch](docs/HANDBUCH.md#kontoauszug-importieren).

## Screenshots
Alle Bilder zeigen erfundene Daten (Demo- oder Testdaten, keine echten Konten oder Umsätze).

| | |
|---|---|
| ![Übersicht](docs/images/overview.png)<br>**Übersicht** mit Summen, Vermögensverlauf und Depot | ![Monat](docs/images/month.png)<br>**Monat:** Plan und Ist je Posten |
| ![Umsätze](docs/images/bookings.png)<br>**Umsätze** mit Kategorien und Sortierung | ![Posten](docs/images/items.png)<br>**Posten** und Kategorien |
| ![Depot](docs/images/depot.png)<br>**Depot** mit Positionen, Gewinn/Verlust nach FIFO | ![Konten](docs/images/accounts.png)<br>**Konten** mit Verlauf |
| ![Willkommen](docs/images/welcome.png)<br>**Willkommenskarte** bei leerer Installation | ![CSV-Import](docs/images/csv-mapping.png)<br>**CSV-Import:** Spalten zuordnen |
| ![Kurse per CSV](docs/images/csv-prices.png)<br>**Kurse per CSV** mit Probelauf | ![Optionen](docs/images/options.png)<br>**Optionen** der Integration |
| ![Geführte Einrichtung](docs/images/wizard.png)<br>**Geführte Einrichtung** (Schritt für Schritt) | ![Import](docs/images/import.png)<br>**Import:** Kontoauszug, Importprotokoll, Kurse |
| ![Einstellungen](docs/images/settings.png)<br>**Einstellungen:** Regeln, Einrichtung, Export, Wartung | ![Umsatz aufteilen](docs/images/split.png)<br>**Umsatz aufteilen** auf mehrere Kategorien |
| ![Vorschläge](docs/images/learn.png)<br>**Vorschläge aus Zuordnungen** (lokal gelernt) | ![Erkennen und Hinweise](docs/images/recurring.png)<br>**Erkennen & Hinweise** zu Fixposten |
| ![Budgets](docs/images/budgets.png)<br>**Budgets** mit Ampel | ![Kalender und Prognose](docs/images/outlook.png)<br>**Kalender & Prognose** |
| ![Jahresanalyse](docs/images/year.png)<br>**Jahresanalyse** | ![Renditen](docs/images/returns.png)<br>**Renditen** und Vergleichswert |
| ![Verlauf](docs/images/position-history.png)<br>**Verlauf einer Position** mit Rendite und Kostenvergleich | ![Aufteilung](docs/images/allocation.png)<br>**Aufteilung & Kursalarme** |
| ![Import mit Konto](docs/images/import-konto.png)<br>**Kontoauszug prüfen** mit Konto der Umsätze | ![Übersprungene Datei](docs/images/import-skipped.png)<br>**Nicht lesbare Datei** wird übersprungen |
| ![Import erfolgreich](docs/images/import-done.png)<br>**Import erfolgreich** | ![Symbol wählen](docs/images/icon-picker.png)<br>**Symbol wählen** mit Suche |
| ![Frühere Umsätze](docs/images/assign-items.png)<br>**Frühere Umsätze zuordnen** | ![Kategorie bearbeiten](docs/images/category-edit.png)<br>**Kategorie bearbeiten:** Zusammenführen, Löschen |
| ![Verschlüsselter Export](docs/images/export-enc.png)<br>**Verschlüsselter Export** | |


## Ansicht in Home Assistant
- **Panel in der Seitenleiste:** funktioniert sofort nach der Installation.
- **Eigenes Dashboard:** Im Panel unter *Einstellungen* → *Ansicht in Home Assistant* → *Dashboard-Vorlage anzeigen* kopieren und im Raw-Editor einfügen. Nur Standardkarten von Home Assistant und die mitgelieferte Monatskarte, **nichts aus HACS nötig**. Voraussetzungen je Karte: [DASHBOARD.md](docs/DASHBOARD.md).
- **Grafana (optional):** fertige Datei [`grafana/FinanzCheck-Grafana.json`](grafana/FinanzCheck-Grafana.json); braucht Grafana und MariaDB/MySQL als Recorder-Datenbank. Anleitung: [GRAFANA.md](docs/GRAFANA.md).

![Dashboard aus der Vorlage](docs/images/dashboard.png)
*Dashboard aus der Vorlage mit Monatskarte, Entitätskarten und Verlaufsdiagrammen (Demo-Daten).*

## Dokumentation
- [**Benutzerhandbuch**](docs/HANDBUCH.md) – was du in welchem Reiter mit welcher Schaltfläche tun kannst, mit typischen Abläufen
- [Rechenregeln](docs/RECHENREGELN.md) – Plan/Ist, Zuordnung der Umsätze, FIFO, Kurse, Statistik
- [Ansicht in Home Assistant](docs/DASHBOARD.md) · [Grafana](docs/GRAFANA.md) · [Schnittstellen](docs/API.md)
- [Dienste](docs/DIENSTE.md) – alle Aktionen mit Feldern (für Automationen und Skripte)
- [Datenschutz](docs/DATENSCHUTZ.md) – was wo gespeichert wird, alle Internetverbindungen, Grenzen
- [Datenformat, Updates und Sicherung](docs/DATENFORMAT.md) – wie Daten gespeichert und gesichert werden, was bei Updates gilt
- [Vision, Roadmap und Weg zur stabilen Version](docs/ROADMAP.md)
- [Mitmachen](CONTRIBUTING.md) – Bankformate, Übersetzungen, Fehlermeldungen
- [Änderungen](CHANGELOG.md)
- [Blogbeitrag: Wie FinanzCheck mit Claude Code entstanden ist](https://blog.reluca-ha-v8.de/finanzcheck-integration/)

## Datenschutz
Alle Daten liegen lokal in `/config/.storage/finanzcheck.data` (**nicht verschlüsselt**). Es werden keine Beträge ins Internet gesendet; für Kurse gehen nur ISIN und Börsenkürzel an Yahoo bzw. OpenFIGI (optional Alpha Vantage), **abschaltbar** (neue Installationen starten mit ausgeschalteter Kursabfrage). Keine Cloud, keine KI, keine Telemetrie. Alle Verbindungen, Speicherorte und Grenzen: [**Datenschutz**](docs/DATENSCHUTZ.md).
Zugriff haben Administratoren und die in den Optionen gewählten Benutzer. Die Sensorwerte (nur Summen) kann technisch jeder HA-Benutzer lesen.

## Haftungsausschluss
FinanzCheck ist ein Hilfsmittel zur privaten Übersicht. Es bietet **keine Anlage-, Steuer- oder Rechtsberatung**. Kurse stammen von Drittanbietern ohne Gewähr.
Steuern fließen nicht in die Gewinnrechnung ein. Die Nutzung erfolgt auf eigene Verantwortung (siehe [LICENSE](LICENSE)).

## Entwicklung
Reine Logik ohne Home Assistant liegt in `custom_components/finanzcheck/*.py` und hat Tests: `python -X utf8 -I tests/test_<name>.py`.
