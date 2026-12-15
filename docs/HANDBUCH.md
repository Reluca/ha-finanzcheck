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
| **Demo-Daten laden** | Erfundene Beispieldaten zum Ausprobieren für das Vorjahr und das laufende Jahr (bis heute): zwei Konten mit Umsätzen und Umbuchungen, ein Anlagekonto und ein Darlehen mit Kontoständen über 24 Monate, Posten in allen Zuständen (gebucht, teilweise, erwartet, überfällig, automatisch, ohne Umsätze, abgelaufenes und künftiges Vertragsende), eine Sammelabbuchung (die älteren sind schon aufgeteilt), Regeln mit „nur Gegenseite“, UND und Ausschluss sowie eine Regel, die nie greift, offene Umsätze über beide Jahre, das Steuerjahr (Zuordnungen, Anteil 50 %, Einzelmarkierung, Beleghinweis, Kandidat, Posten ohne Zahlung), Budgets in Rot, Gelb und Grün, ein Depot mit Aktien-, Anleihen-, Rohstoff- und Geldmarkt-Fonds (Gruppe mit Unterdepot, Wiederanlage, Verkauf), Watchlist und Kursalarm. Die Demo-Fonds tragen erfundene ISINs; FinanzCheck fragt sie nie online ab. Oben erscheint ein Banner mit **Demo-Daten entfernen**; das löscht nur die Demo-Einträge. Solange Demo aktiv ist, schreibt FinanzCheck keine Langzeitstatistik. |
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

![Reiter Übersicht](images/overview.png)

Rechts oben in jedem Reiter: **↻ Neu laden** liest alle Daten neu.

## 4. Reiter Posten (der Plan)

Hier legst du **Kategorien** und **feste Posten** an. Die Posten bilden den Plan für jeden Monat.

**Zweigeteilte Liste (ab 0.19.0):** Oben steht **Mit Zuordnung (n)**: Posten, denen in den letzten 12 Monaten mindestens ein Umsatz zugeordnet wurde, außerdem geplante Posten (Start im laufenden oder nächsten Monat) und Posten mit „Ist automatisch“ (am Posten oder an der Kategorie, z. B. Gehalt, Rente). Darunter steht eingeklappt **Noch ohne Umsätze (n)** mit allem Übrigen (Vorlagen, Altlasten, leere Kategorien); Pfeil anklicken zum Auf- und Zuklappen, die Wahl bleibt bis zum Neuladen der Seite erhalten. Beide Abschnitte sind nach Kategorie gruppiert und haben dieselben Knöpfe. Die Zuordnung wird nicht gespeichert, sondern bei jedem Anzeigen aus den Umsätzen abgeleitet: Wird einem unteren Posten ein Umsatz zugeordnet (Import, Regel, von Hand), steht er nach dem nächsten Anzeigen oben; fällt die letzte Zuordnung weg oder ist sie älter als 12 Monate, steht er wieder unten. Das **Suchfeld** durchsucht Posten, Kategorie, „Wer“ und Vertragsnummer in beiden Abschnitten (Eingabe mit Enter bestätigen); gibt es Treffer unten, klappt der Abschnitt auf. **Archivierte zeigen** blendet archivierte Posten ein, sie folgen derselben Teilung.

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
- Oben fasst eine Tabelle Plan und Ist je Richtung zusammen und teilt das Ist auf: **Davon gebucht** (Bank, Eingabe, Teilzahlungen), **Davon automatisch**, **Noch erwartet** (Fälligkeitstag noch nicht vorbei) und **Überfällig** (Fälligkeitstag vorbei, keine Buchung); in vergangenen Monaten kommt **Nicht gebucht** dazu. Eine Legende zählt die Posten je Status.
- Die Spalte **Status** zeigt je Posten, wo er steht, immer mit **Symbol und Text** und einer Farbe (auch bei Farbenblindheit und im Ausdruck lesbar): **✓ Gebucht** (grün), **◐ Teilweise, Rest …** (gelb), **○ Erwartet** (grau, Plan kursiv), **! Überfällig seit n Tagen** (orange), **⟳ Automatisch** (blau, gilt ab Fälligkeit als Ist ohne Bankbuchung), **– Nicht gebucht** (grau, gestrichelt, nur in vergangenen Monaten). Posten ohne Fälligkeitstag und Rhythmen länger als ein Monat (vierteljährlich, jährlich) sind nie überfällig. Künftige Monate zeigen alles als erwartet.
- **Nur offene anzeigen** blendet gebuchte und automatische Posten aus (die Summen oben zählen weiter alle). Der Status ist nur eine Anzeige; das Ist selbst rechnet FinanzCheck unverändert.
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
- Die **Herkunft**-Marken: *Bank*, *manuell*, *offen*, *Umbuchung* und, wenn eine Regel zugeordnet hat, *Regel: <Suchtext>* (deine Regel), *Standard: <Kategorie>* (eingebaute Standardregel; sie greift nur an Wortgrenzen, „Umbuchung“ zählt nicht als „Buch“; Umbuchungen zwischen eigenen Konten bekommen „Private Überweisungen“) oder *von Hand* (von dir gesetzt, wird nie überschrieben). **Warum?** (ab 0.19.0) erklärt die Zuordnung mit den heutigen Regeln: bei einer Regel Nummer, Klartext und der **getroffene Text** (welcher Suchbegriff, in Gegenseite oder Verwendungszweck, ggf. der UND-Text), bei einem Fixposten der Grund (Vertragsnummer, Postenname oder Wörter des Namens mit passendem Betrag), bei Standardregel, Umbuchung und von Hand ebenfalls; **Zur Regel** springt zur hervorgehobenen Zeile der Regeltabelle, **Regel bearbeiten** öffnet sie. Weicht die gespeicherte Zuordnung von der heutigen Rechnung ab (z. B. Regeln geändert), steht ein Hinweis, „Regeln neu anwenden“ gleicht das an.

| Schaltfläche in der Zeile | Zweck |
|---|---|
| **Regel** | Aus diesem Umsatz eine **Regel** machen: „Wenn der Text … enthält, dann Kategorie/Posten …“. Das Formular erklärt als Wenn-dann-Text, was passiert. Die Regel gilt für künftige Importe sofort; **vorhandene Umsätze ändert sie nicht**, dafür gibt es „Regeln neu anwenden“ (Reiter Einstellungen). |
| **Aufteilen** | Den Umsatz auf **mehrere Kategorien** verteilen (siehe unten). Nicht bei Umsätzen mit Fixposten und nicht bei Umbuchungen. |
| **Bearbeiten** | Kategorie, Fixposten, Notiz ändern. Bei **manuellen** Umsätzen auch Betrag, Datum, Beschreibung. **Bank-Umsätze bleiben unverändert** (nur Zuordnung und Notiz). Hier kannst du auch eine **Umbuchung auf ein eigenes Konto** markieren. |
| **Löschen** | Umsatz entfernen. Ein Bank-Umsatz kommt beim erneuten Einlesen derselben Datei wieder. |

