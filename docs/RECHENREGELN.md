# Rechenregeln

Wie FinanzCheck rechnet. English: [CALCULATION.md](CALCULATION.md). Alle Beträge in der Währung von Home Assistant. Steuern, Teilfreistellung und
Vorabpauschale werden **nicht** berücksichtigt.

## Posten, Rhythmus und Plan

- Ein **Posten** gehört zu einer Kategorie mit Richtung *Ausgabe*, *Einnahme*, *Sparen* oder *Vorsorge*.
- **Rhythmus:** `{"every": n, "from": "JJJJ-MM"}` = alle *n* Monate ab dem Monat *from* (1 = monatlich, 3 = quartalsweise, 12 = jährlich;
  für *n* > 1 ist *from* Pflicht), oder `{"months": [2, 5, 8, 11]}` = feste Monate in jedem Jahr.
- **Betrag:** Jeder Posten hat eine Betragshistorie. Im Monat gilt der letzte Betrag mit „gültig ab“ ≤ Monat. Ältere Monate behalten damit ihren alten Betrag.
- **Plan** eines Monats = Betrag, wenn der Posten in diesem Monat fällig und aktiv (Start/Ende) ist, sonst 0. Das **Vertragsende** (Zusatzfeld) beendet den Posten nicht von selbst; nur „Gültig bis Monat“ (`end`) tut das. Liegt das Vertragsende in der Vergangenheit und der Posten hat kein Ende, meldet FinanzCheck „Vertrag abgelaufen“ (Hinweis, Sensor `item_alert_count`); „Zum Vertragsende beenden“ setzt `end` auf den Monat des Vertragsendes (ab 0.19.0). Nach `end` zählt der Posten in Monat, Kalender und Prognose nicht mehr; gebuchte Umsätze bleiben zugeordnet.
- **Fälligkeitstag:** 1–31 oder „Monatsende“; ohne Angabe der 1. Kürzere Monate werden auf den letzten Tag begrenzt.

## Ist-Betrag (Vorrang von oben nach unten)

1. **Von Hand erfasst** (Panel oder Dienst `set_actual`).
2. **Aus zugeordneten Kontoumsätzen** (Summe der Umsätze, die dem Posten zugeordnet sind; Ausgabe-Posten positiv als Aufwand).
3. **Automatisch** („Ist automatisch“ am Posten oder an der Kategorie): ab dem Fälligkeitstag gilt Ist = Plan.

Ohne einen dieser Fälle ist das Ist leer (nicht 0).

### Status im Reiter Monat (nur Anzeige, ab 0.19.0)
Der Status ändert das Ist nicht, er wird je Posten aus Plan, Ist und heutigem Datum abgeleitet:

- **Automatisch:** das Ist stammt aus „Ist automatisch“ (Punkt 3 oben).
- **Gebucht:** es gibt ein Ist und es ist mindestens so hoch wie der Plan. **Teilweise:** das Ist ist kleiner als der Plan; der Rest ist Plan minus Ist.
- Kein Ist (oder der Rest eines teilweise gebuchten Postens): in künftigen Monaten **Erwartet**. Im laufenden Monat **Überfällig**, wenn der Fälligkeitstag **vor** heute liegt (am Fälligkeitstag selbst noch erwartet), sonst erwartet. In vergangenen Monaten **Überfällig**, sonst **Nicht gebucht**.
- **Überfällig kann nur sein**, wer einen Fälligkeitstag hat (oder einen Tage-Rhythmus) und höchstens monatlich fällig ist. Posten ohne Fälligkeitstag und Rhythmen länger als ein Monat (vierteljährlich, jährlich, Monatsliste) sind nie überfällig.
- Summenaufteilung je Richtung: **gebucht** = Ist der Zeilen „gebucht“ und „teilweise“; **automatisch** = Ist der automatischen Zeilen; **erwartet**, **überfällig**, **nicht gebucht** = offener Rest (Plan minus Ist) nach dem Status. Gebucht plus automatisch ergibt das Ist der Summentabelle.

## Kontoumsätze zuordnen

Jeder importierte Umsatz wird in dieser Reihenfolge geprüft; der erste Treffer gewinnt:

0. **Umbuchung:** Die IBAN des Umsatzes ist die Nummer eines eigenen (nicht archivierten) Kontos → Umbuchung, zählt nicht als Ausgabe. Eigene Regeln und Fixposten gelten weiter; ohne sie bekommt die Umbuchung die Kategorie „Private Überweisungen“, keine Standardregel.
1. **Eigene Regeln** (ohne „nur wenn kein Posten passt“). Eine Regel trifft, wenn der **Suchtext** (Alternativen mit `|` = ODER) im gewählten Bereich vorkommt („Suchen in“: Gegenseite und Verwendungszweck zusammen = Standard, nur Gegenseite, nur Verwendungszweck), ein optionaler **UND-Text** ebenfalls (mit eigenem Bereich) und ein optionaler **Ausschlusstext** nicht vorkommt (mit eigenem Bereich); dazu muss die **Richtung** passen (Ausgaben, Einnahmen oder alle). Groß-/Kleinschreibung, Umlaute und Sonderzeichen zählen nicht; es wird als Textteil gesucht (nicht nur ganze Wörter). Regeln ohne diese Felder (aus früheren Versionen) gelten als „Gegenseite und Verwendungszweck“, ohne UND-Text, ohne Ausschluss. Die Reihenfolge der Regeln bleibt maßgeblich: die erste treffende gewinnt. Die Trefferliste im Regelformular, die Kennzeichnung „greift nie“ und die Erklärung „Warum?“ am Umsatz (T-125) rechnen mit genau dieser Prüfung (gemeinsame Funktion `_first_rule`), die Trefferliste zusätzlich mit `classify` wie „Regeln neu anwenden“; von Hand gesetzte Umsätze bleiben darin unberührt.
2. **Fixposten:** Vertragsnummer im Text oder der komplette Postenname im Text (jeweils ohne Betragsprüfung); sonst Namenswörter des Postens **nur zusammen mit einem passenden Betrag** (±15 % eines Plan-Betrags des Postens). Nur bei **eindeutigem** Treffer.
3. **Eigene Regeln** mit „nur wenn kein Posten passt“, danach die **Standardregeln** (abschaltbar mit dem Dienst `set_default_rules`; sie greifen nur an Wortgrenzen, nicht in Wortteilen).
4. Sonst **„Sonstige Ausgaben“** (Betrag < 0) bzw. **„Sonstige Einnahmen“**.

Von Hand gesetzte Zuordnungen (Schloss) überschreibt eine spätere Neuzuordnung (`apply_rules`) nie. Manuell erfasste Umsätze ohne gewählte Kategorie werden dagegen von den Regeln zugeordnet (beim Erfassen und bei „Regeln neu anwenden“); wählst du beim Erfassen eine Kategorie, gilt sie als von Hand gesetzt. „Regeln neu anwenden“ kann auf einen Zeitraum begrenzt werden und zeigt vorher eine Vorschau; das Speichern einer Regel ändert vorhandene Umsätze nicht.
Negativer Betrag = Ausgabe. Erstattungen mindern die Ausgaben der Kategorie.

**Duplikate:** Ein Umsatz hat einen Schlüssel aus Datum, Betrag, Art, Empfänger und Zweck. Schon vorhandene Schlüssel werden beim Import übersprungen,
mehrfach vorkommende identische Umsätze am selben Tag werden nummeriert. Beim CSV-Import gibt es keine Saldoprüfung.

## Depot und Gewinn/Verlust (FIFO)

- Gewinn und Verlust werden nach **FIFO** gerechnet: Verkäufe verbrauchen zuerst die ältesten Käufe. Kaufkosten = Stück × Kurs + Gebühren; beim Verkauf
  mindern Gebühren den Erlös.
- **Wert** = Stück im Bestand × letzter bekannter Kurs. **G/V offen** = Wert − Einstandswert des Bestands. **G/V historisch** = realisierter Gewinn aus Verkäufen.
- **Startdatum der Gewinnrechnung** (Dienst `set_pnl_start`): Der Bestand zum Startdatum gilt als zum Kurs dieses Tages gekauft, der Gewinn beginnt bei 0.
  Käufe und Verkäufe davor zählen nicht. Gibt es für das Startdatum keinen Kurs, werden die echten Kosten verwendet. Ohne Startdatum zählt alles ab dem ersten Kauf.
- Wird mehr verkauft als vorhanden war, steht der Überhang als „oversold“ in der Auswertung.
- **Sparpläne und Pläne** (Kauf, Verkauf, Umschichtung) buchen fällige Termine automatisch und holen Verpasstes nach (idempotent). Fällt ein Termin auf ein
  Wochenende, wird er auf den nächsten Werktag verschoben (Feiertage sind nicht berücksichtigt). Kursmodus: Schlusskurs desselben Tages, des Vortags oder
  der letzte bekannte Kurs. Größe je Termin: Stück, Betrag oder Prozent des Bestands; einzelne Termine lassen sich überspringen oder abweichend setzen.
  Automatische Buchungen haben den Status „auto“, bis man sie bestätigt oder korrigiert.
- Es werden **keine echten Orders** ausgelöst; alles sind nur Einträge in FinanzCheck.

## Kurse

- **Yahoo Finance** (inoffiziell): Die ISIN wird in ein Börsensymbol aufgelöst (deutsche Handelsplätze zuerst, Währung muss passen), mit OpenFIGI als Rückfall.
  Gesendet werden nur ISIN und Symbol.
- **Alpha Vantage** (optional, eigener kostenloser Schlüssel in den Optionen): Rückfall, wenn Yahoo nichts liefert. Das Tageskontingent ist klein (25 Abrufe).
- **CSV-Import je Position:** Spalten werden erkannt (Datum, Kurs/Rücknahmepreis/Schlusskurs …), Dezimalkomma und -punkt sind möglich; ein Probelauf zeigt
  neue und geänderte Tage vor dem Import.
