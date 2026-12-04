# Beta-Test: Anleitung für Tester

English: [BETA.en.md](BETA.en.md)

Danke, dass du FinanzCheck ausprobierst! Diese Seite sagt, was du brauchst, was getestet werden soll und wie du Fehler meldest.

## Bevor du anfängst
- **Getestet mit:** Home Assistant 2026.11.3 (Core in Docker, frische Testinstanz). Andere Versionen und Installationsarten (Supervisor/HAOS) sind mit dieser Fassung nicht geprüft.
- **Probiere es zuerst mit Demo-Daten aus** (Willkommenskarte im Panel). Sie sind erfunden, lassen sich mit einem Klick entfernen und berühren deine echten Daten nicht.
- **Mach ein Backup**, bevor du echte Daten eingibst: Datei `/config/.storage/finanzcheck.data` kopieren. Das ist der gesamte Datenbestand der Integration.
- **Nur auf einer Testinstanz oder mit Vorsicht auf der Hauptinstanz.** Die Integration schreibt nur in ihre eigene Datei und in die Langzeitstatistik (`finanzcheck:*`), ändert aber nichts an anderen Integrationen.
- Es werden **keine Beträge ins Internet gesendet.** Für Kurse gehen ISIN und Börsenkürzel an Yahoo bzw. OpenFIGI (und optional Alpha Vantage).

## Installation
Siehe [README](../README.md): Einstellungen → Marketplace → Durchstöbern → **Über Link hinzufügen** → `https://github.com/Reluca/ha-finanzcheck` → nach FinanzCheck suchen → installieren → Home Assistant neu starten → Integration hinzufügen → Strg+F5.

## Was ich gern getestet hätte
1. **Erster Start:** Willkommenskarte, Demo-Daten laden und wieder entfernen, danach ist alles leer.
2. **Geführte Einrichtung** mit deinen echten Daten: Konten, Depot, Positionen mit ISIN (kommt ein Kursverlauf?), feste Posten.
3. **Kontoumsätze importieren**, vor allem **CSV deiner Bank** (Spalten zuordnen, Probelauf lesen). Landen Umsätze fälschlich unter „Sonstige Ausgaben“? Stimmen Vorzeichen und Datumsformat?
4. **Kurse:** „Kurse jetzt abrufen“ mit deutschen und ausländischen Wertpapieren; optional Alpha-Vantage-Schlüssel; Kurse per CSV für Fonds ohne Online-Kurs.
5. **Sprache und Währung:** HA-Benutzerprofil auf Englisch, andere Währung in HA (nur Testinstanz!).
6. **Dashboard-Vorlage** im Panel (Reiter „Einstellungen“): Funktioniert sie bei dir? Stimmen die Entitäten?
7. **Neu in 0.17.0:** robustere Dublettenerkennung (mit Hinweis „mögliche Dubletten“), Regeln mit Reihenfolge und Herkunft, Regelvorschlag nach manueller Zuordnung, Miete und Nebenkosten im Starterpaket, aktueller Kurs im Depot-Assistenten. Neu in 0.16.0: Importprotokoll („Rückgängig“), „Regeln neu anwenden“, CSV-Profile, Export und **Wiederherstellung** (nur mit Testdaten!).
8. **Alles, was unklar ist:** Texte, Beschriftungen, fehlende Erklärungen.

## Bekannte Grenzen
- Kontoauszüge als **PDF** nur für bekannte Layouts (VR-Banken; Sparkasse mit getrennten Spalten Soll/Haben, nur an einem Demo-Auszug geprüft); PDFs sind je Bank und Filiale verschieden aufgebaut, für alle anderen Banken **CSV**. CSV-Zuordnungen (auch Sparkasse CSV-CAMT/CSV-MT940 und VR-Banken) wurden nur mit erfundenen Beispieldateien geprüft, nicht mit echten Bankexporten.
- Kursquelle **Yahoo** ist inoffiziell und kann Anfragen blocken oder sich ändern. Die zweite Quelle **Alpha Vantage** ist nicht mit vielen deutschen Symbolen geprüft.
- **Währungswechsel** in HA ändert die Einheit der Langzeitstatistik; nicht auf der Hauptinstanz ausprobieren.
- Das **Grafana-Dashboard** ist nur gegen die SQL-Abfragen getestet, nicht gegen ein echtes Grafana. Es braucht MariaDB/MySQL.
- Die eingebauten **Standardregeln** zur Zuordnung von Umsätzen sind auf deutsche Händler ausgelegt (abschaltbar).
- Steuern fließen nicht in die Gewinnrechnung ein. Es werden keine Orders ausgelöst.
- Die Oberfläche gibt es auf Deutsch und Englisch; weitere Sprachen fehlen.

## Fehler und Wünsche melden
Auf GitHub unter **Issues** → *New issue*: Vorlage „Fehler melden“ oder „Rückmeldung / Wunsch“.

**Bitte vorher unkenntlich machen:** IBANs, Kontonummern, Namen, Händlernamen mit Ortsbezug, Vertragsnummern, Beträge, API-Schlüssel, IP-Adressen und Zugangsdaten. Screenshots und Logauszüge vor dem Hochladen prüfen.

Hilfreich für Fehlermeldungen:
- FinanzCheck-Version (Einstellungen → Geräte & Dienste → FinanzCheck) und Home-Assistant-Version
- Was du getan hast, was passiert ist und was du erwartet hast
- Logauszug: Einstellungen → System → Protokolle (nach „finanzcheck“ filtern), oder in der Browser-Konsole (F12) bei Fehlern im Panel