![Warum diese Zuordnung?](images/booking-why.png)

#### Einen Umsatz aufteilen
Ein Einkauf mit Lebensmitteln und Drogerie lässt sich auf mehrere Kategorien verteilen: **Aufteilen** in der Zeile öffnet den Dialog „Umsatz aufteilen“. Je Zeile wählst du Kategorie, Betrag (ohne Vorzeichen) und optional eine Notiz; **Rest** übernimmt den noch offenen Betrag in diese Zeile, **Gleichmäßig verteilen** teilt den Betrag gleich auf (Restcents gehen der Reihe nach an die ersten Zeilen), **+ Zeile hinzufügen** und ✕ ändern die Zahl der Zeilen (2 bis 20). Die Anzeige **Rest** muss 0 sein, erst dann ist **Speichern** möglich. Ein Rabatt oder Pfand lässt sich mit Minus eintragen. In der Liste steht danach *aufgeteilt (n)* statt der Kategorie (die Teile erscheinen beim Daraufzeigen); Monatsübersicht, Kategorie-Summen und Monatskarte zählen je Teil, die Gesamtsummen bleiben gleich. Aufgeteilte Umsätze werden von Regeln und „Regeln neu anwenden“ nie geändert; ihr Betrag ist nicht änderbar. **Aufteilung aufheben** (im selben Dialog, Knopf „Aufteilung“ in der Zeile) macht es rückgängig, der Umsatz wird dann wie ein neuer zugeordnet.

![Umsatz aufteilen](images/split.png)

#### Sammelabbuchungen und Vertragsnummer (ab 0.19.0)
Manche Versicherer buchen mehrere Verträge mit **einer** Abbuchung ab. Im Verwendungszweck steht dann je Vertrag ein Paar aus **Vertragsnummer, Zeitraum (MM/JJJJ) und Betrag**, zum Beispiel `1.2345678.90 12/2025 319,69 3.9876543.21 12/2025 1.438,01`. FinanzCheck erkennt dieses Muster und prüft, ob die Summe der Beträge **in ganzen Cent genau** den Umsatzbetrag ergibt.
- **Passt die Summe:** Die Zeile zeigt die Marke *Sammelabbuchung: n Verträge* und den Knopf **Sammelabbuchung aufteilen**. Er öffnet das Aufteilen-Fenster als **Vorschau** mit einem Teil je Vertrag (Betrag, Vertragsnummer, Zeitraum als Notiz). Erst **Speichern** teilt auf; **Aufteilung aufheben** macht es rückgängig (wie jede Aufteilung).
- **Zuordnung je Teil:** Gehört die Vertragsnummer zu einem Fixposten (Feld *Vertragsnummer* am Posten), bekommt der Teil diesen Posten und dessen Kategorie; sonst gilt die Kategorie des Umsatzes. Fehlt die Kategorie, wählst du sie im Fenster. Hatte der Umsatz schon einen Fixposten, wird er durch die Posten der Teile ersetzt (Hinweis im Fenster). Das Ist des Postens (Monat, Kalender, Hinweise) kommt dann aus dem Teil. Die **Steuerart** gilt je Teil über die Zuordnung des Postens bzw. der Kategorie des Teils (Reiter Steuerjahr).
- **Passt die Summe nicht** (oder weniger als zwei Paare): Die Zeile zeigt *Nicht aufgeteilt: Summe passt nicht* bzw. nichts; der Umsatz bleibt unverändert. Es wird nie geraten.
- **Vertragsnummer:** Wo FinanzCheck eine Vertragsnummer erkennt (Paare wie oben, Angaben wie „Vertragsnummer: …“, „Versicherungsnummer“, „Policennummer“ und die Vertragsnummer des zugeordneten Postens, wenn sie im Text steht), zeigt die Umsatzliste die Marke *Vertrag: …*, das Fenster „Warum?“ und „Umsatz bearbeiten“ nennen sie, und sie steht als Spalte **Vertragsnummer** in der Steuerjahr-Auswertung (Tabelle, CSV, PDF) und in der CSV-Tabelle `bookings` des Datenexports (`contract_numbers`). Die **Suche** über der Umsatzliste findet auch nach Vertragsnummern (mit oder ohne Punkte, ab 4 Zeichen). IBAN, EREF, MREF, CRED, BIC und Datumsangaben zählen nie als Vertragsnummer; Nummern haben mindestens 6 Ziffern.
- Erkannt wird bewusst nur dieses eine Muster (Nummer, Zeitraum, Betrag). Andere Anbieter-Formate bleiben unverändert und können später ergänzt werden.


#### Amazon-Bestellungen zuordnen (ab 0.21.0)
Auf dem Kontoauszug steht bei Amazon nur der Zahlungsdienst und eine Bestellnummer, nicht, **was** gekauft wurde. Mit den Bestelldaten bekommt jeder Amazon-Umsatz seine Artikel und damit die richtige Kategorie. Alles läuft **lokal**: FinanzCheck meldet sich nie bei Amazon an, braucht keine Cookies oder Browser-Erweiterung und sendet nichts ins Internet. Die Bestelldaten holst du selbst bei Amazon:
- **Datenexport (empfohlen):** Bei Amazon unter „Meine Daten anfordern“ die Daten zu deinen Bestellungen anfordern; die Bereitstellung dauert meist einige Tage. Gebraucht werden `Order History.csv` (Pflicht) und `Refund Details.csv` (optional, für Erstattungen). Sie enthalten Artikelnamen, Preise je Artikel und Warengruppen.
- **Seitentext (schnell):** Seite „Ihre Bestellungen“ öffnen (Zeitraum wählen), mit Strg+A alles markieren, Strg+C kopieren und im Panel **Text der Bestellseite einfügen …** wählen. Der Text enthält nur Artikelnamen und Gesamtbeträge je Bestellung, **keine Einzelpreise und keine Warengruppen**; eine automatische Aufteilung ist damit nicht möglich. Kommen später Daten aus dem Export, ersetzen sie den Seitentext, nie umgekehrt.

