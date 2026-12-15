# Datenschutz und Datensicherheit

Diese Seite beschreibt, wo FinanzCheck deine Daten speichert, welche Verbindungen ins Internet es gibt und was es **nicht** schützt. Sie beschreibt den Stand der Version im Kopf von [CHANGELOG.md](../CHANGELOG.md) und wurde anhand des Quellcodes geprüft. Keine Rechtsberatung.

**Kurz:** Alles liegt lokal in deinem Home Assistant. Es gibt keine Cloud, keine KI-Dienste, keine Telemetrie und keine Werbung. Ins Internet gehen nur Kursabfragen (ISIN bzw. Börsenkürzel), **sofern du die Online-Kursabfrage eingeschaltet hast**, und, einmalig, die Nachinstallation des Pakets `pypdf`.

## 1. Was wird wo gespeichert?

| Was | Wo | Hinweis |
|---|---|---|
| Alle Finanzdaten (Konten, Umsätze, Posten, Depot, Regeln, Einstellungen) | `/config/.storage/finanzcheck.data` | Klartext (JSON), **nicht verschlüsselt** |
| Langzeitstatistik (Summen, Kategorien je Monat, Depotwerte) | Recorder-Datenbank von Home Assistant, Statistik-IDs `finanzcheck:*` | Klartext in der HA-Datenbank |
| Sensorwerte (nur Summen) | HA-Zustände und -Verlauf | Jeder HA-Benutzer kann sie lesen |
| Hochgeladener Kontoauszug (PDF/CSV), nur bis zum Import | `/config/finanzcheck_import/bookings.json` | Wird nach dem Import gelöscht (Standard: `delete_file: true`) |
| Datenexport (ZIP) | Download im Browser, oder bei Dienst `export_data` in `/config/finanzcheck_export/` | Klartext (JSON und CSV), **nicht verschlüsselt**, außer du vergibst beim Export ein Passwort (dann `.fcbak`, AES-256-GCM; das Passwort wird nicht gespeichert, ohne Passwort gibt es keinen Zugang); der Dienst legt die Datei dauerhaft ab, bis du sie löschst |
| Amazon-Bestellungen (optional, aus deiner Exportdatei oder dem kopierten Seitentext) | `/config/.storage/finanzcheck.data` (Sammlung `amazon`) | Artikelnamen, Preise, Warengruppen und Bestelldaten im Klartext; FinanzCheck ruft sie nie bei Amazon ab. **Amazon-Daten entfernen** löscht sie |
| Alpha-Vantage-Schlüssel (optional) | Optionen der Integration (HA-Konfigurationseintrag) | Klartext in `/config/.storage/core.config_entries` |

Die hochgeladenen PDF/CSV-Dateien selbst werden nicht gespeichert. Gespeichert werden nur die daraus gelesenen Umsätze und im Importprotokoll der **Dateiname** (ohne Pfad), damit nachvollziehbar bleibt, was woher kam. Wähle keine Dateinamen mit persönlichen Angaben, wenn dich das stört.

## 2. Verbindungen ins Internet

Die Anfragen kommen von deinem Home-Assistant-Server. Die Dienste sehen dessen IP-Adresse.

| Ziel | Wann | Was wird gesendet | Was nicht |
|---|---|---|---|
| **Yahoo Finance** (`query1.finance.yahoo.com`) | Nur bei eingeschalteter Online-Kursabfrage. Kursabruf: automatisch alle 3 Stunden, bei „Kurse jetzt abrufen“ und im Assistenten, wenn du eine ISIN eingibst | ISIN (Suche) bzw. Börsenkürzel (Kursverlauf), bei Positionen mit Fremdwährung zusätzlich das Wechselkurs-Symbol (z. B. `USDEUR=X`), Kennung `User-Agent: Mozilla/5.0` | Beträge, Stückzahlen, Namen, Kontodaten |
| **OpenFIGI** (`api.openfigi.com`) | Nur wenn Yahoo zu einer ISIN kein brauchbares Symbol findet | ISIN, ohne Schlüssel und Konto | wie oben |
| **Alpha Vantage** (`www.alphavantage.co`) | Nur wenn du in den Optionen einen eigenen Schlüssel einträgst und Yahoo nichts liefert | Börsenkürzel bzw. ISIN als Suchbegriff und **dein API-Schlüssel** | wie oben |
| **PyPI** (über die Paketinstallation von Home Assistant) | Einmalig beim ersten PDF-Upload, wenn `pypdf` fehlt | Paketname und Version (`pypdf==7.1.1`) | alle Finanzdaten |

