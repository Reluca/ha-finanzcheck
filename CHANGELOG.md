# Changelog

## Unveröffentlicht (Vorbereitung 1.0.0-Beta)
- **Neutrale Standardregeln (0.10.1):** Die eingebauten Zuordnungsregeln enthalten nur noch bundesweit bekannte Händler und Anbieter. Ortsbezogenes und Persönliches gehört in eigene Regeln. Eigene Regeln verstehen jetzt mehrere Muster mit `|` (ODER) und die Option `fallback` ("nur wenn kein Fixposten passt"); der Dienst `add_rule` akzeptiert auch einen Kategorienamen statt der Kennung. Namen der Depot- und Konto-Inhaber (und die Einstellung `ignore_words`) ziehen keine Fixposten mehr an; früher war das fest im Code.
- **CSV-Import für Kontoumsätze (0.10.0):** Beim Hochladen im Reiter Umsätze werden neben PDF-Auszügen (VR-Bank) jetzt CSV-Dateien beliebiger Banken gelesen. Kodierung, Trennzeichen, Kopfzeile (auch nach Vorspann) und Spalten werden erkannt und lassen sich im Dialog korrigieren (auch getrennte Soll/Haben-Spalten, Zahler/Empfänger, Vorzeichen umkehren, Datumsformat). Die Zuordnung wird je Dateikopf gemerkt. CSV-Dateien haben keine Saldoprüfung. Duplikate werden wie beim PDF erkannt.
- Freigegebene Benutzer werden in den Optionen der Integration gewählt (Administratoren haben immer Zugriff).
- Persönliche Daten aus Code, Tests und Beispielen entfernt.
- Repository-Struktur für HACS (hacs.json, Lizenz, Prüf-Workflows).

## 0.9.6 – 0.9.1 (privat)
Funktionsstand der Vorgängerversionen: Posten und Plan/Ist, Depot mit FIFO-Gewinnrechnung und Sparplänen, Konten, Kursabfrage (Yahoo, OpenFIGI),
Umsätze mit Regelzuordnung, Kontoauszug-Import (PDF), Admin-Panel, Monatskarte, Sensoren und Langzeitstatistik.