**Ablauf (Reiter Import, Abschnitt „Amazon-Bestellungen zuordnen“):** **Amazon-Datei(en) wählen …** (oder den Text einfügen) zeigt zuerst einen **Probelauf**: wie viele Bestellungen gelesen wurden, wie viele Umsätze zugeordnet werden (sicher, unsicher, ohne Bestellung), welche Kategorien sich ändern und für welche Artikel noch eine Regel fehlt. Erst **Jetzt zuordnen** schreibt.
- **Zuordnung:** Ein Umsatz mit Amazon als Gegenseite und einer Bestellnummer (`123-1234567-1234567`) im Buchungstext gehört zu dieser Bestellung. Bei einer Abbuchung wird zuerst die Lieferung mit gleichem Versanddatum gesucht, dann eine beliebige Teilmenge der Artikel, deren Summe zum Betrag passt; sonst wird der Betrag anteilig verteilt und der Umsatz als **unsicher** markiert. Erstattungen werden ebenso einer Teilmenge zugeordnet. Stornierte Artikel zählen nicht. Manuelle Umsätze bleiben unverändert.
- **Anzeige:** Der Umsatz trägt die Marke **Amazon: n Artikel**; die Artikelnamen stehen im Tooltip.
- **Kategorien über Artikelnamen:** Eine Regel mit **Suchen in: Amazon-Artikel** prüft die Artikelnamen der Bestellung. Wählst du bei einem Amazon-Umsatz **Regel**, schlägt FinanzCheck ein Wort aus dem Artikelnamen vor (nicht den Zahlungsdienst) und zeigt, wie viele Umsätze es träfe. Die Regel gilt für neue Zuordnungen sofort; vorhandene Umsätze ändert **Bestellungen neu zuordnen** bzw. **Regeln neu anwenden**.
- **Warengruppen zuordnen …:** Amazon ordnet jeden Artikel einer Warengruppe zu (Spalte „Department“). Der Dialog listet die Gruppen mit Anzahl der Artikel und der betroffenen Umsätze; je Gruppe wählst du eine Kategorie (vorbelegt ist ein Vorschlag aus deinen Kategorien). Mit der Maus über der Artikelanzahl siehst du die Artikel der Gruppe. Gruppen mit gespeicherter Kategorie und Gruppen ohne Umsatz sind ausgeblendet (**Zugeordnete Gruppen zeigen** blendet sie zum Ändern ein); „– keine –“ lässt eine Gruppe offen. **Speichern und neu zuordnen** zeigt den Probelauf. Eigene Artikelregeln gehen der Warengruppe vor, von dir gesetzte Kategorien bleiben.
- **Aufteilung:** Gehören die Artikel eines Umsatzes zu verschiedenen Kategorien und stehen Preise im Export, wird der Umsatz **automatisch aufgeteilt** (Regeltext „Amazon aufgeteilt“; die Summe stimmt in Cent). Von dir gesetzte oder gesperrte Aufteilungen bleiben.
- **Regeln vorschlagen …:** FinanzCheck zählt lokal (ohne KI), welche Wörter in Artikelnamen du mindestens 3-mal und zu mindestens 80 % gleich zugeordnet hast, und schlägt dafür Regeln vor, sofern es noch andere Umsätze mit diesem Wort gibt. Mit **Ausgewählte Regeln anlegen** entstehen Regeln mit „Suchen in: Amazon-Artikel“; danach folgt der Probelauf. Es kommen nur Vorschläge, wenn du schon einige Amazon-Umsätze von Hand zugeordnet hast.
- **Daten entfernen:** **Amazon-Daten entfernen** löscht die gespeicherten Bestellungen und hebt die Zuordnung und die automatischen Aufteilungen auf; von Hand gesetzte Kategorien bleiben.

**Grenzen:** Der Export ist nur mit einem deutschen Amazon-Konto geprüft; Amazon kann das Format ändern, fehlende Spalten werden gemeldet. „Misc.“ und „Not Available“ haben keine Warengruppe. Eine Warengruppe ist grob (z. B. „Tools & Home Improvement“); feiner trennen Artikelregeln. Gutscheine und Geschenkkarten können Beträge verschieben (dann „unsicher“).

Kontoauszug-Import, Regeln und Wartung findest du in den Reitern **Import** und **Einstellungen** (Abschnitt 9).

Regeln wirken auch auf **von Hand erfasste** Umsätze, solange du beim Erfassen keine Kategorie wählst (Regeltext = Beschreibung). Wählst du eine Kategorie, gilt der Umsatz als von Hand gesetzt.

![Sammelabbuchung](images/split-bundle.png)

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
- **+ Neues Depot**, **+ Neue Position**, **+ Neue Buchung**, **+ Neuer Plan**, **Wertpapierabrechnung importieren …** (siehe unten; dieselbe Funktion wie im Reiter Import)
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

