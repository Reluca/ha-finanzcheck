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
| **Demo-Daten laden** | Erfundene Beispieldaten zum Ausprobieren für das laufende Jahr (Januar bis heute): zwei Konten mit Umsätzen und Umbuchungen, ein Darlehen, Posten mit Hinweisen und Teilzahlung, Budgets, Depot mit Sparplan, Watchlist und Kursalarm. Oben erscheint ein Banner mit **Demo-Daten entfernen**; das löscht nur die Demo-Einträge. Solange Demo aktiv ist, schreibt FinanzCheck keine Langzeitstatistik. |
| **Selbst anfangen** | Blendet die Karte aus; du legst alles selbst an. |

![Willkommenskarte](images/welcome.png)

![Geführte Einrichtung](images/wizard.png)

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
| **+ Neue Kategorie** | Neue Gruppe anlegen: Name, Richtung (Ausgabe/Einnahme/Sparen/Vorsorge), optional Symbol: **Symbol wählen …** öffnet eine Auswahl mit Suche (z. B. „Haus“) und Raster; der Name (z. B. `mdi:home`) lässt sich auch von Hand eintragen. Der Haken „gelten ab Fälligkeit automatisch als Ist“ ist für Gehalt, Rente und Daueraufträge gedacht. |
| **Archivierte zeigen** | Blendet archivierte Posten und Kategorien ein. |
| **Kategorie bearbeiten** (an jeder Kategorie) | Name, Symbol, automatisches Ist, archivieren. **Löschen** entfernt eine Kategorie, die nirgends mehr gebraucht wird; hängen noch Umsätze, Posten, Regeln oder ein Budget daran, nennt FinanzCheck die Zahlen und löscht nichts. **Zusammenführen …** überträgt Umsätze, Posten, Regeln und Budget in eine andere Kategorie (erst Vorschau, dann Bestätigung) und löscht die alte. |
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

**Neuer Posten und frühere Umsätze:** Nach dem Speichern eines neuen Postens (auch aus „Erkennen & Hinweise“) fragt FinanzCheck **Frühere Umsätze zuordnen?**, wenn bereits importierte Umsätze zum Posten passen. Die Liste zeigt Datum, Gegenseite und Betrag; **Zuordnen** übernimmt sie, **Schließen** lässt alles unverändert. Von Hand gesetzte Umsätze werden nicht angefasst. Das Vorzeichen muss zur Richtung passen: Ein Posten „Ausgabe“ nimmt keine Einnahmen auf.

![Posten](images/items.png)

![Symbol wählen](images/icon-picker.png)

![Kategorie bearbeiten](images/category-edit.png)

![Kategorie zusammenführen](images/category-merge.png)

![Frühere Umsätze zuordnen](images/assign-items.png)

## 5. Reiter Monat (Plan und Ist)

Die Monatsansicht vergleicht je Posten Plan und Ist.

- Mit **◀ Vormonat**, **Aktueller Monat**, **Nächster Monat ▶** oder dem Monatsfeld wechselst du den Monat.
- Oben fasst eine Tabelle Plan und Ist je Richtung zusammen.
- In der Postenliste gibt es pro Zeile ein **Ist-Feld**: Betrag eintippen, **Enter** oder **Tab** zum Speichern. **Leer speichern** löscht deinen eigenen Wert.
- Die Marke neben dem Wert zeigt die Herkunft: **Bank** (aus einem zugeordneten Umsatz), **automatisch** (ab Fälligkeit). **Dein eigener Wert hat immer Vorrang.**

![Monat mit Teilzahlung](images/month.png)

## 6. Reiter Umsätze (Kontobewegungen)

Hier landen alle einzelnen Kontobewegungen, aus Kontoauszügen oder von Hand.

![Umsätze](images/bookings.png)

