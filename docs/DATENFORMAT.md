# Datenformat, Updates und Sicherung

English: [DATA.md](DATA.md)

Diese Seite sagt ehrlich, wie FinanzCheck Daten speichert, was bei Updates passiert und wie du sie sichern und zurückholen kannst. Stand: Beta, siehe [Weg zur stabilen Version](ROADMAP.md#weg-zur-stabilen-version).

## Wo liegen die Daten?
- **Hauptdatei:** `/config/.storage/finanzcheck.data` (JSON im Speicherformat von Home Assistant, **nicht verschlüsselt**). Sie enthält alles: Kategorien, Posten, Ist-Werte, Depots, Positionen, Buchungen, Kurse, Pläne, Konten, Regeln und Einstellungen.
- **Langzeitstatistik** (`finanzcheck:*`) liegt in der Home-Assistant-Datenbank. Sie wird aus der Hauptdatei berechnet und lässt sich jederzeit neu aufbauen (Dienst `rebuild_statistics` bzw. Schaltfläche im Panel). Sie ist **keine** Sicherung.
- **Hochgeladene Dateien** (Kontoauszüge) werden nur zum Import gebraucht.

## Versionierung und Updates
- Die Daten tragen eine eigene **Schemaversion** (`schema_version`, aktuell **1**), unabhängig von der Versionsnummer der Home-Assistant-Speicherung. Ältere Bestände ohne Eintrag gelten als Version 1 und bekommen den Eintrag beim nächsten Speichern. Der Export schreibt die Schemaversion ebenfalls mit.
- Es gibt einen **Migrationsrahmen**: Wird das Format später geändert (Feld umbenannt, verschoben, gelöscht), läuft beim Laden pro Version ein Schritt „von n auf n+1“. Bisher gab es keine solchen Schritte, neue Versionen haben nur Felder **ergänzt** (fehlende Felder bekommen Standardwerte).
- **Vor der ersten Migration** legt FinanzCheck eine Kopie neben der Datendatei ab (`/config/.storage/finanzcheck.data.bak_schema<Version>`). Schlägt ein Schritt fehl, werden die Daten **nicht** geladen und nichts verändert; die Ursache steht im Log, die Integration zeigt unter Einstellungen > Geräte & Dienste den Fehler.
- **Schutz vor Rückstufung:** Stammen die Daten aus einer neueren Version von FinanzCheck, als installiert ist, lädt FinanzCheck sie nicht, schreibt nichts (die Datei bleibt unverändert) und meldet das im Log und an der Integration. Dann FinanzCheck aktualisieren oder eine Sicherung zurückspielen.
- Das ist **kein Versprechen, dass sich das Format nie ändert**, aber jede Änderung läuft über eine getestete Migration.
- **Zurück auf eine ältere Version** wird nicht unterstützt. Kennt die ältere Version eine Sammlung nicht, wird sie beim nächsten Speichern nicht mehr geschrieben und die Daten darin gehen verloren. Vor einem Update deshalb immer sichern.
- **Import-Daten:** Umsätze eines Imports tragen `import_id`; in den Einstellungen stehen `csv_profiles` (gemerkte CSV-Zuordnungen: Spaltenköpfe, Zuordnung, Name, Spaltennamen, letzte Nutzung; höchstens 10) und `import_log` (letzte 30 Importe mit Zahlen, den Quelldateien `files` – Dateiname ohne Pfad, Format, Layout, Zeitraum, Anzahl; ältere Einträge ohne – bis zu 30 übersprungenen Umsätzen und den dabei zusammengeführten manuellen Einträgen, damit „Rückgängig“ sie wiederherstellen kann) und `deleted_bookings` (gemerkte gelöschte Bank-Umsätze: Kennung, Signatur, Datum; bis zu 5000). Beides ist im Export und in der Wiederherstellung enthalten.
- Der Export hat eine eigene Formatkennung (`finanzcheck-export`, Formatversion 1) und die Programmversion, damit spätere Versionen ihn zuordnen können.

## Sichern
1. **Home-Assistant-Sicherung:** Die Hauptdatei liegt im Konfigurationsordner und ist damit Teil einer vollständigen Home-Assistant-Sicherung. **Prüfe, dass deine Sicherung die Konfiguration einschließt** (in der Sicherungsliste von Home Assistant nachsehen).
2. **Datei kopieren:** Vor jedem Update `/config/.storage/finanzcheck.data` an einen sicheren Ort kopieren.
3. **Export (ZIP):** Panel → *Einstellungen* → *Alle Daten exportieren (ZIP)* oder Dienst `export_data`. Enthält `finanzcheck.json` und je Tabelle eine CSV-Datei. Der Export ist **nicht verschlüsselt** und dient zum Lesen, Archivieren, Wechseln und zum Zurückspielen (siehe unten).

## Zurückholen
- **Aus einer Home-Assistant-Sicherung:** wie jede andere Konfigurationsdatei zurückholen.
- **Aus einer kopierten Datei:** Home Assistant stoppen, die Datei als `finanzcheck.data` nach `/config/.storage/` kopieren, Home Assistant starten. Danach in FinanzCheck die Statistik neu aufbauen lassen.
- **Aus dem Export:** Panel → *Einstellungen* → *Daten wiederherstellen* → *Aus Export wiederherstellen …* und das ZIP wählen (`finanzcheck_export_….zip`). Es gibt zwei Schritte: Zuerst eine **Vorschau** (Anzahl je Bereich, jetzt und im Export; es wird nichts verändert), dann *Jetzt wiederherstellen* mit Rückfrage. Dabei werden **alle jetzigen Daten durch den Export ersetzt**. Vorher sichert FinanzCheck den jetzigen Stand automatisch als ZIP in `/config/finanzcheck_export/vor_wiederherstellung_<Datum>_<Zeit>.zip` (lässt sich auf demselben Weg zurückspielen). Gelingt die Sicherung nicht, wird nichts geändert; schlägt das Ersetzen fehl, bleibt der alte Stand. Abgelehnt werden: Dateien, die kein FinanzCheck-Export sind, beschädigte Exporte, Exporte mit neuerem Format oder neuerer Schemaversion (dann FinanzCheck aktualisieren). Ältere Exporte werden über die Migrationen auf die aktuelle Schemaversion gehoben. Nicht Teil des Exports und daher nicht wiederherstellbar: Langzeitstatistik (danach neu aufbauen lassen) und der Alpha-Vantage-Schlüssel.

## Verschlüsselung
Die Hauptdatei ist nicht verschlüsselt. Eine Passphrase bei jedem Start wurde verworfen, weil Home Assistant oft neu startet. Alternativen ohne Eingabe wären möglich, haben aber Grenzen: Die Statistik in der Datenbank bliebe lesbar. Mehr dazu und zum Schutz im [Datenschutz](DATENSCHUTZ.md).

## Bei Datenverlust
Sicherung zurückholen (siehe oben), dann Statistik neu aufbauen. Was seit der Sicherung eingetragen wurde, fehlt. Kontoumsätze lassen sich meist erneut importieren (doppelte Umsätze werden erkannt, Wiederholen ist unkritisch).
