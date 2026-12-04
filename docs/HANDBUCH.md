# FinanzCheck – Benutzerhandbuch

[English](MANUAL.md) · **Deutsch**

Dieses Handbuch erklärt, **was du wo im Panel tun kannst** und welche Schaltfläche wofür da ist. Wie im Hintergrund gerechnet wird, steht in den [Rechenregeln](RECHENREGELN.md); alle Aktionen für Automationen stehen unter [Dienste](DIENSTE.md).

**Inhalt**
1. [Die Idee in drei Minuten](#1-die-idee-in-drei-minuten)
2. [Erster Start](#2-erster-start)
3. [Reiter Übersicht](#3-reiter-übersicht)
4. [Reiter Posten (der Plan)](#4-reiter-posten-der-plan)
5. [Reiter Monat (Plan und Ist)](#5-reiter-monat-plan-und-ist)
6. [Reiter Umsätze (Kontobewegungen)](#6-reiter-umsätze-kontobewegungen)
7. [Reiter Konten](#7-reiter-konten)
8. [Reiter Depot](#8-reiter-depot)
9. [Reiter Import und Einstellungen](#9-reiter-import-und-einstellungen)
10. [Optionen der Integration](#10-optionen-der-integration)
11. [Typische Abläufe](#11-typische-abläufe)
12. [Häufige Fragen und Probleme](#12-häufige-fragen-und-probleme)

---

## 1. Die Idee in drei Minuten

FinanzCheck beantwortet drei Fragen:

| Frage | Wo im Panel |
|---|---|
| **Was habe ich?** Konten und Wertpapiere, daraus das Gesamtvermögen. | Konten, Depot, Übersicht |
| **Was ist geplant und was ist wirklich passiert?** Feste Einnahmen und Ausgaben (Miete, Gehalt, Versicherungen) als Plan, dazu das, was tatsächlich vom Konto ging. | Posten, Monat, Umsätze |
| **Wie entwickelt sich das?** Verläufe als Sensoren, Diagramme und optional in Grafana. | Übersicht, Dashboard |

Die wichtigsten Begriffe:

- **Kategorie:** Sammelgruppe wie *Lebensmittel*, *Energie* oder *Gehalt*. Jede Kategorie ist entweder **Ausgabe**, **Einnahme**, **Sparen** oder **Vorsorge**.
- **Posten:** ein fester, regelmäßiger Betrag in einer Kategorie, z. B. *Miete 850 € monatlich am 1.*. Posten bilden den **Plan**.
- **Umsatz:** eine einzelne Kontobewegung, entweder aus einem Kontoauszug (Bank) oder von Hand erfasst.
- **Ist:** der tatsächliche Betrag eines Postens in einem Monat. Er kommt aus einem zugeordneten Umsatz, aus deiner Eingabe oder automatisch ab Fälligkeit.
- **Konto:** Girokonto, Tagesgeld, Bargeld … mit Stand und Verlauf.
- **Depot, Position, Buchung:** Wertpapierdepot, darin Fonds/ETFs/Aktien, dazu Käufe und Verkäufe.

**Wichtig:** FinanzCheck greift **nie** auf dein Bankkonto zu und löst keine Order aus. Du legst Daten selbst an oder lädst Kontoauszüge hoch. Alles bleibt lokal in Home Assistant.

## 2. Erster Start

1. Nach der Installation erscheint **FinanzCheck** in der Seitenleiste. Beim ersten Mal einmal **Strg+F5** drücken, damit der Browser die neue Oberfläche lädt.
2. Auf der **Übersicht** erscheint bei einer leeren Installation die Willkommenskarte mit vier Wegen:

| Schaltfläche | Was passiert |
|---|---|
| **Geführte Einrichtung starten** | Der Assistent führt in sechs Schritten durch: Kategorien, Konten, Depot, Positionen mit Anfangsbestand, feste Posten, Kontoumsätze. Jeder Schritt lässt sich **überspringen**; mit **Assistent beenden** hörst du jederzeit auf. |
| **Starterpaket anlegen** | Legt gängige Kategorien an (Lebensmittel, Energie, Gehalt …). Nichts Vorhandenes wird geändert. |
| **Demo-Daten laden** | Erfundene Beispieldaten zum Ausprobieren. Oben erscheint ein Banner mit **Demo-Daten entfernen**; das löscht nur die Demo-Einträge. Solange Demo aktiv ist, schreibt FinanzCheck keine Langzeitstatistik. |
| **Selbst anfangen** | Blendet die Karte aus; du legst alles selbst an. |

3. Danach zeigt die **Checkliste „Erste Schritte“** auf der Übersicht, was noch fehlt, und springt mit **Öffnen** in den passenden Reiter. **Ausblenden** schließt sie; unter *Einstellungen* lässt sie sich wieder einblenden.

> **Tipp:** Wenn du unsicher bist, starte mit den **Demo-Daten**, klicke durch alle Reiter, entferne die Demo-Daten wieder und beginne dann mit der geführten Einrichtung.

## 3. Reiter Übersicht

Nur zum Ansehen. Oben stehen Kennzahlen als Kacheln:

- **Vermögen gesamt** = Depotwert + Kontostände
- **Depotwert, Einstand Depot, Kontostände**
- **Gewinn/Verlust offen, realisiert, historisch, seit Kauf gesamt** (Erklärung: [Rechenregeln](RECHENREGELN.md#depot-und-gewinnverlust-fifo))
- **Ausgaben/Einnahmen Plan und Ist (Monat)**, **Saldo Plan**, **Sparen/Vorsorge Plan**, **Laufende Ausgaben**
- **Zu bestätigende Buchungen:** automatisch erzeugte Depotbuchungen aus Plänen, die du noch prüfen solltest

Darunter: **Vermögensverlauf** (Diagramm), **Depot nach Inhaber** und **nach Depot**. Positionen ohne Kurs stehen unter **Ohne Kurs**; dort setzt du den Kurs im Reiter Depot von Hand.

Unten steht, von wann der letzte Kurs ist. Bei Aktien und ETFs können das Zwischenstände während des Handelstags sein.

Rechts oben in jedem Reiter: **↻ Neu laden** liest alle Daten neu.

## 4. Reiter Posten (der Plan)

Hier legst du **Kategorien** und **feste Posten** an. Die Posten bilden den Plan für jeden Monat.

| Schaltfläche | Zweck |
|---|---|
| **+ Neuer Posten** | Neuen festen Betrag anlegen (Formular siehe unten). |
| **+ Neue Kategorie** | Neue Gruppe anlegen: Name, Richtung (Ausgabe/Einnahme/Sparen/Vorsorge), optional Symbol (z. B. `mdi:home`). Der Haken „gelten ab Fälligkeit automatisch als Ist“ ist für Gehalt, Rente und Daueraufträge gedacht. |
| **Archivierte zeigen** | Blendet archivierte Posten und Kategorien ein. |
| **Kategorie bearbeiten** (an jeder Kategorie) | Name, Symbol, automatisches Ist, archivieren. |
| **Bearbeiten** (am Posten) | Name, Kategorie, Gültigkeit, Rhythmus, Fälligkeit, Notiz. |
| **Betrag ändern** | Neuer Betrag **ab einem Monat**. Frühere Monate behalten den alten Betrag. Nutze das bei Preiserhöhungen, statt den Posten zu überschreiben. |
| **Archivieren / Aktivieren** | Posten ausblenden, ohne die Historie zu verlieren. |

**Formular „Neuer Posten“:**
- **Name** und **Kategorie** (dort auch „+ Neue Kategorie …“ möglich)
- **Betrag pro Fälligkeit** und **gilt ab Monat**
- **Rhythmus:** alle N Monate, optional mit Startmonat (monatlich, vierteljährlich, jährlich …)
- **Fälligkeitstag:** 1–31 oder `end` für Monatsende
- **Ist automatisch:** *ja* = der Betrag gilt ab Fälligkeit als bezahlt (Gehalt, Dauerauftrag); *nein* = du trägst das Ist selbst ein oder es kommt aus einem Umsatz; *wie Kategorie* = Einstellung der Kategorie
- Optional: **Wer**, **Vertragsnummer**, **Notiz**

## 5. Reiter Monat (Plan und Ist)

Die Monatsansicht vergleicht je Posten Plan und Ist.

- Mit **◀ Vormonat**, **Aktueller Monat**, **Nächster Monat ▶** oder dem Monatsfeld wechselst du den Monat.
- Oben fasst eine Tabelle Plan und Ist je Richtung zusammen.
- In der Postenliste gibt es pro Zeile ein **Ist-Feld**: Betrag eintippen, **Enter** oder **Tab** zum Speichern. **Leer speichern** löscht deinen eigenen Wert.
- Die Marke neben dem Wert zeigt die Herkunft: **Bank** (aus einem zugeordneten Umsatz), **automatisch** (ab Fälligkeit). **Dein eigener Wert hat immer Vorrang.**

## 6. Reiter Umsätze (Kontobewegungen)

Hier landen alle einzelnen Kontobewegungen, aus Kontoauszügen oder von Hand.

### Oben: Monat, Filter, Kennzahlen
- **Monat** wechseln wie im Reiter Monat.
- **Anzeige:** *Alle*, *Offen (ohne Zuordnung)*, *Laufende Ausgaben*, *Fixposten*, *Umbuchungen*, *Einnahmen*, *Manuell erfasst*.
- Kacheln: Laufende Ausgaben, Fixposten (Bank), Umbuchungen, Sonstige Einnahmen, **Offen** (noch ohne Zuordnung).

### Ausgabe oder Einnahme von Hand erfassen
Beschreibung, Betrag (immer positiv), Datum, Kategorie und Ausgabe/Einnahme wählen, **Hinzufügen**. Gut für Barzahlungen.

### Die Umsatztabelle
- Ein Klick auf einen **Spaltenkopf** sortiert; nochmal klicken kehrt um.
- In der Spalte **Kategorie / Posten** wählst du direkt die Kategorie per Auswahlliste („+ Neue Kategorie …“ legt sie sofort an). Zeilen mit einem **Fixposten** zeigen diesen Namen.
- **Regelvorschlag:** Änderst du die Kategorie oder den Fixposten eines Umsatzes von Hand (Auswahlfeld in der Liste oder „Bearbeiten“) und gibt es weitere Umsätze derselben Gegenseite, fragt FinanzCheck, ob eine **Regel für ähnliche Umsätze** angelegt werden soll. Das Fenster nennt, wie viele Umsätze es sind und wie viele davon anders zugeordnet würden (von Hand gesetzte nie), und zeigt bis zu drei Beispiele. „Regel anlegen“ öffnet das Regelformular mit dem Vorschlag (änderbar); nach dem Speichern öffnet sich „Regeln neu anwenden“ mit Zeitraum und Vorschau. Es wird nichts geändert, bevor du das bestätigst. Kein Vorschlag, wenn es keine weiteren Umsätze der Gegenseite gibt oder die gleiche Regel schon besteht.
- Die **Herkunft**-Marken: *Bank*, *manuell*, *offen*, *Umbuchung* und, wenn eine Regel zugeordnet hat, *Regel: <Suchtext>* (deine Regel), *Standard: <Kategorie>* (eingebaute Standardregel) oder *von Hand* (von dir gesetzt, wird nie überschrieben).

| Schaltfläche in der Zeile | Zweck |
|---|---|
| **Regel** | Aus diesem Umsatz eine **Regel** machen: „Wenn der Text … enthält, dann Kategorie/Posten …“. Das Formular erklärt als Wenn-dann-Text, was passiert. Die Regel gilt für künftige Importe sofort; **vorhandene Umsätze ändert sie nicht**, dafür gibt es „Regeln neu anwenden“ (Reiter Einstellungen). |
| **Bearbeiten** | Kategorie, Fixposten, Notiz ändern. Bei **manuellen** Umsätzen auch Betrag, Datum, Beschreibung. **Bank-Umsätze bleiben unverändert** (nur Zuordnung und Notiz). Hier kannst du auch eine **Umbuchung auf ein eigenes Konto** markieren. |
| **Löschen** | Umsatz entfernen. Ein Bank-Umsatz kommt beim erneuten Einlesen derselben Datei wieder. |

Kontoauszug-Import, Regeln und Wartung findest du in den Reitern **Import** und **Einstellungen** (Abschnitt 9).

Regeln wirken auch auf **von Hand erfasste** Umsätze, solange du beim Erfassen keine Kategorie wählst (Regeltext = Beschreibung). Wählst du eine Kategorie, gilt der Umsatz als von Hand gesetzt.

## 7. Reiter Konten

Eine Zeile pro Konto mit Bank, Inhaber, Art, Stand, Datum, Änderung und Mini-Verlauf. Unten rechts steht die **Summe**.

| Schaltfläche | Zweck |
|---|---|
| **+ Neues Konto** | Bezeichnung, Bank, IBAN/Nummer, Inhaber, Art, **aktueller Stand** und Datum. |
| **Neuer Stand** | Neuen Kontostand zu einem Datum eintragen. Der alte Stand bleibt im Verlauf. Das ist die normale Pflege, z. B. einmal im Monat. |
| **Verlauf** | Alle bisherigen Stände; einzelne lassen sich löschen. |
| **Bearbeiten** | Stammdaten ändern. |
| **Archivieren** | Konto zählt nicht mehr in Summen und Verläufen. |

## 8. Reiter Depot

Drei Ebenen: **Depot** (z. B. bei einer Bank) → **Position** (Fonds, ETF, Aktie) → **Buchung** (Kauf, Verkauf, Umschichtung).

### Leiste oben
- **+ Neues Depot**, **+ Neue Position**, **+ Neue Buchung**, **+ Neuer Plan**
- **Archivierte zeigen**, **Positionen mit 0 Stück ausblenden**
- **Gewinnrechnung ab:** Stichtag, ab dem Gewinn und Verlust gezählt werden. Der Bestand an diesem Tag gilt als Einstand. Eine Änderung rechnet alles neu.

### Depots
Tabelle mit Wert, Gewinn/Verlust offen und gesamt. **Bearbeiten** ändert Name, Inhaber (mit Komma getrennt), Nummer, Bank oder archiviert.

### Positionen
- Mit **ISIN** holt FinanzCheck den Kurs automatisch. Ohne ISIN setzt du Kurse selbst.
- Positionen mit **Gruppe** erscheinen zusammengefasst; ein Klick auf die Gruppe klappt sie auf.
- Schaltflächen pro Position:

| Schaltfläche | Zweck |
|---|---|
| **Kurs** | Einen Kurs von Hand für ein Datum setzen. |
| **Kurse (CSV)** | Kurshistorie aus einer CSV-Datei laden (z. B. Rücknahmepreise einer Fondsgesellschaft). Du siehst zuerst eine Vorschau und ordnest Datum- und Kursspalte zu. |
| **Buchung** | Neue Buchung für diese Position. |
| **Buchungen** | Filtert die Buchungstabelle auf diese Position. |
| **Bearbeiten** | Name, ISIN, Depot, Unterdepot, Gruppe, historischer Gewinn/Verlust, Kurssymbol, archivieren. |

### Buchungen
Käufe, Verkäufe, Umschichtungen mit Datum, Stück, Kurs, Gebühr, Steuer. **Wichtig:** Das ist nur ein Eintrag in FinanzCheck, **es wird nichts bei der Bank ausgelöst**. **Korrigieren** und **Löschen** pro Zeile; **Alle Buchungen zeigen** hebt die Begrenzung auf die letzten 60 auf.

### Pläne (Sparpläne, Umschichtungen)
Ein Plan erzeugt automatisch Buchungen zum Fälligkeitstag, z. B. „monatlich 100 € in Fonds X am 1.“. Du wählst Art (Kauf, Verkauf, Umschichtung), Menge (Betrag, Stück oder Prozent), einmalig oder wiederkehrend und den Kurs (z. B. Schlusskurs desselben Tages). Automatisch erzeugte Buchungen stehen in der Übersicht unter **Zu bestätigende Buchungen**, bis du sie prüfst.

## 9. Reiter Import und Einstellungen

### Reiter Import
| Abschnitt | Schaltfläche | Zweck |
|---|---|---|
| **Kontoauszug importieren** | **Kontoauszug hochladen (PDF oder CSV)** | Der Hauptweg für Umsätze. Ablauf: [Kontoauszug importieren](#kontoauszug-importieren). |
| | **Importprotokoll** | Jeder Import mit Zeit, **Datei(en)**, neuen Umsätzen, Dubletten und von dir gelöschten. **Rückgängig …** entfernt genau die Umsätze eines Imports (erst Vorschau, dann Bestätigung). Die Spalte „Datei(en)“ nennt die Quelldateien; **Details** zeigt je Datei Format (CSV, PDF mit erkanntem Layout), Zeitraum und Anzahl. Importe aus früheren Versionen zeigen „unbekannt“. |
| **Kurse** | **Kurse jetzt abrufen** | Holt Kurse sofort. Sonst läuft der Abruf alle 3 Stunden von selbst. Beides geht nur, wenn die **Online-Kursabfrage** (Reiter Einstellungen) eingeschaltet ist (bei neuen Installationen zunächst aus; ausgeschaltet geht nichts ins Internet). Eine zweite Quelle (Alpha Vantage) richtest du in den [Optionen](#10-optionen-der-integration) ein. |
| | **Kurse aus CSV-Datei …** | Kurshistorie aus einer CSV-Datei laden; du wählst die Position, siehst eine Vorschau und ordnest Datum- und Kursspalte zu. |
| **Import** | **Probelauf / Importieren** | Für Fortgeschrittene: liest eine Importdatei `finanzcheck_import/import_plan.json` im HA-Konfigurationsordner. Für den Alltag nicht nötig. |

### Reiter Einstellungen
| Abschnitt | Schaltfläche | Zweck |
|---|---|---|
| **Regeln** | **Neue Regel** | Legt eine Regel von Hand an: „WENN der Text des Umsatzes … enthält (mehrere Begriffe mit `\|` für ODER), DANN ordne ihn dieser Kategorie oder diesem Fixposten zu“, gilt für Ausgaben, Einnahmen oder alle. Speichern ändert **keine vorhandenen Umsätze**. |
| | **Hoch / Runter** (je Regel) | Ändert die **Reihenfolge**: Die Regeln sind nummeriert, **die erste passende Regel gilt**. Steht eine allgemeine Regel („markt“) vor einer genaueren („edeka markt“), schiebst du die genauere nach oben. Danach folgen deine Fixposten, dann die Standardregeln. Gilt auch für Dienst `move_rule`. Die Reihenfolge wirkt auf neue Importe und auf „Regeln neu anwenden“. |
| | **Bearbeiten / Löschen** (je Regel) | Regel ändern oder entfernen. Deine Regeln haben Vorrang vor den Standardregeln. |
| | **Regeln neu anwenden** | Zuerst wählst du den **Zeitraum** (Vorlagen wie Heute, Aktueller Monat, Letztes Jahr, Alle Umsätze, oder **Benutzerdefiniert** mit zwei Kalendern und „Übernehmen“), dann **Ausführen**. Es folgt eine **Vorschau** mit aktueller und neuer Zuordnung je Umsatz und Häkchen (anfangs alle gewählt); **Ausgewählte ändern** wendet nur die gewählten an. Von Hand gesetzte Umsätze werden nie geändert. |
| | Haken **Standardregeln für deutsche Händler verwenden** | Schaltet die mitgelieferten Zuordnungsregeln (REWE, Aldi, …) ein oder aus. Ausschalten, wenn du nicht in Deutschland bist oder nur eigene Regeln willst. |
| **CSV-Profile** | **Umbenennen** / **Löschen** | Zeigt die gemerkten CSV-Zuordnungen (Name, Spalten, zuletzt genutzt; höchstens 10). Der Name ist anfangs der Dateiname und frei änderbar. **Löschen** vergisst eine Zuordnung, die nicht mehr stimmt; die nächste Datei mit diesen Spalten wird wieder automatisch erkannt. |
| **Online-Kursabfrage** | Haken **Online-Kursabfrage verwenden** | Schaltet jeden Internetabruf von Kursen ein oder aus. |
| **Einrichtung** | **Geführte Einrichtung** | Startet den Assistenten erneut (legt nur Neues an). |
| | **Starterpaket (Kategorien) anlegen** | Ergänzt fehlende Standardkategorien. |
| | **Demo-Daten laden / entfernen** | Nur bei leerer Installation möglich. |
| | **Checkliste „Erste Schritte“ einblenden** | Holt die ausgeblendete Checkliste zurück. |
| **Daten exportieren** | **Alle Daten exportieren (ZIP)** | Lädt alle Daten als ZIP herunter: `finanzcheck.json` (alles) und je Tabelle eine CSV-Datei (Semikolon, UTF-8). Nicht verschlüsselt, sicher aufbewahren. Dasselbe in Automationen: Dienst `export_data` (schreibt nach `finanzcheck_export/` im HA-Konfigurationsordner). |
| | **Aus Export wiederherstellen …** | Erst Vorschau, dann Bestätigung; ersetzt alle Daten, der jetzige Stand wird vorher gesichert. Siehe [Datenformat](DATENFORMAT.md). |
| **Ansicht in Home Assistant** | **Dashboard-Vorlage anzeigen** | Fertige Dashboard-Konfiguration zum Kopieren. Siehe [Dashboard](DASHBOARD.md). |
| | **Grafana einrichten** | Anleitung für Grafana. Siehe [Grafana](GRAFANA.md). |
| **Wartung** | **Umbuchungen auf Konten verbuchen …** | Umbuchungen (z. B. Girokonto → Tagesgeld) ändern die Kontostände. Der Probelauf zeigt, was verbucht würde; „enthalten“ heißt, der Betrag steckt schon im eingetragenen Stand. |
| | **Statistik neu aufbauen** | Schreibt die Langzeitstatistik neu. Läuft sonst automatisch kurz nach jeder Änderung. |

In allen Fenstern stehen die Knöpfe unten rechts in einer Zeile: die Aktion, ganz rechts „Abbrechen“ bzw. „Schließen“.

## 10. Optionen der Integration

Einstellungen → Geräte & Dienste → **FinanzCheck** → **Konfigurieren**:

- **Freigegebene Benutzer:** Administratoren haben immer Zugriff. Hier wählst du zusätzlich normale Benutzer aus, die das Panel, die Dienste und den Upload nutzen dürfen (z. B. Ehepartner). Wer nicht ausgewählt ist, sieht nichts.
- **Alpha-Vantage-API-Schlüssel (optional):** zweite Kursquelle für den Fall, dass Yahoo keinen Kurs liefert. Kostenloser Schlüssel von alphavantage.co (25 Abrufe pro Tag).

## 11. Typische Abläufe

### Kontoauszug importieren
1. Reiter **Import** → **Kontoauszug hochladen (PDF oder CSV)** und eine oder mehrere Dateien wählen (entweder nur PDF oder nur CSV).
2. **PDF (nur bekannte Layouts: VR-Banken, Sparkasse mit getrennten Spalten Soll/Haben):** PDF-Auszüge sind von Bank zu Bank und sogar zwischen Filialen derselben Bank verschieden aufgebaut; es lässt sich nicht zusichern, dass dein PDF gelesen wird. **Dein PDF wird nicht gelesen?** Schick uns ein anonymisiertes Muster als Issue (alle Namen, IBANs, Kontonummern, Beträge und Verwendungszwecke ersetzt, Aufbau und Spalten unverändert, nie ein echter Auszug); dann bauen wir den Leser für eine kommende Version. Wird es nicht erkannt, nutze die CSV (Export im Online-Banking) oder wandle das PDF mit einem Konverter in CSV um. FinanzCheck prüft streng, ob die Salden aufgehen und die Auszüge lückenlos anschließen. Bei Abweichung wird **nichts** gespeichert und der Grund angezeigt.
3. **CSV (jede Bank):** Es öffnet sich **CSV-Import: Spalten zuordnen**. Prüfe die erste Zeilen-Vorschau und die automatisch erkannte Zuordnung (Datum, Betrag, Gegenseite, Verwendungszweck …). Korrigiere falsche Spalten, stelle ggf. **Datumsformat** und **Vorzeichen umkehren** ein, klicke **Neu prüfen** und dann **Importdatei erstellen + Probelauf**. Darunter listet **Erkannte Umsätze** alle Umsätze der Datei (bis 300) mit Datum, Betrag und Text, bevor etwas geschrieben wird. Die Zuordnung wird für künftige Dateien gleicher Spaltenköpfe gemerkt (verwalten unter Einstellungen → **CSV-Profile**). Sparkasse (CSV-CAMT, CSV-MT940) und VR-Banken werden meist ohne Eingriff erkannt. Zeilen, die als „vorgemerkt“ (noch nicht gebucht) gekennzeichnet sind, werden nicht importiert; die Meldung nennt die Anzahl, beim nächsten Export sind sie gebucht dabei. Fehlt die IBAN der Gegenseite, aber es gibt Kontonummer und BLZ, wird die IBAN daraus gebildet (nur für den Abgleich mit eigenen Konten).
4. Der **Probelauf** zeigt, wie viele Umsätze neu sind. Doppelte erkennt FinanzCheck selbst, auch wenn derselbe Umsatz aus einer anderen Exportvariante stammt (andere Schreibweise, Referenz nur in einer Datei, Gegenseite im Verwendungszweck). Ähnliche, aber nicht sichere Fälle (gleicher Betrag, Datum höchstens 3 Tage versetzt, ähnlicher Text) werden **importiert** und im Probelauf und im Importprotokoll als **mögliche Dubletten** aufgelistet; ist einer doppelt, löschst du ihn unter „Umsätze“ (oder machst den ganzen Import rückgängig). Erst **Jetzt importieren** speichert.
5. Danach im Reiter Umsätze mit Filter **Offen** die nicht zugeordneten Umsätze durchgehen: Kategorie wählen oder über **Regel** eine dauerhafte Zuordnung anlegen (für vorhandene Umsätze danach Einstellungen → **Regeln neu anwenden**).

### Neuen festen Posten anlegen (z. B. Streaming-Abo)
Posten → **+ Neuer Posten** → Name, Kategorie, Betrag, Rhythmus, Fälligkeitstag → Speichern. Er erscheint sofort im Plan ab dem gewählten Monat.

### Preiserhöhung bei einem Vertrag
Posten → am Posten **Betrag ändern** → neuen Betrag und Monat, ab dem er gilt.

### Ist im Monat prüfen
Monat → Monat wählen → Zeilen mit Abweichung ansehen → bei Bedarf Ist eintragen oder im Reiter Umsätze den passenden Umsatz dem Posten zuordnen (Umsatz → **Bearbeiten** → Fixposten).

### Kontostände aktuell halten
Konten → am Konto **Neuer Stand**. Einmal im Monat genügt.

### Depot mit Anfangsbestand anlegen
Depot → **+ Neues Depot**; **+ Neue Position** (mit ISIN); **+ Neue Buchung** als Kauf mit Stückzahl und Kurs des Stichtags. Für die Gewinnrechnung ab heute nimm den heutigen Kurs als Einstand; ein früheres Ergebnis trägst du bei der Position als **historischen Gewinn/Verlust** ein. **Aktueller Wert:** Im Assistenten (Schritt Positionen) und bei **+ Neue Position** kannst du den **aktuellen Kurs pro Stück** eintragen, im Assistenten alternativ den **aktuellen Gesamtwert** der Position (wird durch die Stückzahl geteilt) mit Datum. Ohne Eingabe gilt der Einstandskurs als aktueller Kurs; mit ISIN holt FinanzCheck den Kurs automatisch, sonst ergänzt du ihn jederzeit mit **Kurs setzen** (dort geht ebenfalls Kurs pro Stück oder Gesamtwert).

### Sparplan einrichten
Depot → **+ Neuer Plan** → Art *Kauf*, Position, Betrag, wiederkehrend, Tag im Monat.

## 12. Häufige Fragen und Probleme

**Das Panel zeigt noch die alte Oberfläche oder bleibt leer.** Strg+F5 drücken; danach Home Assistant neu starten, falls es nach einem Update nicht hilft.

**Ich sehe FinanzCheck nicht in der Seitenleiste.** Du bist kein Administrator und nicht unter *Konfigurieren → Freigegebene Benutzer* ausgewählt.

**Mein PDF-Auszug wird abgelehnt.** Die Prüfung ist absichtlich streng (Salden, Anschluss an den vorigen Auszug). Die Meldung nennt den Grund. Fehlt ein Auszug dazwischen, lade zuerst den fehlenden hoch. PDF wird nur für bekannte Layouts gelesen (VR-Banken, Sparkasse mit Spalten Soll/Haben); sonst die CSV aus dem Online-Banking nutzen oder das PDF mit einem Konverter in CSV umwandeln.

**Beim CSV-Import wird eine Spalte falsch erkannt.** Im Dialog die richtige Spalte wählen und **Neu prüfen**. Stehen Ausgaben positiv in der Datei, **Vorzeichen umkehren** anhaken.

**Ein Fonds hat keinen Kurs.** In der Übersicht unter *Ohne Kurs* sichtbar. Im Reiter Depot an der Position **Kurs** (von Hand) oder **Kurse (CSV)** nutzen, oder die ISIN eintragen.

**Die Werte in Grafana oder auf dem Dashboard stimmen nicht.** Unter *Einstellungen* → **Statistik neu aufbauen**. Mit aktiven Demo-Daten wird keine Statistik geschrieben.

**Ich habe etwas falsch gelöscht oder geändert.** Bank-Umsätze lassen sich durch erneutes Hochladen wiederherstellen. Für alles andere hilft nur die Datensicherung. Der Datenexport (*Einstellungen* → *Alle Daten exportieren*) ist **keine** Sicherung zum Zurückspielen, sondern eine lesbare Kopie deiner Daten (z. B. für Excel oder zum Wechsel des Programms). **Lege vor größeren Änderungen eine Kopie von `/config/.storage/finanzcheck.data` an.**

**Wo liegen meine Daten?** Nur lokal in `/config/.storage/finanzcheck.data`. Nichts wird an einen Server gesendet, außer den Kursabrufen (ISIN/Symbol an Yahoo, OpenFIGI bzw. Alpha Vantage). Die Daten sind nicht verschlüsselt; Einzelheiten, Grenzen und Empfehlungen: [Datenschutz](DATENSCHUTZ.md).