Wichtig dazu:
- **Die Liste deiner ISINs verrät, was du im Depot hast.** Beträge und Mengen werden nicht gesendet, aber ein Kursdienst sieht, welche Wertpapiere regelmäßig abgefragt werden. Wer das nicht möchte, schaltet die Kursabfrage aus (siehe Abschnitt 4) und trägt Kurse von Hand oder per CSV ein.
- Alle Kursquellen sind Drittanbieter mit eigenen Bedingungen. Yahoo ist eine inoffizielle Schnittstelle.
- Die Oberfläche (Panel, Monatskarte) lädt nichts von fremden Servern nach (keine Schriftarten, keine Skripte, keine Bilder aus dem Netz).
- Es gibt **keine Telemetrie, keine Fehlerberichte nach außen, keine Cloud-Synchronisierung und keine KI-Funktion.** Es gibt keine Anbindung an Bankserver (kein FinTS/PSD2); Umsätze kommen nur über deine Datei.

## 3. Wer darf was sehen?

Stand: im Code geprüft (0.17.0). „Berechtigt“ heißt: **Administratoren** und die in den Optionen der Integration gewählten Benutzer. Ohne Auswahl sind es nur die Administratoren. Die Prüfung läuft **auf dem Server**, nicht nur in der Oberfläche; ein Test (`tests/test_access.py`) stellt sicher, dass kein Websocket-Befehl, keine HTTP-Schnittstelle und kein Dienst ohne diese Prüfung hinzukommt.

| Was | Wer kann es |
|---|---|
| Panel-Daten (Buchungen, Posten, Depot, Konten), Monatskarte (Datenabruf) | berechtigte Benutzer |
| Alle Änderungen über das Panel (Websocket `finanzcheck/call`) | berechtigte Benutzer |
| Dienste `finanzcheck.*` (auch Entwicklerwerkzeuge) | berechtigte Benutzer; **Automationen und Skripte ohne Benutzerbezug sind erlaubt** |
| Upload von Kontoauszügen, Export (Download), Wiederherstellung | berechtigte Benutzer |
| Eintrag „FinanzCheck“ in der Seitenleiste | sichtbar für alle, ohne Berechtigung öffnet sich nichts |
| Programmdateien des Panels (JavaScript) | jeder angemeldete Benutzer; enthalten nur Code, **keine Daten** |
| **Sensorwerte** (Summen: Ausgaben, Einnahmen, Depotwert, Kontostände, Vermögen u. a.) | **jeder Home-Assistant-Benutzer**, ebenso Dashboards, Automationen, Sprachassistenten, die Sensoren freigeben |
| **Langzeitstatistik** (Summen je Monat, Kategorien) in der Home-Assistant-Datenbank | jeder mit Zugriff auf die Datenbank (z. B. Grafana, Datenbank-Add-on) |
| Dateien: `/config/.storage/finanzcheck.data`, `/config/finanzcheck_export/` (Exporte und Sicherungen vor einer Wiederherstellung), `/config/finanzcheck_import/` | jeder mit Zugriff auf `/config` (Dateizugriff, Samba/SSH-Add-on, Docker-Volume) |

Was das für dich heißt:
- Wer die **Summen** nicht für jeden Benutzer sichtbar haben möchte, muss die Sensoren selbst begrenzen (z. B. Dashboards nur für Administratoren, nicht in Sprachassistenten freigeben). FinanzCheck kann das bisher nicht abschalten.
- Einzelne Buchungen, Händler und Depotpositionen sind **nicht** über Sensoren sichtbar, nur über das Panel (berechtigte Benutzer) und die Dateien.
- **Es gibt keinen PIN-Schutz** (z. B. für ein Wandtablet, das als Administrator angemeldet ist). Wer am Gerät angemeldet ist, sieht alles, was sein Benutzer sehen darf. Dafür einen eigenen Benutzer ohne Berechtigung verwenden.
- Exporte und Sicherungen in `/config/finanzcheck_export/` sind unverschlüsselt und bleiben liegen, bis du sie löschst.

## 4. Kursabfrage ein- und ausschalten