### Oben: Monat, Filter, Kennzahlen
- **Monat** wechseln wie im Reiter Monat.
- **Anzeige:** *Alle*, *Offen (ohne Zuordnung)*, *Laufende Ausgaben*, *Fixposten*, *Umbuchungen*, *Einnahmen*, *Manuell erfasst*.
- Kacheln in drei Gruppen: **Einnahmen** (feste Einnahmen wie Gehalt oder Rente, sonstige, gesamt), **Ausgaben** (laufende, Fixposten, gesamt) und **Saldo** (Einnahmen minus Ausgaben, Umbuchungen auf eigene Konten getrennt, „Saldo nach Umbuchungen“ als Veränderung des Kontos) sowie **Offen** (noch ohne Zuordnung). Darunter zeigt „Einnahmen nach Quelle“, woher die Einnahmen kommen.

### Ausgabe oder Einnahme von Hand erfassen
Beschreibung, Betrag (immer positiv), Datum, Kategorie, optional einen **Fixposten** (z. B. Gehalt: Art und Kategorie stellen sich passend ein, der Umsatz zählt dann als feste Einnahme bzw. Fixposten) und Ausgabe/Einnahme wählen, **Hinzufügen**. Gut für Barzahlungen. Gibt es noch keinen passenden Fixposten, legst du ihn zuerst im Reiter Posten an.

### Die Umsatztabelle
- Ein Klick auf einen **Spaltenkopf** sortiert; nochmal klicken kehrt um.
- In der Spalte **Kategorie / Posten** wählst du direkt die Kategorie per Auswahlliste („+ Neue Kategorie …“ legt sie sofort an). Zeilen mit einem **Fixposten** zeigen diesen Namen.
- **Regelvorschlag:** Änderst du die Kategorie oder den Fixposten eines Umsatzes von Hand (Auswahlfeld in der Liste oder „Bearbeiten“) und gibt es weitere Umsätze derselben Gegenseite, fragt FinanzCheck, ob eine **Regel für ähnliche Umsätze** angelegt werden soll. Das Fenster nennt, wie viele Umsätze es sind und wie viele davon anders zugeordnet würden (von Hand gesetzte nie), und zeigt bis zu drei Beispiele. „Regel anlegen“ öffnet das Regelformular mit dem Vorschlag (änderbar); nach dem Speichern öffnet sich „Regeln neu anwenden“ mit Zeitraum und Vorschau. Es wird nichts geändert, bevor du das bestätigst. Kein Vorschlag, wenn es keine weiteren Umsätze der Gegenseite gibt oder die gleiche Regel schon besteht.
- Die **Herkunft**-Marken: *Bank*, *manuell*, *offen*, *Umbuchung* und, wenn eine Regel zugeordnet hat, *Regel: <Suchtext>* (deine Regel), *Standard: <Kategorie>* (eingebaute Standardregel) oder *von Hand* (von dir gesetzt, wird nie überschrieben).

| Schaltfläche in der Zeile | Zweck |
|---|---|
| **Regel** | Aus diesem Umsatz eine **Regel** machen: „Wenn der Text … enthält, dann Kategorie/Posten …“. Das Formular erklärt als Wenn-dann-Text, was passiert. Die Regel gilt für künftige Importe sofort; **vorhandene Umsätze ändert sie nicht**, dafür gibt es „Regeln neu anwenden“ (Reiter Einstellungen). |
| **Aufteilen** | Den Umsatz auf **mehrere Kategorien** verteilen (siehe unten). Nicht bei Umsätzen mit Fixposten und nicht bei Umbuchungen. |
| **Bearbeiten** | Kategorie, Fixposten, Notiz ändern. Bei **manuellen** Umsätzen auch Betrag, Datum, Beschreibung. **Bank-Umsätze bleiben unverändert** (nur Zuordnung und Notiz). Hier kannst du auch eine **Umbuchung auf ein eigenes Konto** markieren. |
| **Löschen** | Umsatz entfernen. Ein Bank-Umsatz kommt beim erneuten Einlesen derselben Datei wieder. |

