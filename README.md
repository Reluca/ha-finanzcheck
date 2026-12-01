# FinanzCheck für Home Assistant

> **Status: Beta-Vorbereitung.** Funktioniert im Dauerbetrieb beim Autor, ist aber noch nicht für fremde Installationen gehärtet.
> Die vollständige Dokumentation folgt (siehe [CHANGELOG](CHANGELOG.md)). Bitte vor der Nutzung ein Backup von `/config/.storage/finanzcheck.data` anlegen.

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

## Installation (HACS, benutzerdefiniertes Repository)
1. HACS → Integrationen → Menü → **Benutzerdefinierte Repositories** → `https://github.com/Reluca/ha-finanzcheck`, Kategorie *Integration*.
2. **FinanzCheck** installieren und Home Assistant neu starten.
3. Einstellungen → Geräte & Dienste → **Integration hinzufügen** → *FinanzCheck*.
4. Unter **Konfigurieren** festlegen, welche normalen Benutzer neben den Administratoren Zugriff haben.

## Datenschutz
Alle Daten liegen in `/config/.storage/finanzcheck.data`. Es werden keine Beträge ins Internet gesendet; für Kurse gehen nur ISIN und Börsenkürzel an Yahoo bzw. OpenFIGI.
Zugriff haben Administratoren und die in den Optionen gewählten Benutzer. Die Sensorwerte (nur Summen) kann technisch jeder HA-Benutzer lesen.

## Haftungsausschluss
FinanzCheck ist ein Hilfsmittel zur privaten Übersicht. Es bietet **keine Anlage-, Steuer- oder Rechtsberatung**. Kurse stammen von Drittanbietern ohne Gewähr.
Steuern fließen nicht in die Gewinnrechnung ein. Die Nutzung erfolgt auf eigene Verantwortung (siehe [LICENSE](LICENSE)).

## Entwicklung
Reine Logik ohne Home Assistant liegt in `custom_components/finanzcheck/*.py` und hat Tests: `python -X utf8 -I tests/test_<name>.py`.