### Wertpapierabrechnung (PDF) importieren (ab 0.19.0)
Mit **Wertpapierabrechnung importieren …** (Leiste oben; derselbe Ablauf wie **Wertpapierabrechnung (PDF) hochladen** im Reiter [Import](#reiter-import), seit 0.19.0) liest FinanzCheck die Abrechnungen einer Fondsgesellschaft und legt die Käufe, Wiederanlagen und Verkäufe als Buchungen an. Unterstützt wird **genau ein Layout** (Abrechnungen mit „UnionDepot“, „Unterdepot-Nr.“ und der Tabelle Buchungs-/Preisdatum, Umsatzart, Betrag, Ausgabeaufschlag, Preis, Anteile); andere Anbieter, Quartalsauszüge und Bestandsübersichten werden mit Grund gemeldet, nichts wird importiert. Das Lesen des PDFs braucht dasselbe Zusatzpaket wie der Kontoauszug-Import (wird beim ersten Mal nachinstalliert).

1. **Depot anlegen:** Das Depot muss mit seiner **Depotnummer** (die acht Ziffern hinter „UnionDepot“) angelegt sein, sonst wird für diese Abrechnung nichts importiert und der Probelauf nennt die Nummer. Die Unterdepot-Nummer besteht aus der Depotnummer und zwei Ziffern; diese zwei Ziffern sind das **Unterdepot** (UD) der Position.
2. **Hochladen:** Knopf wählen und eine oder mehrere PDF-Dateien aussuchen. Es entsteht ein **Probelauf** mit einer Zeile je Buchung (Datum, Status, Depot, Unterdepot, Position, Art, Stück, Kurs, Betrag, Gebühr, Steuer, Hinweis). Nichts wird gespeichert, bis du **Jetzt importieren** klickst; Schließen verwirft die hochgeladenen Dateien.
3. **Zuordnung:** Depot über die Depotnummer, Position über Unterdepot und ISIN. Gibt es noch keine Position mit dieser ISIN, wird sie angelegt (**Unbekannte Positionen anlegen: Ja**, im Probelauf als „neue Position“ gekennzeichnet); bei **Nein** werden diese Buchungen übersprungen.
4. **Umsatzarten:** *Anlage* wird ein **Kauf**, *Wiederanlage* ein **Kauf** mit der Notiz „Wiederanlage (Ertragsausschüttung)“ (wie bisher bei Ausschüttungen: kein Plan-Kauf; sie zählt in der Jahresentwicklung wie jeder Kauf), *Verkauf*, *Verkauf mit Kauf* und *Umschichtung Verkauf* ein **Verkauf**; die zugehörige Anlage einer Umschichtung bekommt die Notiz „Kauf mit Verkauf (Umschichtung)“. Der **Preis** ist der Ausgabepreis und enthält einen Ausgabeaufschlag schon; er steht deshalb nicht noch einmal als Gebühr an der Buchung, sondern nur zur Information im Probelauf und in der Notiz. Bei einer Wiederanlage stehen **Kapitalertragsteuer (inklusive Solidaritätszuschlag) und Kirchensteuer** als Summe im Feld **Steuer** der Buchung (nur Information, keine Steuerberechnung). Das **Datum** der Buchung ist das Buchungsdatum der Abrechnung (nicht das Preisdatum). Andere Umsatzarten lehnen die Datei ab.
5. **Dubletten:** Als vorhanden gilt eine Buchung mit demselben Schlüssel wie beim Import per Tabelle (Depot, Unterdepot, ISIN, Datum, Richtung, Stück) und eine gleiche Buchung derselben Position (gleiche Richtung, gleiche Stückzahl) mit bis zu 5 Tagen Datumsabweichung, wie sie von früheren Eingaben vorkommt; sie wird nicht noch einmal angelegt, der Probelauf nennt den Grund. Dieselbe Datei zweimal (auch die Kopie „(1)“) wird nur einmal gelesen; steht dieselbe Buchung in zwei verschiedenen Dateien, zählt sie einmal.
6. **Abgleich:** Unter dem Probelauf vergleicht eine Tabelle den neuesten **Bestand laut Abrechnung** („Bestand am …“) je Position mit dem Bestand in FinanzCheck nach dem Import. Eine Abweichung ist nur ein Hinweis (meist fehlen ältere Abrechnungen oder ein Anfangsbestand).
7. **Rückgängig:** Der Import steht im **Importprotokoll** (Reiter Import, mit Kennzeichen „Depot“). **Rückgängig …** entfernt genau seine Buchungen und die dabei neu angelegten Positionen (Positionen, die inzwischen anders verwendet werden, bleiben).

Bewusst nicht enthalten: ein Gruppen-Sparplan und die Verknüpfung der Abbuchung am Konto mit dem Depot. Der Dienst `import_depot_statements` (Probelauf als Standard) arbeitet mit der beim Hochladen entstandenen Datei `finanzcheck_import/depot_statements.json`.

![Wertpapierabrechnung geprüft](images/depot-pdf-import.png)

![Wertpapierabrechnung importiert](images/depot-pdf-done.png)

### Pläne (Sparpläne, Umschichtungen)
Ein Plan erzeugt automatisch Buchungen zum Fälligkeitstag, z. B. „monatlich 100 € in Fonds X am 1.“. Du wählst Art (Kauf, Verkauf, Umschichtung), Menge (Betrag, Stück oder Prozent), einmalig oder wiederkehrend und den Kurs (z. B. Schlusskurs desselben Tages). Automatisch erzeugte Buchungen stehen in der Übersicht unter **Zu bestätigende Buchungen**, bis du sie prüfst.

## 9. Reiter Import und Einstellungen

![Reiter Import](images/import.png)

### Reiter Import
| Abschnitt | Schaltfläche | Zweck |
|---|---|---|
| **Kontoauszug importieren** | **Kontoauszug oder Umsatz-Export hochladen (PDF, CSV, CAMT oder MT940)** | Der Hauptweg für Umsätze. Ablauf: [Kontoauszug importieren](#kontoauszug-importieren). |
| **Wertpapierabrechnung importieren** | **Wertpapierabrechnung (PDF) hochladen** | Liest die PDF-Abrechnungen einer Fondsgesellschaft (mehrere Dateien möglich) und legt Käufe, Wiederanlagen und Verkäufe im Depot an. Der Hinweistext nennt das unterstützte Layout; bei unbekanntem Layout, Quartalsauszug oder nicht aufgehendem Bestand wird die Datei gemeldet und nichts importiert. Danach folgt der Probelauf mit Abgleich „Bestand am …“, importiert wird erst nach Bestätigung. Derselbe Ablauf wie die Abkürzung **Wertpapierabrechnung importieren …** im Reiter Depot, Beschreibung unter [Wertpapierabrechnung (PDF) importieren](#wertpapierabrechnung-pdf-importieren-ab-0190). |
| **Amazon-Bestellungen zuordnen** | **Amazon-Datei(en) wählen …**, **Text der Bestellseite einfügen …**, **Bestellungen neu zuordnen**, **Warengruppen zuordnen …**, **Regeln vorschlagen …**, **Amazon-Daten entfernen** | Reichert Amazon-Umsätze mit den Artikeln der Bestellung an und ordnet sie so der richtigen Kategorie zu; mit Probelauf, alles lokal. Ablauf: [Amazon-Bestellungen zuordnen](#amazon-bestellungen-zuordnen-ab-0210). |
| | **Importprotokoll** | Jeder Import mit Zeit, **Datei(en)**, neuen Umsätzen, Dubletten und von dir gelöschten. **Rückgängig …** entfernt genau die Umsätze eines Imports (erst Vorschau, dann Bestätigung). Die Spalte „Datei(en)“ nennt die Quelldateien; **Details** zeigt je Datei Format (CSV, PDF mit erkanntem Layout), Zeitraum und Anzahl. Importe aus früheren Versionen zeigen „unbekannt“. |
| **Kurse** | **Kurse jetzt abrufen** | Holt Kurse sofort. Sonst läuft der Abruf alle 3 Stunden von selbst. Beides geht nur, wenn die **Online-Kursabfrage** (Reiter Einstellungen) eingeschaltet ist (bei neuen Installationen zunächst aus; ausgeschaltet geht nichts ins Internet). Eine zweite Quelle (Alpha Vantage) richtest du in den [Optionen](#10-optionen-der-integration) ein. |
| | **Kurse aus CSV-Datei …** | Kurshistorie aus einer CSV-Datei laden; du wählst die Position, siehst eine Vorschau und ordnest Datum- und Kursspalte zu. |
| **Import** | **Probelauf / Importieren** | Für Fortgeschrittene: liest eine Importdatei `finanzcheck_import/import_plan.json` im HA-Konfigurationsordner. Für den Alltag nicht nötig. |

### Reiter Einstellungen
| Abschnitt | Schaltfläche | Zweck |
|---|---|---|
| **Regeln** | **Neue Regel** | Legt eine Regel von Hand an: „WENN der Text … enthält (mehrere Begriffe mit `\|` für ODER), DANN ordne ihn dieser Kategorie oder diesem Fixposten zu“. Das Formular hat diese Felder: **Suchen in** (*Gegenseite und Verwendungszweck* wie bisher, *nur Gegenseite* oder *nur Verwendungszweck*), optional **UND zusätzlich enthält** (die Regel greift nur, wenn auch dieser Text vorkommt, mit eigenem „Suchen in“, z. B. Gegenseite enthält `paypal` und Verwendungszweck enthält `fressnapf`), optional **Enthält NICHT** (Ausschluss: kommt der Text vor, greift die Regel nicht; mehrere mit `\|`) und die **Richtung** (*Alle Umsätze*, *Nur Ausgaben*, *Nur Einnahmen*). Die Regeltabelle zeigt Richtung (↓ Ausgaben, ↑ Einnahmen, ↕ Alle), Suchtext, Suchbereich, UND-Text und Ausschluss in eigenen Spalten. Frühere Regeln gelten unverändert als „Gegenseite und Verwendungszweck“ ohne UND-Text und ohne Ausschluss. Ein Betrag als Filter ist nicht vorgesehen. Speichern ändert **keine vorhandenen Umsätze**. **Verständlich (ab 0.19.0):** Die Tabelle hat die Spalte **In Worten** mit einem Satz je Regel („Gilt für Ausgaben, wenn die Gegenseite „edeka“ enthält und der Verwendungszweck nicht „tankstelle“ enthält. Ergebnis: Kategorie …“); derselbe Satz steht im Formular und passt sich beim Tippen an. Unter dem Formular zeigt die **Trefferliste**, wie viele vorhandene Umsätze die Regel treffen würde (Datum, Gegenseite, Betrag, bisherige Zuordnung, Wirkung; die neuesten 8 als Beispiele): wie viele bei „Regeln neu anwenden“ neu zugeordnet würden, wie viele schon so zugeordnet sind, von Hand gesetzt sind (bleiben) oder von einer früheren Regel bzw. einem Fixposten abgedeckt werden. Sie rechnet mit derselben Prüfung wie „Regeln neu anwenden“ und stimmt daher mit dessen Vorschau überein. Warnungen: **viele Treffer sind bisher von Hand oder anders zugeordnet**, **sehr breiter Suchtext** (ab 200 Treffern, oder ab 30, wenn es mindestens ein Drittel aller Umsätze sind) und **die Regel würde nie greifen** (alles ist schon von einer früheren Regel oder einem Fixposten abgedeckt; neue Regeln stehen ganz unten, mit „Hoch“ rückst du sie nach oben). Beim Bearbeiten nennt sie zusätzlich die Umsätze, die die neue Fassung nicht mehr trifft und die sich deshalb ändern würden. |
| | **Hoch / Runter** (je Regel) | Ändert die **Reihenfolge**: Die Regeln sind nummeriert, **die erste passende Regel gilt**. Steht eine allgemeine Regel („markt“) vor einer genaueren („edeka markt“), schiebst du die genauere nach oben. Danach folgen deine Fixposten, dann die Standardregeln. Gilt auch für Dienst `move_rule`. Die Reihenfolge wirkt auf neue Importe und auf „Regeln neu anwenden“. Regeln, bei denen alles Passende schon von einer früheren Regel oder einem Fixposten abgedeckt wird, sind mit **greift nie** (und der verdeckenden Regel) gekennzeichnet, Regeln ohne vorhandenen Treffer mit **kein Treffer**; ein Hinweis unter der Tabelle nennt die Reihenfolge (Regeln in der Liste, dann Fixposten, dann Regeln „erst nach Fixposten“, dann Standardregeln). |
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

![Regeln](images/rules.png)

![Regel bearbeiten mit Trefferliste](images/rule-form.png)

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
1. Reiter **Import** → **Kontoauszug oder Umsatz-Export hochladen (PDF, CSV, CAMT oder MT940)** und eine oder mehrere Dateien wählen (jeweils nur ein Format je Upload).
2. **PDF (nur bekannte Layouts: VR-Banken, Sparkasse mit getrennten Spalten Soll/Haben):** PDF-Auszüge sind von Bank zu Bank und sogar zwischen Filialen derselben Bank verschieden aufgebaut; es lässt sich nicht zusichern, dass dein PDF gelesen wird. **Dein PDF wird nicht gelesen?** Schick uns ein anonymisiertes Muster als Issue (alle Namen, IBANs, Kontonummern, Beträge und Verwendungszwecke ersetzt, Aufbau und Spalten unverändert, nie ein echter Auszug); dann bauen wir den Leser für eine kommende Version. Wird es nicht erkannt, nutze die CSV (Export im Online-Banking) oder wandle das PDF mit einem Konverter in CSV um. FinanzCheck prüft streng, ob die Salden **in jedem Auszug** aufgehen. Geht ein Auszug nicht auf, wird **nichts** gespeichert und der Grund angezeigt. Fehlt dagegen zwischen zwei Auszügen eines Kontos ein Auszug (Anfangssaldo passt nicht zum Endsaldo des vorherigen), ist das nur ein **Hinweis** (Spalte Anschluss „LÜCKE“, auch nach dem Import): Die vorhandenen Auszüge werden importiert, den fehlenden lädst du später hoch; Dubletten entstehen dabei nicht.
2a. **CAMT.053 (XML) und MT940 (Text, Endung .xml, .sta, .mt940, .940 oder .txt):** Das sind die standardisierten Formate vieler Banken (Online-Banking: „Export“ → „CAMT“ bzw. „MT940“). Sie enthalten Anfangs- und Endsaldo, daher gilt wie beim PDF die **strenge Saldenprüfung**: Geht ein Auszug auf den Cent nicht auf, wird nichts gespeichert und die Abweichung genannt. Fehlen die Salden, wird importiert und darauf hingewiesen. Vorgemerkte (noch nicht gebuchte) Umsätze werden übersprungen, Stornos mit umgekehrtem Vorzeichen übernommen. Es gibt keinen Zuordnungsdialog. Aus Sicherheitsgründen werden XML-Dateien mit Dokumenttyp-Deklaration abgelehnt, die Größe ist auf 10 MB begrenzt. Dubletten erkennt der Import wie bei den anderen Formaten.
3. **CSV (jede Bank):** Es öffnet sich **CSV-Import: Spalten zuordnen**. Prüfe die erste Zeilen-Vorschau und die automatisch erkannte Zuordnung (Datum, Betrag, Gegenseite, Verwendungszweck …). Korrigiere falsche Spalten, stelle ggf. **Datumsformat** und **Vorzeichen umkehren** ein, klicke **Neu prüfen** und dann **Importdatei erstellen + Probelauf**. Darunter listet **Erkannte Umsätze** alle Umsätze der Datei (bis 300) mit Datum, Betrag und Text, bevor etwas geschrieben wird. Die Zuordnung wird für künftige Dateien gleicher Spaltenköpfe gemerkt (verwalten unter Einstellungen → **CSV-Profile**). Sparkasse (CSV-CAMT, CSV-MT940) und VR-Banken werden meist ohne Eingriff erkannt. Zeilen, die als „vorgemerkt“ (noch nicht gebucht) gekennzeichnet sind, werden nicht importiert; die Meldung nennt die Anzahl, beim nächsten Export sind sie gebucht dabei. Fehlt die IBAN der Gegenseite, aber es gibt Kontonummer und BLZ, wird die IBAN daraus gebildet (nur für den Abgleich mit eigenen Konten).
4. Der **Probelauf** zeigt, wie viele Umsätze neu sind. Doppelte erkennt FinanzCheck selbst, auch wenn derselbe Umsatz aus einer anderen Exportvariante stammt (andere Schreibweise, Referenz nur in einer Datei, Gegenseite im Verwendungszweck). Ähnliche, aber nicht sichere Fälle (gleicher Betrag, Datum höchstens 3 Tage versetzt, ähnlicher Text) werden **importiert** und im Probelauf und im Importprotokoll als **mögliche Dubletten** aufgelistet; ist einer doppelt, löschst du ihn unter „Umsätze“ (oder machst den ganzen Import rückgängig). Erst **Jetzt importieren** speichert.
4a. **Nicht lesbare Dateien:** Lädst du mehrere Dateien zusammen hoch und eine davon ist kein Kontoauszug (zum Beispiel eine Mitteilung der Bank als PDF), wird sie **übersprungen** und im Prüffenster mit „kein bekanntes Kontoauszug-Layout“ gekennzeichnet; die lesbaren Dateien werden normal geprüft und importiert. Sind alle Dateien unlesbar, wird nichts importiert. Die Salden der lesbaren Auszüge werden weiterhin streng geprüft.

**Abgebrochener Upload:** Schließt du das Prüffenster, ohne zu importieren, wird die hochgeladene Importdatei verworfen; ein neuer Upload startet immer leer (er ergänzt nichts aus einem früheren Versuch). Mehrere Dateien wählst du gemeinsam in **einem** Upload.

![Übersprungene Datei](images/import-skipped.png)

5a. **Konto der Umsätze (ab 0.18.0):** Im Probelauf steht je Datei das **Konto**. Bei CAMT.053 und MT940 erkennt FinanzCheck es über die eigene IBAN im Auszug (Kontonummer/IBAN muss am Konto stehen), sonst wählst du es je Datei aus der Liste, auch **+ Neues Konto anlegen …**. Ohne Konto bietet der Knopf nur **Ohne Konto importieren** an. **Erneut importieren:** Sind die Umsätze schon ohne Konto gespeichert, werden sie nicht doppelt angelegt, sondern bekommen das Konto; Kategorie, Notiz und Zuordnung bleiben. Das Konto ändert keinen Kontostand.
![Kontoauszug geprüft mit Konto der Umsätze](images/import-konto.png)

![Lücke in der Auszug-Kette](images/import-gap.png)

![Kontostand setzen](images/import-balances.png)

5c. **Mehrere Dateien, Konten und Kontostand (ab 0.19.0):** Bei mehreren Dateien markierst du im Prüffenster Dateien (Kontrollkästchen, **Alle**, **Keine**, **Alle ohne Konto**), wählst ein Konto und klickst **Konto zuweisen**; danach die nächste Gruppe. PDF-Auszüge (VR-Bank) und Exporte erkennen das Konto über die eigene IBAN, die Anschlussprüfung läuft **je Konto**: Auszüge mehrerer Konten dürfen in beliebiger Reihenfolge zusammen importiert werden. Unter **Kontostand** wählst du **Kontostand setzen: Ja/Nein**; der Schalter steht **standardmäßig auf Ja**, sobald die Auszüge einen Endsaldo haben und ein Konto feststeht (bei CSV ohne Saldo bleibt er auf Nein), und du kannst auf Nein umschalten; bei Ja wird der Endsaldo jedes Auszugs mit Konto als Kontostand zum Datum des Auszugs eingetragen (Verbindlichkeiten mit umgekehrtem Vorzeichen); **Rückgängig** im Importprotokoll nimmt die Stände zurück. Ist ein Auszug schon importiert (keine neuen Umsätze), erscheint bei **Kontostand setzen: Ja** und neuen oder abweichenden Ständen trotzdem der Knopf **Kontostände übernehmen**; sind alle Stände schon gleich vorhanden, steht nur der Hinweis „Die Stände sind schon vorhanden“. Das Importprotokoll zeigt die letzten 3 Importe, ältere über **Ältere anzeigen**.

5d. **Umsatz-Exporte statt Kontoauszug (ab 0.19.0):** Die Umsätze eines Kontos für einen beliebigen Zeitraum (Online-Banking: Umsätze → Export) lassen sich als **CAMT.052** (XML), **MT940**, **CSV** oder **PDF (Umsatzliste)** hochladen. Das Konto wird über die IBAN erkannt (bei MT940 aus Bankleitzahl und Kontonummer berechnet). Geprüft wird ohne Anschluss an Auszüge: Anfangssaldo + Umsätze = Endsaldo, bei CSV zeile für Zeile über die Spalte „Saldo nach Buchung“ (Abweichung = Hinweis). Ein späterer Kontoauszug erzeugt keine Doppelten: gleicher Tag, gleicher Betrag und ähnlicher Text gelten als derselbe Umsatz (im Probelauf als „gleicher Tag und Betrag, ähnlicher Text“ gezählt). Lade je Konto und Zeitraum nur ein Format hoch, sonst werden die Umsätze doppelt angezeigt.

5e. **Vorschläge und Umbuchungen (ab 0.19.0):** Im Prüffenster stehen unter **Vorschläge für neue Umsätze** die neuen, noch nicht zugeordneten Umsätze nach Gegenseite, mit Vorschlag aus bisherigen Zuordnungen (auch Erstattungen und Fixposten) oder als Frage. **Regel anlegen** erzeugt die Regel für diesen und künftige Importe; vorhandene Umsätze ändert das nicht. Im Reiter Umsätze zeigt **Offene Umsätze** alle offenen Umsätze monatsübergreifend mit Filter, Mehrfachauswahl und **Kategorie zuweisen**. Im Reiter Import findet **Mögliche Umbuchungen finden** gleiche Beträge mit Gegenvorzeichen auf zwei eigenen Konten (höchstens 3 Tage auseinander). Im Reiter Depot erkennt **Sparpläne erkennen** gleichmäßige Käufe und Verkäufe je Position und legt auf Klick einen Plan an.

5f. **Tabellen und Fenster (ab 0.19.0):** Jede Tabelle hat einen eigenen Bildlauf in beide Richtungen mit begrenzter Höhe; die Kopfzeile bleibt oben stehen und die waagerechte Leiste liegt am unteren Rand des sichtbaren Ausschnitts. Die wichtigen Spalten stehen links (Betrag, Kategorie, Aktionen), lange Texte (Gegenseite, Verwendungszweck, Namen) sind gekürzt und per Mauszeiger vollständig lesbar; Zusatzspalten wie ISIN, Bank oder Herkunft stehen rechts. Die Aktionsknöpfe brechen bei schmaler Breite um. Bei allen datenreichen Tabellen vergrößert **Tabelle groß anzeigen** die Tabelle auf den ganzen Bildschirm: Monat (Summen und Posten-Tabelle), Umsätze (Umsatzliste, Einnahmen nach Quelle, Kategorien), Steuerjahr (Einzelbuchungen je Steuerart, Hinweise), Depot (Depots, Positionen, Watchlist, Buchungen, Pläne), Konten, Regeln, Importprotokoll und lange Posten-Listen. Nur kleine Zusammenfassungen (Übersicht, Steuerjahr-Übersicht, CSV-Profile) haben den Knopf nicht. Eingaben (z. B. Ist-Betrag, Teilzahlung) und Knöpfe funktionieren im Vollbild wie im Reiter; **Verkleinern** oder **Esc** stellt zurück, ein Reiterwechsel ebenfalls. Fenster mit Tabellen haben oben rechts den Knopf **Groß** bzw. **Normal**; die Wahl wird je Fenster im Browser gemerkt, Eingaben und Auswahl bleiben beim Umschalten erhalten, **Esc** schließt das Fenster. Auf kleinen Bildschirmen (unter etwa 760 Pixel) sind die Fenster ohnehin voll breit, die Knöpfe sind dann ausgeblendet.

![Tabelle groß anzeigen](images/table-large.png)

5g. **Importergebnis und Offene Umsätze (ab 0.19.0):** Das Fenster **Import erfolgreich** ist zuerst schmal: Zusammenfassung sowie Warnungen (mögliche Dubletten, Lücke in der Kette, nicht gelesene Dateien) stehen sofort darin; die **Import-Details** sind eingeklappt und verbreitern das Fenster erst beim Aufklappen. In **Offene Umsätze** schränken **Jahr** (nur Jahre mit offenen Umsätzen, jüngstes zuerst) und, bei gewähltem Jahr, **Monat** die Liste ein; der Filter wirkt auf Liste, Zähler, **Alle gefilterten** und die Gegenseiten-Übersicht und bleibt beim Blättern und Zuweisen erhalten. Die Kategorie-Auswahl steht direkt hinter Datum, Gegenseite und Betrag.

![Offene Umsätze](images/open-bookings.png)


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
- **Vertrag abgelaufen (ab 0.19.0):** Liegt das **Vertragsende** in der Vergangenheit und hat der Posten noch **kein Ende** („Gültig bis Monat“), plant er sonst jeden Monat weiter (Monatsansicht „Erwartet“ oder „Überfällig“, Kalender, Prognose). Darum erscheint der Hinweis **Vertrag abgelaufen: Posten beenden?** oben im Reiter Posten und unter **Erkennen & Hinweise** (er zählt auch im Sensor `item_alert_count`). **Zum Vertragsende beenden** setzt „Gültig bis Monat“ auf den Monat des Vertragsendes; danach plant der Posten nicht mehr (Monat, Prognose, Kalender). Bereits gebuchte Umsätze bleiben dem Posten zugeordnet, auch eine Einmalzahlung zum Vertragsende (z. B. die im Voraus bezahlte Restlaufzeit); die Rückfrage weist darauf hin. **Ignorieren** blendet den Hinweis für dieses Vertragsende aus (ein geändertes Vertragsende meldet sich wieder). **Rückgängig:** im Posten **Gültig bis Monat** leeren; dann kommt der Hinweis wieder, bis du ihn ignorierst.
- **Automatisch beenden (optional, Standard aus):** Der Haken **Posten zum Vertragsende automatisch beenden** im Reiter Posten setzt das Ende selbst, sobald ein Vertragsende vorbei ist (stündlich geprüft). Je Vertragsende nur einmal: Wer das Ende im Posten wieder entfernt, behält den Posten aktiv. Im Formular steht dann der Hinweis, dass das Ende automatisch gesetzt wurde.
- **Vertragsende als Datum:** Das Feld im Formular ist ein Datumsfeld (**JJJJ-MM-TT**). Beim Speichern wird auch die Schreibweise **TT.MM.JJJJ** (aus Importen oder früheren Eingaben) übernommen und als JJJJ-MM-TT abgelegt; nicht lesbarer Text bleibt im Posten, wird im Formular aber als „nicht lesbar“ angezeigt.
- **Benachrichtigung:** FinanzCheck verschickt nichts selbst. Der Sensor `item_alert_count` (und `budget_over_count`, `price_alert_count`) lässt sich in einer Home-Assistant-Automation nutzen, Beispiel in [API.md](API.md).

![Posten mit Vertragsende und Kündigungsfrist](images/item-contract-end.png)

### Kalender, Prognose und Jahresanalyse
- **Kalender & Prognose** (Reiter Posten): Vorschau der kommenden Monate aus Fixposten, Rhythmus und bisherigem Verlauf der laufenden Ausgaben, mit Saldo je Monat. Es ist eine Rechnung aus deinen Daten, keine Vorhersage der Bank.
- **Jahresanalyse** (Reiter Umsätze): Monate mit Einnahmen, Ausgaben und Saldo, Fixkostenanteil, Hochrechnung und Kategorien; mit ◀/▶ das Jahr wechseln. **Steuerjahr öffnen** springt in den Reiter Steuerjahr (siehe dort); die Tabelle nennt Anzahl, Brutto und absetzbaren Betrag der markierten Ausgaben.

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

### Steuerjahr: Ausgaben für die Steuererklärung
Der Reiter **Steuerjahr** (in der Reiterleiste direkt hinter **Konten**) sammelt die Ausgaben, die du bei der Steuererklärung brauchst (Versicherungen, private Rente, Steuerberater, Spenden …), und exportiert sie. FinanzCheck **berechnet keine Steuer** und prüft nicht, ob etwas absetzbar ist; das beurteilst du.

![Steuerjahr mit Auswertung](images/steuerjahr.png)

- **Steuerarten:** Knopf **Steuerarten …**. Die Liste ist vorbelegt (Kranken- und Pflegeversicherung, sonstige Vorsorge, Altersvorsorge, Steuerberatung, Spenden, Kirchensteuer, Handwerker und haushaltsnahe Dienstleistungen, Werbungskosten und Arbeitsmittel, Fortbildung, Unterhalt und Betreuung, Sonstiges), unabhängig von den Ausgaben-Kategorien. Du kannst umbenennen, eigene anlegen und ungenutzte löschen.
- **Zuordnen:** Knopf **Zuordnungen …** > **Neue Zuordnung**: ein Posten oder eine Kategorie bekommt eine Steuerart (und optional einen Anteil, siehe unten). Alle Umsätze davon, auch künftige und frühere, zählen dann automatisch; **Entfernen** hebt es wieder auf. Die Zuordnung gilt für alle Jahre. Ein Posten hat Vorrang vor seiner Kategorie.
- **Einzelmarkierung:** im Reiter Umsätze am Umsatz **Steuer** (oder in der Auswertung **Bearbeiten**): Steuerart wählen, **Automatisch (nach Zuordnung)** oder **Keine Steuerart (auch bei Zuordnung)**. Die Einzelmarkierung hat Vorrang vor der Zuordnung und **bleibt bei „Regeln neu anwenden“ erhalten**. Am Umsatz erscheint die Marke *Steuer: Name*.
- **Anteil absetzbar in %:** 0 bis 100, Standard 100, an der Zuordnung (z. B. 50 für ein zur Hälfte beruflich genutztes Telefon) und optional je Umsatz; der Wert am Umsatz hat Vorrang. Die Auswertung zeigt **Brutto**, **Anteil** und **Absetzbar**. Der absetzbare Betrag wird je Buchung auf Cent gerundet, die Summen sind die Summen der gerundeten Werte.
- **Beleghinweis:** Freitext je Buchung (z. B. „Beleg vorhanden, Ordner 3“), keine Datei. Er steht in Auswertung und Export.
- **Auswertung:** Jahr wählen (vorbelegt ist das Vorjahr). Oben die Übersicht je Steuerart mit Gesamtsumme, darunter je Steuerart die Einzelbuchungen (Datum, Gegenseite, Verwendungszweck, Brutto, Anteil, Absetzbar, Beleghinweis, Herkunft). Maßgeblich ist das **Buchungsdatum** (Zahlungstag), nicht das Datum der Rechnung. Es zählen **nur Ausgaben** (Erstattungen als Einnahme werden nicht abgezogen) und **nur die Gesamtsumme** des Haushalts; **Umbuchungen zählen nicht**. Aufgeteilte Umsätze zählen je Teil.
- **Hinweise:** *Ausgaben, die nach einer Steuerart aussehen, aber nicht markiert sind* (Suche nach typischen Wörtern, z. B. Steuerberatung, Haftpflicht; **Markieren** übernimmt den Vorschlag) und *im Vorjahr gezahlt, in diesem Jahr keine Buchung* (Posten oder Gegenseiten, die im Vorjahr einer Steuerart zugeordnet waren).
- **Export:** **Als PDF exportieren** (eine Übersichtsseite, dann je Steuerart eine Seite mit Summe und Einzelbuchungen, bei vielen Buchungen mit Folgeseiten, als Beleg für den Steuerberater) und **Als CSV exportieren** (eine Zeile je Buchung: Steuerart, Jahr, Datum, Konto, Gegenseite, Verwendungszweck, Kategorie, Posten, Brutto, Anteil in Prozent, Absetzbar, Beleghinweis, Herkunft; Semikolon, Dezimalpunkt). PDF und CSV enthalten dieselben Zahlen wie die Auswertung. Auch als Dienst `export_tax_year` (Format `csv` oder `pdf`).
- **Aus dem alten Häkchen:** Wer früher Umsätze als „steuerrelevant“ markiert hat, findet sie als Einzelmarkierung mit der Steuerart **Sonstiges**; sie lassen sich dort einer passenden Steuerart zuweisen.

![Steuerarten und Zuordnungen](images/steuerjahr-arten.png)

![Steuerart an einem Umsatz](images/steuerjahr-umsatz.png)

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

**Mein PDF-Auszug wird abgelehnt.** Die Prüfung der Salden ist absichtlich streng (jeder Auszug muss auf den Cent aufgehen). Die Meldung nennt den Grund. Fehlt ein Auszug dazwischen, ist das nur ein Hinweis („Lücke“): Die vorhandenen Auszüge werden importiert, den fehlenden kannst du später nachimportieren. PDF wird nur für bekannte Layouts gelesen (VR-Banken, Sparkasse mit Spalten Soll/Haben); sonst die CSV aus dem Online-Banking nutzen oder das PDF mit einem Konverter in CSV umwandeln.

**Beim CSV-Import wird eine Spalte falsch erkannt.** Im Dialog die richtige Spalte wählen und **Neu prüfen**. Stehen Ausgaben positiv in der Datei, **Vorzeichen umkehren** anhaken.

**Ein Fonds hat keinen Kurs.** In der Übersicht unter *Ohne Kurs* sichtbar. Im Reiter Depot an der Position **Kurs** (von Hand) oder **Kurse (CSV)** nutzen, oder die ISIN eintragen.

**Die Werte in Grafana oder auf dem Dashboard stimmen nicht.** Unter *Einstellungen* → **Statistik neu aufbauen**. Mit aktiven Demo-Daten wird keine Statistik geschrieben.

**Ich habe etwas falsch gelöscht oder geändert.** Bank-Umsätze lassen sich durch erneutes Hochladen wiederherstellen. Für alles andere hilft nur die Datensicherung. Der Datenexport (*Einstellungen* → *Alle Daten exportieren*) ist **keine** Sicherung zum Zurückspielen, sondern eine lesbare Kopie deiner Daten (z. B. für Excel oder zum Wechsel des Programms). **Lege vor größeren Änderungen eine Kopie von `/config/.storage/finanzcheck.data` an.**

**Wo liegen meine Daten?** Nur lokal in `/config/.storage/finanzcheck.data`. Nichts wird an einen Server gesendet, außer den Kursabrufen (ISIN/Symbol an Yahoo, OpenFIGI bzw. Alpha Vantage). Die Daten sind nicht verschlüsselt; Einzelheiten, Grenzen und Empfehlungen: [Datenschutz](DATENSCHUTZ.md).