- **Manuell:** Dienst `set_price`.

## Konten

Kontostände werden mit Datum gespeichert, ältere Stände bleiben für den Verlauf erhalten. Die Kontonummer wird in der Oberfläche gekürzt (letzte 4 Zeichen).
Umbuchungen auf eigene Konten können auf den Kontostand verbucht werden (`post_transfers`).

## Sammelabbuchungen und Vertragsnummer (ab 0.19.0)

- **Erkennung:** Im Verwendungszweck werden Paare `<Nummer> <MM/JJJJ> <Betrag>` gesucht (Nummer aus Ziffern mit Punkten, Bindestrichen oder Schrägstrichen, mindestens 6 Ziffern, kein Datum; Betrag deutsch mit Komma, optional Tausenderpunkt und Minus). Wörter wie EREF, MREF, CRED, KREF, IBAN, BIC davor und Teile der eigenen IBAN zählen nicht. Mindestens 2 und höchstens 20 Paare.
- **Aufteilbar** ist der Umsatz nur, wenn die Summe der Beträge in ganzen Cent entweder den Betrag des Umsatzes (ohne Vorzeichen) oder den Umsatzbetrag mit Vorzeichen ergibt und kein Betrag 0 ist. Die Teile bekommen das Vorzeichen des Umsatzes (ein Minus im Text zählt gegen die Richtung).
- **Teil und Posten:** Die Vertragsnummer eines Teils wird mit den Vertragsnummern der aktiven Posten gleicher Richtung verglichen (nur Buchstaben und Ziffern; gleich oder die eine in der anderen enthalten, mindestens 6 Zeichen); nur ein **eindeutiger** Treffer setzt den Posten. Kategorie des Teils: die des Postens, sonst die des Umsatzes. Ein Teil mit Posten zählt wie ein Umsatz mit diesem Posten für Ist, Zahlungskalender, Hinweise (ausgeblieben, Betrag geändert), Prognose und die Aufteilung in laufende und feste Ausgaben; die Monatssummen bleiben gleich.
- **Steuerart je Teil:** Zuordnung des Postens des Teils, sonst der Kategorie des Teils; eine Markierung am Umsatz gilt für alle Teile.

## Steuerjahr (ab 0.19.0)

- **Steuerart eines Umsatzes** (Vorrang von oben nach unten): „keine Steuerart“ von Hand > Einzelmarkierung von Hand > Zuordnung des **Postens** > Zuordnung der **Kategorie** (bei aufgeteilten Umsätzen je Teil). Einzelmarkierungen werden von „Regeln neu anwenden“ nie geändert.
- **Was zählt:** Ausgaben (negative Beträge) mit Buchungsdatum im Kalenderjahr, keine Umbuchungen. Einnahmen (auch Erstattungen) werden nicht verrechnet. Aufgeteilte Umsätze zählen je Teil.
- **Anteil absetzbar** (0 bis 100 %): der Anteil am Umsatz, sonst der Anteil der Zuordnung, sonst 100 %. **Absetzbar = Brutto × Anteil**, je Buchung (je Teil) auf ganze Cent kaufmännisch gerundet (halbe Cent nach oben). Summen sind die Summen der gerundeten Beträge (nicht die gerundete Summe), damit Summe und Einzelbuchungen übereinstimmen.
- **Hinweis Kandidaten:** nicht markierte Ausgaben des Jahres, deren Gegenseite, Verwendungszweck, Kategorie oder Posten ein typisches Wort einer Steuerart enthält; von Hand entfernte werden nicht vorgeschlagen. **Hinweis ohne Zahlung:** Posten (sonst Kategorie bei Zuordnung über die Kategorie, sonst Gegenseite), die im Vorjahr eine Steuerart hatten und im gewählten Jahr keine Buchung dazu haben.
- Keine Steuerberechnung, keine Prüfung der Absetzbarkeit.

## Sensoren und Statistik

- **Sensoren** liefern nur Summen: geplante/tatsächliche Ausgaben und Einnahmen des Monats, Saldo, geplante Sparbeträge, laufende (variable) Ausgaben,
  Depotwert, Einstandswert, G/V (offen, historisch, gesamt), Kontosumme (Schulden abgezogen), Guthaben und Schulden getrennt, Vermögen (Konten + Depot), nicht bestätigte Buchungen, Datum des letzten Kurses.
- **Langzeitstatistik** `finanzcheck:<schlüssel>`: tägliche Reihen (Kontosumme, Guthaben, Schulden, Depotwert, Vermögen; Wert am Tagesende, Bestand × letzter bekannter Kurs)
  und monatliche Reihen (Plan und Ist je Richtung, Wert am Monatsersten). Archivierte Konten, Positionen und Posten zählen nicht. Ein Neuaufbau
  (`rebuild_statistics`) überschreibt dieselben Zeitpunkte und ist unkritisch.
