# Rechenregeln

Wie FinanzCheck rechnet. English: [CALCULATION.md](CALCULATION.md). Alle Beträge in der Währung von Home Assistant. Steuern, Teilfreistellung und
Vorabpauschale werden **nicht** berücksichtigt.

## Posten, Rhythmus und Plan

- Ein **Posten** gehört zu einer Kategorie mit Richtung *Ausgabe*, *Einnahme*, *Sparen* oder *Vorsorge*.
- **Rhythmus:** `{"every": n, "from": "JJJJ-MM"}` = alle *n* Monate ab dem Monat *from* (1 = monatlich, 3 = quartalsweise, 12 = jährlich;
  für *n* > 1 ist *from* Pflicht), oder `{"months": [2, 5, 8, 11]}` = feste Monate in jedem Jahr.
- **Betrag:** Jeder Posten hat eine Betragshistorie. Im Monat gilt der letzte Betrag mit „gültig ab“ ≤ Monat. Ältere Monate behalten damit ihren alten Betrag.
- **Plan** eines Monats = Betrag, wenn der Posten in diesem Monat fällig und aktiv (Start/Ende) ist, sonst 0.
- **Fälligkeitstag:** 1–31 oder „Monatsende“; ohne Angabe der 1. Kürzere Monate werden auf den letzten Tag begrenzt.

## Ist-Betrag (Vorrang von oben nach unten)

1. **Von Hand erfasst** (Panel oder Dienst `set_actual`).
2. **Aus zugeordneten Kontoumsätzen** (Summe der Umsätze, die dem Posten zugeordnet sind; Ausgabe-Posten positiv als Aufwand).
3. **Automatisch** („Ist automatisch“ am Posten oder an der Kategorie): ab dem Fälligkeitstag gilt Ist = Plan.

Ohne einen dieser Fälle ist das Ist leer (nicht 0).

## Kontoumsätze zuordnen

Jeder importierte Umsatz wird in dieser Reihenfolge geprüft; der erste Treffer gewinnt:

0. **Umbuchung:** Die IBAN des Umsatzes ist die Nummer eines eigenen (nicht archivierten) Kontos → Umbuchung, zählt nicht als Ausgabe.
1. **Eigene Regeln** (ohne „nur wenn kein Posten passt“).
2. **Fixposten:** Vertragsnummer im Text, sonst Namenswörter des Postens (zusammen mit dem Betrag). Nur bei **eindeutigem** Treffer.
3. **Eigene Regeln** mit „nur wenn kein Posten passt“, danach die **Standardregeln** (abschaltbar mit dem Dienst `set_default_rules`).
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

## Sensoren und Statistik

- **Sensoren** liefern nur Summen: geplante/tatsächliche Ausgaben und Einnahmen des Monats, Saldo, geplante Sparbeträge, laufende (variable) Ausgaben,
  Depotwert, Einstandswert, G/V (offen, historisch, gesamt), Kontosumme, Vermögen (Konten + Depot), nicht bestätigte Buchungen, Datum des letzten Kurses.
- **Langzeitstatistik** `finanzcheck:<schlüssel>`: tägliche Reihen (Kontosumme, Depotwert, Vermögen; Wert am Tagesende, Bestand × letzter bekannter Kurs)
  und monatliche Reihen (Plan und Ist je Richtung, Wert am Monatsersten). Archivierte Konten, Positionen und Posten zählen nicht. Ein Neuaufbau
  (`rebuild_statistics`) überschreibt dieselben Zeitpunkte und ist unkritisch.
