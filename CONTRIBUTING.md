# Mitmachen / Contributing

Deutsch zuerst, English below.

## Deutsch
Beiträge sind willkommen. FinanzCheck wird von einer Person gepflegt, Antworten können dauern. Orientierung gibt die [Vision und Roadmap](docs/ROADMAP.md): Es bleibt eine schlanke, lokale Finanzintegration für Home Assistant.

**Besonders hilfreich**
- **Bankformate:** Eine **anonymisierte** Beispieldatei (CSV, später CAMT/MT940) oder wenige anonymisierte Zeilen samt Kopfzeile, als Issue. Wenn du kannst, schreibe dazu, welche Bank und welcher Export (Menüpunkt) es war und was beim Import falsch erkannt wurde. **PDF-Layouts:** Ein PDF-Auszug einer Bank wird nur gelesen, wenn es dafür einen eigenen Leser gibt (`bankstatement.py`, Liste `LAYOUTS`); wird dein PDF nicht erkannt, schick uns gern ein Muster, dann bauen wir den Leser für eine kommende Version; ein Beispiel braucht ein **vollständig anonymisiertes** PDF (oder den daraus gelesenen Text), auch mit dem Kopf „Kontostand am …“ und der Schlusszeile, damit die Salden geprüft werden können.
- **Übersetzungen:** Panel-Texte stehen im Wörterbuch `EN` am Ende von `frontend/panel.js`, Home-Assistant-Texte in `strings.json` und `translations/`. Neue Sprachen bitte als Issue ankündigen.
- **Fehlermeldungen und Rückmeldungen** über die Vorlagen unter *Issues*.

**Anonymisieren, bevor du etwas hochlädst**
Ersetze IBANs, Kontonummern, Namen, Händler mit Ortsbezug, Vertragsnummern, Beträge, API-Schlüssel, IP-Adressen und Zugangsdaten. Prüfe Screenshots und Logauszüge. Lade nie echte Kontoauszüge hoch.

**Code-Änderungen (Pull Requests)**
- Bitte zuerst ein Issue anlegen und die Idee abstimmen, besonders bei neuen Funktionen (Maßstab: Vision und Roadmap).
- Die Logik ohne Home Assistant hat Tests (`python -X utf8 -I tests/test_<name>.py`, Liste in `.github/workflows/validate.yml`). Neue Logik bitte mit Test, Änderungen am Panel mit Eintrag im Wörterbuch `EN`.
- Dateien ohne BOM speichern.
- Änderungen am Datenformat nur mit Migration und Test (siehe [Datenformat](docs/DATENFORMAT.md)).

Mit einem Beitrag stimmst du zu, dass er unter der [MIT-Lizenz](LICENSE) des Projekts steht.

## English
Contributions are welcome. FinanzCheck is maintained by one person, so replies may take a while. See [vision and roadmap](docs/ROADMAP.en.md): it stays a lean, local finance integration for Home Assistant.

**Especially helpful**
- **Bank formats:** an **anonymised** sample file (CSV, later CAMT/MT940) or a few anonymised lines including the header row, as an issue. If you can, say which bank and which export (menu entry) it was and what was recognised wrongly on import. **PDF layouts:** a bank's PDF statement is only read if it has its own reader (`bankstatement.py`, list `LAYOUTS`); if your PDF is not recognised, please send us a sample and we will build the reader for an upcoming version; a sample needs a **fully anonymised** PDF (or the text read from it), including the opening balance line and the closing line so the balances can be checked.
- **Translations:** panel texts are in the `EN` dictionary at the end of `frontend/panel.js`, Home Assistant texts in `strings.json` and `translations/`. Please announce new languages as an issue.
- **Bug reports and feedback** through the templates under *Issues*.

**Anonymise before you upload anything**
Replace IBANs, account numbers, names, merchants with a location, contract numbers, amounts, API keys, IP addresses and credentials. Check screenshots and log excerpts. Never upload real bank statements.

**Code changes (pull requests)**
- Please open an issue first and agree on the idea, especially for new features (yardstick: vision and roadmap).
- The logic without Home Assistant has tests (`python -X utf8 -I tests/test_<name>.py`, list in `.github/workflows/validate.yml`). Please add a test for new logic and an entry in the `EN` dictionary for panel changes.
- Save files without BOM.
- Changes to the data format only with a migration and a test (see [Data format](docs/DATA.md)).

By contributing you agree that your contribution is licensed under the project's [MIT license](LICENSE).