Die Online-Kursabfrage (Yahoo, OpenFIGI, Alpha Vantage) hat einen Schalter: im Panel unter **Einstellungen** → **Online-Kursabfrage verwenden** (oder Dienst `set_online_prices`). Ausgeschaltet werden **keine Kursanfragen** gesendet, weder automatisch noch über „Kurse jetzt abrufen“. Kurse pflegst du dann über **Kurs** (von Hand) oder **Kurse (CSV)**.

- **Neue Installation:** startet **ausgeschaltet**.
- **Bestehende Installation** (beim Update auf 0.16.0 sind schon Daten vorhanden): behält ihr bisheriges Verhalten, die Abfrage bleibt **eingeschaltet**. Wer sie nicht will, schaltet sie aus.
- Der Alpha-Vantage-Schlüssel wird bei ausgeschalteter Abfrage nicht benutzt; du kannst ihn zusätzlich in den Optionen löschen.
- **Zweite Kursquelle:** Alpha Vantage ist der Rückfall, wenn Yahoo nichts liefert. Er ist **nur aktiv, wenn du in den Optionen einen eigenen Schlüssel einträgst** (neue Installationen: kein Schlüssel, also aus) und hängt zusätzlich am Schalter oben. Der Schlüssel steht im Klartext in `/config/.storage/core.config_entries` (nicht in den FinanzCheck-Daten und nicht im Export). Weitere Quellen gibt es bewusst nicht, solange sie nicht gebraucht werden.
- **Wenn eine Kursquelle ausfällt:** FinanzCheck rechnet nie mit einem fehlenden Kurs als 0 und stürzt nicht ab; ein Fehler bei einer Position stoppt die anderen nicht. Eine Position **ohne Kurs** fehlt in Depotwert und Vermögen, **veraltete Kurse** (älter als 5 Tage) und Positionen, für die der letzte Abruf nichts geliefert hat, meldet das Panel oben in der Übersicht und im Depot als „Kurs-Hinweis“. Dann gilt der letzte bekannte Kurs; Kurse lassen sich jederzeit von Hand (**Kurs**) oder per **Kurse (CSV)** eintragen. Die Hinweise zum letzten Abruf stehen nur im Speicher und verschwinden beim Neustart, bis der nächste Abruf lief.
- Die einmalige Nachinstallation von `pypdf` beim ersten PDF-Upload hängt nicht an diesem Schalter. Wer nur CSV nutzt, braucht sie nicht.

## 5. Was FinanzCheck nicht schützt

- Die Daten sind **nicht verschlüsselt**. Wer `/config` lesen kann (Dateizugriff, Samba/SSH-Add-on, Docker-Volume, gestohlener Datenträger), kann alles lesen.
- Backups von Home Assistant enthalten `/config/.storage`. Sie sind nur so sicher wie dein Backup-Passwort bzw. der Ort, an dem sie liegen. Home Assistant verschlüsselt eigene Backups standardmäßig; **prüfe das in deinen Backup-Einstellungen**, besonders bei Sicherungen in die Cloud.
- Ein eigenes Verschlüsselungs- oder Passwortverfahren gibt es nicht. Eine Verschlüsselung mit Passwort nach jedem Neustart wurde bewusst verworfen, weil Home Assistant oft neu gestartet wird.
- Die Langzeitstatistik liegt in der HA-Datenbank und wäre auch bei einer verschlüsselten FinanzCheck-Datei offen.

## 6. Empfehlungen

1. Dienste wie Samba, SSH oder ein Dateieditor nur mit Passwort und nur im Heimnetz betreiben; Home Assistant nicht ohne starken Schutz ins Internet stellen.
2. Nur Personen als Benutzer freigeben, die die Finanzdaten sehen dürfen, und Normalbenutzer ohne Administratorrechte anlegen.
3. HA-Backups verschlüsseln lassen und den Schlüssel getrennt aufbewahren.
4. Vor größeren Änderungen eine Kopie von `/config/.storage/finanzcheck.data` anlegen.
5. Wenn du FinanzCheck-Daten in Fehlerberichten (GitHub) zeigst: Beträge, IBANs und Namen vorher schwärzen.

## 7. Löschen

Entfernst du die Integration, bleibt `/config/.storage/finanzcheck.data` liegen. Lösche die Datei von Hand, wenn die Daten weg sollen. Die Statistik `finanzcheck:*` bleibt in der Recorder-Datenbank, bis sie dort von Hand bereinigt wird.
