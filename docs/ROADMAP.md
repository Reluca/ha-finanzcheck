# Vision, Roadmap und Weg zur stabilen Version

English: [ROADMAP.en.md](ROADMAP.en.md)

## Vision
FinanzCheck ist eine **lokale Finanzintegration für Home Assistant**: ein Überblick über Haushaltsbuch, Fixkosten und Depot dort, wo man ohnehin sein Zuhause steuert.

**Grundsätze**
1. **Lokal zuerst.** Alle Daten bleiben im eigenen Home Assistant. Keine Pflicht zu Cloud, Konto oder KI. Externe Verbindungen (z. B. Kurse) sind abschaltbar und im [Datenschutz](DATENSCHUTZ.md) dokumentiert.
2. **Überblick statt Vollständigkeit.** FinanzCheck zeigt, wo das Geld bleibt, was fällig wird und wie das Depot steht. Es will kein vollständiges Buchhaltungs- oder Vermögensverwaltungssystem sein.
3. **Schlank und verständlich.** Wenige, gut gemachte Funktionen. Neues kommt nur, wenn es mehrfach gebraucht wird und das Produkt nicht überlädt.
4. **Ehrlich.** Diese Doku sagt, was geht, was geplant ist und was bewusst nicht kommt, auch bei den Grenzen (Datei nicht verschlüsselt, Sensorwerte für alle HA-Benutzer lesbar).
5. **Vertrauen vor Tempo.** Probelauf vor jedem Import, Export in offenen Formaten, nachvollziehbare [Rechenregeln](RECHENREGELN.md), Tests, Migrationen bei Updates.

**Abgrenzung:** FinanzCheck ist kein Ersatz für ein vollständiges Haushaltsbuch oder eine vollwertige Depotverwaltung. Zielgruppe sind private Haushalte mit Home Assistant, ein gemeinsamer Nutzerkreis, kein Multi-User.

## Roadmap
Reihenfolge nach Nutzen und Nachfrage, **ohne Terminzusagen**. Ein Wunsch kommt in den Plan, wenn er mehrfach genannt wurde, lokal und ohne Pflicht-Cloud geht, den Überblick verbessert und für eine Person pflegbar bleibt.

| Bereich | Stand |
|---|---|
| Import: CSV jeder Bank, PDF (VR-Banken) | vorhanden |
| Import: Sparkasse (CSV- und PDF-Auszug), CAMT.053, MT940 | geplant |
| Import rückgängig machen, Dubletten auch gegen gelöschte Buchungen | vorhanden |
| Regeln bearbeiten, Reihenfolge ändern, Regel aus Korrektur ableiten | vorhanden |
| Lokale Kategorievorschläge | geplant |
| Buchung auf mehrere Kategorien aufteilen | geplant (Konzept liegt vor) |
| Wiederkehrende Zahlungen erkennen, Hinweise bei Abweichung, Budgets | geplant |
| Depot: Transaktionshistorie, Ausschüttungen, Renditekennzahlen | geplant |
| Zweite Kursquelle (Alpha Vantage) und Hinweis bei Kursausfall | vorhanden |
| Zugriffsschutz klären (wer sieht Panel und Sensorwerte) | geplant |
| Verschlüsselte Sicherung (Passwortschutz) | geplant |
| Wiederherstellung aus dem Export (Vorschau, Sicherung vorher) | vorhanden |
| Export aller Daten (ZIP, JSON und CSV) | vorhanden |
| Kursabfrage abschaltbar | vorhanden |
| FinTS-Bankabfrage, lokale KI (optional), Mehrbenutzer-Sichten, Kursalarme, Watchlist, Benchmark, Krypto, weitere Kursquellen, OFX/QIF/XLSX | nur bei Nachfrage |
| Steuerberechnung, Darlehen mit Tilgungsplan, Vorsorge- und Rentensimulation, OCR für Belege | **bewusst nicht** |

Den genauen Stand der Aufgaben pflegt der Projektinhaber in einem privaten Backlog. Wünsche und Rückmeldungen bitte als [Issue](../../../issues) (ohne persönliche Daten).

## Weg zur stabilen Version
FinanzCheck ist **Beta**. Der Wechsel zu einer stabilen Version hängt nicht an einem Datum, sondern an Kriterien:

- [x] **Datenformat mit Versionsnummer und Migrationen,** die mit Tests belegt sind (heute gibt es keine Migrationen, siehe [Datenformat und Sicherung](DATENFORMAT.md)).
- [x] **Wiederherstellung** aus dem Export oder einer Sicherung ist dokumentiert und getestet.
- [ ] **Bankformate geprüft** mit anonymisierten echten Beispieldateien mindestens der Sparkasse und einer weiteren Bank (heute nur erfundene CSV-Beispiele).
- [ ] **Zugriffsschutz geklärt** und dokumentiert.
- [x] **Kursquelle mit Ausfallverhalten:** fällt eine Quelle aus, gibt es einen Hinweis statt falscher Werte.
- [ ] **Mehrere Tester** über einen längeren Zeitraum ohne offene schwere Fehler.
- [x] **Tests und Prüfungen** laufen bei jedem Stand grün (automatisch auf GitHub), jede Version hat Tag, Changelog und Versionsnummer.

Was davon erreicht ist, steht in dieser Liste und im [Changelog](../CHANGELOG.md).

## Pflege und Zusammenarbeit
FinanzCheck wird von **einer Person** gepflegt und mit Hilfe von Claude Code entwickelt (siehe [Blogbeitrag](https://blog.reluca-ha-v8.de/finanzcheck-integration/)). Es gibt keine Zusagen zu Antwortzeiten oder Terminen. Beiträge sind willkommen, vor allem **Bankformate (anonymisierte Beispieldateien)** und **Übersetzungen**: [CONTRIBUTING.md](../CONTRIBUTING.md).