#### Einen Umsatz aufteilen
Ein Einkauf mit Lebensmitteln und Drogerie lässt sich auf mehrere Kategorien verteilen: **Aufteilen** in der Zeile öffnet den Dialog „Umsatz aufteilen“. Je Zeile wählst du Kategorie, Betrag (ohne Vorzeichen) und optional eine Notiz; **Rest** übernimmt den noch offenen Betrag in diese Zeile, **Gleichmäßig verteilen** teilt den Betrag gleich auf (Restcents gehen der Reihe nach an die ersten Zeilen), **+ Zeile hinzufügen** und ✕ ändern die Zahl der Zeilen (2 bis 20). Die Anzeige **Rest** muss 0 sein, erst dann ist **Speichern** möglich. Ein Rabatt oder Pfand lässt sich mit Minus eintragen. In der Liste steht danach *aufgeteilt (n)* statt der Kategorie (die Teile erscheinen beim Daraufzeigen); Monatsübersicht, Kategorie-Summen und Monatskarte zählen je Teil, die Gesamtsummen bleiben gleich. Aufgeteilte Umsätze werden von Regeln und „Regeln neu anwenden“ nie geändert; ihr Betrag ist nicht änderbar. **Aufteilung aufheben** (im selben Dialog, Knopf „Aufteilung“ in der Zeile) macht es rückgängig, der Umsatz wird dann wie ein neuer zugeordnet.

![Umsatz aufteilen](images/split.png)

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

![Konten](images/accounts.png)

## 8. Reiter Depot

Drei Ebenen: **Depot** (z. B. bei einer Bank) → **Position** (Fonds, ETF, Aktie) → **Buchung** (Kauf, Verkauf, Umschichtung).

![Depot](images/depot.png)

![Verlauf einer Position](images/position-history.png)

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
| **Verlauf** | Öffnet den **Verlauf** der Position: alle Buchungen und Ausschüttungen in zeitlicher Reihenfolge mit Geldfluss, Bestand danach und „Netto eingesetzt“, darüber die Kennzahlen: **eingesetzt** (Käufe inkl. Gebühren), **Erlöse** aus Verkäufen, **Ausschüttungen** (netto), aktueller **Wert**, **Kursgewinn** (Wert + Erlöse − Eingesetzt), **Wertentwicklung** (inkl. Ausschüttungen) und **Rendite** auf das Eingesetzte. Hier erfasst du auch **Ausschüttungen** (Dividenden; Nettobetrag, Steuern nur zur Information) und löschst sie wieder. Eine Ausschüttung ändert weder Bestand noch Einstand noch „G/V gesamt“, zählt aber im Verlauf. Der Verlauf rechnet über alle erfassten Buchungen, „G/V gesamt“ im Depot ab dem Stichtag der Gewinnrechnung. Dienste `get_position_history`, `add_distribution`, `delete_distribution`. |
| **Bearbeiten** | Name, ISIN, Depot, Unterdepot, Gruppe, historischer Gewinn/Verlust, Kurssymbol, archivieren. |

Bei **+ Neue Position** kannst du optional gleich den vorhandenen **Bestand** (Stück), den **Kaufkurs** und das **Kaufdatum** angeben; FinanzCheck legt dann die erste Kaufbuchung an (Bestand ohne Kaufkurs wird abgelehnt). Ohne diese Felder legst du die Menge später über **Buchung** an.

### Buchungen
Käufe, Verkäufe, Umschichtungen mit Datum, Stück, Kurs, Gebühr, Steuer. **Wichtig:** Das ist nur ein Eintrag in FinanzCheck, **es wird nichts bei der Bank ausgelöst**. **Korrigieren** und **Löschen** pro Zeile; **Alle Buchungen zeigen** hebt die Begrenzung auf die letzten 60 auf.

### Pläne (Sparpläne, Umschichtungen)
Ein Plan erzeugt automatisch Buchungen zum Fälligkeitstag, z. B. „monatlich 100 € in Fonds X am 1.“. Du wählst Art (Kauf, Verkauf, Umschichtung), Menge (Betrag, Stück oder Prozent), einmalig oder wiederkehrend und den Kurs (z. B. Schlusskurs desselben Tages). Automatisch erzeugte Buchungen stehen in der Übersicht unter **Zu bestätigende Buchungen**, bis du sie prüfst.

## 9. Reiter Import und Einstellungen

![Reiter Import](images/import.png)

