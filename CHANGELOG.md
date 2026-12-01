# Changelog

## Unveröffentlicht (Vorbereitung 1.0.0-Beta)
- **Einrichtungshilfe (0.11.0):** Bei einer leeren Installation zeigt die Übersicht eine Willkommenskarte: Starterpaket (gängige Kategorien anlegen), Demo-Daten (frei erfunden, mit einem Klick restlos entfernbar, nur in leerer Installation, ohne Eintrag in die Langzeitstatistik) oder selbst anfangen. Danach führt die Checkliste „Erste Schritte“ durch Kategorien, Konten, Posten, Umsätze, Depot und Kurse; sie lässt sich ausblenden und unter „Kurse & Import“ wieder einblenden. Neue Dienste: `apply_starter_pack`, `set_demo_data`, `dismiss_onboarding`.
- **Neue Kategorie direkt in der Auswahl (0.11.0):** In allen Kategorie-Auswahlfeldern der Umsätze (Zeile, Schnellerfassung, Umsatz bearbeiten, Regel) und im Posten-Formular gibt es „+ Neue Kategorie …“; die neue Kategorie wird gleich ausgewählt, ohne dass das Formular verloren geht.
- **Sortierbare Umsatz-Tabelle (0.11.0):** Ein Klick auf einen Spaltenkopf sortiert auf- oder absteigend (Datum, Gegenseite, Verwendungszweck, Betrag, Kategorie/Posten, Herkunft).
- **Neutrale Standardregeln (0.10.1):** Die eingebauten Zuordnungsregeln enthalten nur noch bundesweit bekannte Händler und Anbieter. Ortsbezogenes und Persönliches gehört in eigene Regeln. Eigene Regeln verstehen jetzt mehrere Muster mit `|` (ODER) und die Option `fallback` ("nur wenn kein Fixposten passt"); der Dienst `add_rule` akzeptiert auch einen Kategorienamen statt der Kennung. Namen der Depot- und Konto-Inhaber (und die Einstellung `ignore_words`) ziehen keine Fixposten mehr an; früher war das fest im Code.
- **CSV-Import für Kontoumsätze (0.10.0):** Beim Hochladen im Reiter Umsätze werden neben PDF-Auszügen (VR-Bank) jetzt CSV-Dateien beliebiger Banken gelesen. Kodierung, Trennzeichen, Kopfzeile (auch nach Vorspann) und Spalten werden erkannt und lassen sich im Dialog korrigieren (auch getrennte Soll/Haben-Spalten, Zahler/Empfänger, Vorzeichen umkehren, Datumsformat). Die Zuordnung wird je Dateikopf gemerkt. CSV-Dateien haben keine Saldoprüfung. Duplikate werden wie beim PDF erkannt.
- Freigegebene Benutzer werden in den Optionen der Integration gewählt (Administratoren haben immer Zugriff).
- Persönliche Daten aus Code, Tests und Beispielen entfernt.
- Repository-Struktur für HACS (hacs.json, Lizenz, Prüf-Workflows).

## 0.9.6 – 0.9.1 (privat)
Funktionsstand der Vorgängerversionen: Posten und Plan/Ist, Depot mit FIFO-Gewinnrechnung und Sparplänen, Konten, Kursabfrage (Yahoo, OpenFIGI),
Umsätze mit Regelzuordnung, Kontoauszug-Import (PDF), Admin-Panel, Monatskarte, Sensoren und Langzeitstatistik.