### Reiter Import
| Abschnitt | Schaltfläche | Zweck |
|---|---|---|
| **Kontoauszug importieren** | **Kontoauszug hochladen (PDF, CSV, CAMT.053 oder MT940)** | Der Hauptweg für Umsätze. Ablauf: [Kontoauszug importieren](#kontoauszug-importieren). |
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
| | **Vorschläge aus Zuordnungen** | Zählt lokal (ohne KI, ohne Internet), wie oft du dieselbe Gegenseite gleich zugeordnet hast. Ab der **Schwelle** (Standard 3 gleiche Zuordnungen, davon mindestens 80 % aller Zuordnungen dieser Gegenseite) und wenn es noch **offene** Umsätze dieser Gegenseite gibt, erscheint ein Vorschlag mit Zahl der bisherigen Treffer und offenen Umsätzen. Es wird nie etwas automatisch angewendet: **Regel anlegen** öffnet das normale Regelformular, danach prüfst du in **Regeln neu anwenden** mit Vorschau, was sich ändert. Die Schwelle (2 bis 10, oder **Aus**) stellst du im selben Dialog ein; Dienste `suggest_categories`, `set_learn_threshold`. Als offen gilt auch ein Umsatz, der nur automatisch in „Sonstige Ausgaben/Einnahmen“ gelandet ist (Regel „keine Regel“), ohne dass du ihn von Hand zugeordnet hast; er zählt nicht als Zuordnung. Umbuchungen, aufgeteilte und von Hand gesperrte Umsätze zählen nicht. |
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

![Vorschläge aus Zuordnungen](images/learn.png)

![Einstellungen](images/settings.png)

In allen Fenstern stehen die Knöpfe unten rechts in einer Zeile: die Aktion, ganz rechts „Abbrechen“ bzw. „Schließen“.

## 10. Optionen der Integration

Einstellungen → Geräte & Dienste → **FinanzCheck** → **Konfigurieren**:

- **Freigegebene Benutzer:** Administratoren haben immer Zugriff. Hier wählst du zusätzlich normale Benutzer aus, die das Panel, die Dienste und den Upload nutzen dürfen (z. B. Ehepartner). Wer nicht ausgewählt ist, sieht nichts.
- **Alpha-Vantage-API-Schlüssel (optional):** zweite Kursquelle für den Fall, dass Yahoo keinen Kurs liefert. Kostenloser Schlüssel von alphavantage.co (25 Abrufe pro Tag).

## 11. Typische Abläufe

### Umsätze je Konto ansehen
Im Reiter Umsätze wählst du neben dem Monat das **Konto**: **Alle Konten**, ein einzelnes Konto oder **ohne Konto**. Liste, Einnahmen/Ausgaben, Saldo und Kategorien des Monats gelten dann nur für diese Auswahl. Bei „Alle Konten“ zeigt die Tabelle eine Spalte **Konto**. Vorbelegt ist das **Standardkonto für Umsätze** (Reiter Einstellungen, Bereich Regeln); ist keines gewählt, „Alle Konten“. Die Auswahl im Reiter gilt für die Sitzung und ändert die Einstellung nicht. Nur der Reiter Umsätze wird gefiltert; Monat, Übersicht, Budgets, Jahresanalyse, Sensoren und Statistik rechnen über alle Konten.
**Konto zuordnen …** ordnet vorhandene Umsätze nachträglich zu: alle ohne Konto, die angezeigten oder alle eines Imports. Einzeln geht es im Dialog **Bearbeiten** („Konto des Umsatzes“). Beträge und Kontostände ändern sich dabei nie. Konten legst du im Reiter Konten an; ein Konto mit Umsätzen lässt sich archivieren.

### Kontoauszug importieren
1. Reiter **Import** → **Kontoauszug hochladen (PDF, CSV, CAMT.053 oder MT940)** und eine oder mehrere Dateien wählen (jeweils nur ein Format je Upload).
2. **PDF (nur bekannte Layouts: VR-Banken, Sparkasse mit getrennten Spalten Soll/Haben):** PDF-Auszüge sind von Bank zu Bank und sogar zwischen Filialen derselben Bank verschieden aufgebaut; es lässt sich nicht zusichern, dass dein PDF gelesen wird. **Dein PDF wird nicht gelesen?** Schick uns ein anonymisiertes Muster als Issue (alle Namen, IBANs, Kontonummern, Beträge und Verwendungszwecke ersetzt, Aufbau und Spalten unverändert, nie ein echter Auszug); dann bauen wir den Leser für eine kommende Version. Wird es nicht erkannt, nutze die CSV (Export im Online-Banking) oder wandle das PDF mit einem Konverter in CSV um. FinanzCheck prüft streng, ob die Salden aufgehen und die Auszüge lückenlos anschließen. Bei Abweichung wird **nichts** gespeichert und der Grund angezeigt.
2a. **CAMT.053 (XML) und MT940 (Text, Endung .xml, .sta, .mt940, .940 oder .txt):** Das sind die standardisierten Formate vieler Banken (Online-Banking: „Export“ → „CAMT“ bzw. „MT940“). Sie enthalten Anfangs- und Endsaldo, daher gilt wie beim PDF die **strenge Saldenprüfung**: Geht ein Auszug auf den Cent nicht auf, wird nichts gespeichert und die Abweichung genannt. Fehlen die Salden, wird importiert und darauf hingewiesen. Vorgemerkte (noch nicht gebuchte) Umsätze werden übersprungen, Stornos mit umgekehrtem Vorzeichen übernommen. Es gibt keinen Zuordnungsdialog. Aus Sicherheitsgründen werden XML-Dateien mit Dokumenttyp-Deklaration abgelehnt, die Größe ist auf 10 MB begrenzt. Dubletten erkennt der Import wie bei den anderen Formaten.
3. **CSV (jede Bank):** Es öffnet sich **CSV-Import: Spalten zuordnen**. Prüfe die erste Zeilen-Vorschau und die automatisch erkannte Zuordnung (Datum, Betrag, Gegenseite, Verwendungszweck …). Korrigiere falsche Spalten, stelle ggf. **Datumsformat** und **Vorzeichen umkehren** ein, klicke **Neu prüfen** und dann **Importdatei erstellen + Probelauf**. Darunter listet **Erkannte Umsätze** alle Umsätze der Datei (bis 300) mit Datum, Betrag und Text, bevor etwas geschrieben wird. Die Zuordnung wird für künftige Dateien gleicher Spaltenköpfe gemerkt (verwalten unter Einstellungen → **CSV-Profile**). Sparkasse (CSV-CAMT, CSV-MT940) und VR-Banken werden meist ohne Eingriff erkannt. Zeilen, die als „vorgemerkt“ (noch nicht gebucht) gekennzeichnet sind, werden nicht importiert; die Meldung nennt die Anzahl, beim nächsten Export sind sie gebucht dabei. Fehlt die IBAN der Gegenseite, aber es gibt Kontonummer und BLZ, wird die IBAN daraus gebildet (nur für den Abgleich mit eigenen Konten).
4. Der **Probelauf** zeigt, wie viele Umsätze neu sind. Doppelte erkennt FinanzCheck selbst, auch wenn derselbe Umsatz aus einer anderen Exportvariante stammt (andere Schreibweise, Referenz nur in einer Datei, Gegenseite im Verwendungszweck). Ähnliche, aber nicht sichere Fälle (gleicher Betrag, Datum höchstens 3 Tage versetzt, ähnlicher Text) werden **importiert** und im Probelauf und im Importprotokoll als **mögliche Dubletten** aufgelistet; ist einer doppelt, löschst du ihn unter „Umsätze“ (oder machst den ganzen Import rückgängig). Erst **Jetzt importieren** speichert.
4a. **Nicht lesbare Dateien:** Lädst du mehrere Dateien zusammen hoch und eine davon ist kein Kontoauszug (zum Beispiel eine Mitteilung der Bank als PDF), wird sie **übersprungen** und im Prüffenster mit „kein bekanntes Kontoauszug-Layout“ gekennzeichnet; die lesbaren Dateien werden normal geprüft und importiert. Sind alle Dateien unlesbar, wird nichts importiert. Salden und Anschluss der lesbaren Auszüge werden weiterhin streng geprüft.

![Übersprungene Datei](images/import-skipped.png)

5a. **Konto der Umsätze (ab 0.18.0):** Im Probelauf steht je Datei das **Konto**. Bei CAMT.053 und MT940 erkennt FinanzCheck es über die eigene IBAN im Auszug (Kontonummer/IBAN muss am Konto stehen), sonst wählst du es je Datei aus der Liste, auch **+ Neues Konto anlegen …**. Ohne Konto bietet der Knopf nur **Ohne Konto importieren** an. **Erneut importieren:** Sind die Umsätze schon ohne Konto gespeichert, werden sie nicht doppelt angelegt, sondern bekommen das Konto; Kategorie, Notiz und Zuordnung bleiben. Das Konto ändert keinen Kontostand.
![Kontoauszug geprüft mit Konto der Umsätze](images/import-konto.png)

5b. **Import-Details und Erfolgsmeldung:** Im Prüffenster ist der Bereich **Import-Details** zugeklappt (neue Umsätze, Dubletten, Kategorien der neuen Umsätze; **Technische Angaben** nur bei Bedarf). Nach **Jetzt importieren** erscheint **Import erfolgreich** mit der Zahl der neuen Umsätze.

![Import erfolgreich](images/import-done.png)

5. Danach im Reiter Umsätze mit Filter **Offen** die nicht zugeordneten Umsätze durchgehen: Kategorie wählen oder über **Regel** eine dauerhafte Zuordnung anlegen (für vorhandene Umsätze danach Einstellungen → **Regeln neu anwenden**).

### Depot: Renditen, Jahresentwicklung, realisierte Gewinne
- **G/V-Spalten:** *G/V gesamt* = *G/V historisch* + *G/V realisiert* (verkaufte Stücke) + *G/V offen* (gehaltene Stücke zum letzten Kurs). Die Spalte **Erträge** zeigt erfasste Ausschüttungen (netto) zusätzlich; sie sind nicht in *G/V gesamt* enthalten.
- **Renditen:** Der Knopf **Renditen** zeigt je Position die **geldgewichtete Rendite** (interner Zinsfuß, XIRR, % pro Jahr; berücksichtigt, wann du Geld eingezahlt hast, inklusive Ausschüttungen) und die **zeitgewichtete Rendite** (TWR; bereinigt um Ein- und Auszahlungen, zeigt die Entwicklung des Kurses selbst, „p. a.“ erst ab einem Jahr) sowie die geldgewichtete Rendite aller Positionen zusammen. Fehlt ein Kurs, steht „–“ (nie 0). Sehr kurze Zeiträume ergeben rechnerisch hohe Werte, die nicht aussagekräftig sind. Im **Verlauf** der Position stehen dieselben Kennzahlen. Dienst `get_returns`.
- **Jahresentwicklung:** Der Knopf **Jahresentwicklung** zeigt je Jahr Einzahlungen (davon Sparplan), Erlöse, Ausschüttungen, Wert zum Jahresende und den **Wertzuwachs durch Kurse** (Wert Ende − Wert Anfang − Einzahlungen + Erlöse). So siehst du, wie viel des Wachstums aus deinem Geld (Sparplan, Zukäufe) und wie viel aus Kursen kommt. Dienst `get_depot_history`.

![Renditen](images/returns.png)

### Wiederkehrende Zahlungen, Hinweise und Budgets
- **Erkennen & Hinweise** (Reiter Posten): findet in deinen Umsätzen ohne Fixposten wiederkehrende Zahlungen (gleiche Gegenseite, Betrag ±7,5 %, regelmäßiger Abstand: monatlich und vierteljährlich ab 3, jährlich ab 2 Zahlungen, nicht beendet) und schlägt sie als Fixposten vor. **Als Posten anlegen** öffnet das Formular vorbelegt zum Prüfen; es wird nichts automatisch geändert. Gibt es für die Gegenseite schon einen aktiven Fixposten, erscheint kein Vorschlag mehr; nach dem Anlegen verschwindet der Eintrag aus der Liste, und FinanzCheck bietet an, frühere passende Umsätze zuzuordnen. Darüber stehen **Hinweise** zu bestehenden Fixposten: *Betrag geändert* (letzte Zahlung weicht um mehr als 5 % vom Plan ab) und *Zahlung ausgeblieben* (im Vormonat fällig, nichts gebucht, Frist plus 7 Tage verstrichen). Dienste `suggest_fixed_items`, `get_item_alerts`.
- **Budgets** (Reiter Posten): Monatsbudget je Ausgaben-Kategorie mit Ausgegeben, Verbleibend, Prozent und Ampel (*ab 80 % verbraucht*, *überschritten*) sowie einem Diagramm der letzten 12 Monate. Mit **Übertrag** wird nicht Verbrauchtes in den Folgemonat übernommen; eine Überschreitung wird nicht vom Folgemonat abgezogen. Der Monat folgt der Monatsauswahl. Dienste `set_budget`, `get_budgets`; Felder `budget`, `budget_carry`, `budget_from` an der Kategorie (keine Migration).

![Erkennen & Hinweise](images/recurring.png)

![Budgets](images/budgets.png)

### Vorlagen, Kündigungsfristen und unerwartete Zahlungen
- **Aus Vorlage …** (Reiter Posten) füllt das Formular „Neuer Posten“ mit Name und Rhythmus für typische Fixkosten vor (Versicherung, Strom, Wasser, Abwasser, Müll, Grundsteuer, Vereinsbeitrag, Kfz-Steuer und -Versicherung, Internet, Mobilfunk, Streaming). Betrag und Fälligkeit trägst du selbst ein; angelegt wird erst beim Speichern.
- Am Posten kannst du **Vertragsende** und **Kündigungsfrist in Tagen** eintragen. Unter **Erkennen & Hinweise** erscheint dann 30 Tage vor dem Fristende der Hinweis **Kündigungsfrist** (er bleibt nach Ablauf sichtbar, bis du das Vertragsende änderst).
- **Unerwartete Zahlung:** Es gibt eine Buchung zu einem Posten in einem Monat, in dem er laut Rhythmus nicht fällig ist (die letzten 45 Tage).
- **Benachrichtigung:** FinanzCheck verschickt nichts selbst. Der Sensor `item_alert_count` (und `budget_over_count`, `price_alert_count`) lässt sich in einer Home-Assistant-Automation nutzen, Beispiel in [API.md](API.md).

### Kalender, Prognose und Jahresanalyse
- **Kalender & Prognose** (Reiter Posten): Vorschau der kommenden Monate aus Fixposten, Rhythmus und bisherigem Verlauf der laufenden Ausgaben, mit Saldo je Monat. Es ist eine Rechnung aus deinen Daten, keine Vorhersage der Bank.
- **Jahresanalyse** (Reiter Umsätze): Monate mit Einnahmen, Ausgaben und Saldo, Fixkostenanteil, Hochrechnung und Kategorien; mit ◀/▶ das Jahr wechseln. **Steuerrelevante Umsätze als CSV** schreibt die Umsätze, die du am Umsatz als steuerlich relevant markiert hast.

![Kalender und Prognose](images/outlook.png)

![Jahresanalyse](images/year.png)

### Depot: Watchlist, Vergleichswert, Krypto, Fremdwährung
- **Watchlist:** **+ Zur Watchlist** legt einen beobachteten Wert ohne Bestand an (Name, ISIN oder Kurssymbol). Er steht im eigenen Abschnitt **Watchlist**, zählt nicht zum Depotwert und hat Kursziele (Kursalarm, Sensor `price_alert_count`). **In Bestand übernehmen** macht daraus eine normale Position, **Entfernen** archiviert sie.
- **Vergleichswert:** Im Dialog **Renditen** wählst du eine Position mit Kursen (z. B. einen Welt-ETF auf der Watchlist) und **Mit Depot vergleichen**: Kursentwicklung des Vergleichswerts seit dem ersten Kauf im Depot, pro Jahr, gegen die geldgewichtete Rendite (IZF) des Depots. Vereinfacht und keine Anlageberatung.
- **Krypto:** Anlageklasse „Krypto“ und als **Kurssymbol** das Yahoo-Symbol, z. B. `BTC-EUR`; eine ISIN ist nicht nötig. Stückzahlen dürfen bis zu 6 Nachkommastellen haben.
- **Fremdwährung:** An der Position **Währung der Kursquelle** (z. B. USD) eintragen. Der Kurs wird mit dem Tages-Wechselkurs von Yahoo (`USDEUR=X`) in die Heimatwährung umgerechnet und so gespeichert; die früheren Kurse behalten ihren damaligen Wechselkurs. Käufe, Verkäufe und von Hand eingetragene Kurse gibst du in der Heimatwährung ein. Gibt es keinen Wechselkurs, wird nichts gespeichert und der Abrufbericht sagt es.

### Depot: Aufteilung, Kursziele, Kostenmethoden
- **Aufteilung & Kursalarme** (Reiter Depot): Anteile des Depotwerts nach **Anlageklasse** (Feld an der Position, z. B. Aktie, ETF, Anleihe), nach Depot und nach Inhaber.
- **Kursziele:** An der Position untere und obere Grenze eintragen; liegt der letzte Kurs außerhalb, zeigt der Sensor `price_alert_count` die Zahl, im Panel ein Hinweis.
- **Positionsverlauf** zeigt zusätzlich den Vergleich der Verfahren **FIFO, LIFO, HIFO** und **Durchschnittskosten** (nur zur Information), den **internen Zinsfuß (IZF)** und die **zeitgewichtete Rendite (TWR)**. Beides sind Näherungen aus deinen Buchungen und bekannten Kursen, keine Steuerberechnung.

![Aufteilung und Kursalarme](images/allocation.png)

### Wöchentliche und 14-tägige Zahlungen, Teilzahlung, Zinsen
- **Rhythmus „wöchentlich / alle 14 / 28 Tage“** (Posten anlegen oder bearbeiten): Du gibst den **ersten Termin** an; der Betrag fällt bei **jedem Termin** an, im Monat also 2 bis 5 Mal. Plan, Kalender & Prognose und das Ist (Summe der Buchungen des Postens) rechnen damit. Der Fälligkeitstag des Postens gilt dann nicht, maßgeblich sind die Termine.
- **Teilzahlung** (Reiter Monat): Knopf **Teilzahlung** erfasst einen Teilbetrag; das Ist ist die Summe, daneben steht der **Rest**. **Rückgängig** nimmt die letzte Teilzahlung zurück. Ein vorher von Hand eingetragener Ist-Wert zählt als erste Teilzahlung; ein neuer von Hand gesetzter Wert ersetzt alle Teilzahlungen.
- **Zinsen auf Sparkonten:** Am Konto den **Zinssatz in % pro Jahr** eintragen. Zum Monatswechsel bucht FinanzCheck Zinsen auf den Stand des Vormonats (monatlich verzinst), danach die Sparrate; der Höchstsaldo gilt weiter. Bei Schulden werden keine Zinsen gebucht. Das ist eine Näherung, keine Bankberechnung; tatsächliche Gutschriften trägst du als neuen Stand ein.

### Konten: Schulden und Sparrate
Am Konto lassen sich **Schuld** (z. B. Darlehen; der Stand zählt negativ), **Sparrate** (monatlich), **Zinssatz** und **Höchstsaldo** eintragen. Die Sparrate wird je Monat einmal als Saldo fortgeschrieben, bis der Höchstsaldo erreicht ist. Das Vermögen zeigt **Vermögen** und **Schulden** getrennt.

### Passwortgeschützte Sicherung
Einstellungen → **Verschlüsselt exportieren (.fcbak)** (Passwort mindestens 8 Zeichen, zweimal eingeben) erzeugt eine `.fcbak`-Datei. Beim Wiederherstellen fragt FinanzCheck das Passwort ab. **Das Passwort wird nicht gespeichert; wer es vergisst, kommt nicht mehr an die Daten.** Notiere es getrennt von der Sicherung.

![Verschlüsselter Export](images/export-enc.png)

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
