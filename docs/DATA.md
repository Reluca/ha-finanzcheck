# Data format, updates and backup

Deutsch: [DATENFORMAT.md](DATENFORMAT.md)

This page says honestly how FinanzCheck stores data, what happens on updates and how you can back up and restore. Status: beta, see [The way to a stable version](ROADMAP.en.md#the-way-to-a-stable-version).

## Where is the data?
- **Main file:** `/config/.storage/finanzcheck.data` (JSON in Home Assistant's storage format, **not encrypted**). It holds everything: categories, items, actuals, portfolios, positions, bookings, prices, plans, accounts, rules and settings.
- **Long-term statistics** (`finanzcheck:*`) live in the Home Assistant database. They are calculated from the main file and can be rebuilt at any time (service `rebuild_statistics` or the button in the panel). They are **not** a backup.
- **Uploaded files** (bank statements) are only needed for the import.

## Versioning and updates
- The data carries its own **schema version** (`schema_version`, currently **1**), independent of the Home Assistant storage version. Older data without the entry counts as version 1 and gets the entry on the next save. The export also writes the schema version.
- There is a **migration framework**: if the format changes later (field renamed, moved, removed), one step "from n to n+1" runs per version when loading. So far there were no such steps; new versions have only **added** fields (missing fields get default values).
- **Before the first migration** FinanzCheck makes a copy next to the data file (`/config/.storage/finanzcheck.data.bak_schema<version>`). If a step fails, the data is **not** loaded and nothing is changed; the cause is in the log and the integration shows the error under Settings > Devices & services.
- **Downgrade protection:** if the data comes from a newer version of FinanzCheck than the installed one, FinanzCheck does not load it, writes nothing (the file stays unchanged) and reports it in the log and on the integration. Then update FinanzCheck or restore a backup.
- This is **no promise that the format never changes**, but every change goes through a tested migration.
- **Going back to an older version** is not supported. If the older version does not know a collection, it is no longer written on the next save and the data in it is lost. Always back up before an update.
- **Split transactions (T-065):** A transaction can carry the optional field `splits`: a list of `{id, amount, category, note}` (2 to 20 parts, `amount` with the sign of the transaction, sum in cents equal to the transaction amount, categories only). Date, amount and account stay those of the original transaction, the transaction's own `category` is then empty. Without `splits` nothing changes (no migration, schema version stays 1). The export contains `splits` in `finanzcheck.json` and additionally the table `csv/buchungsteile.csv` (one row per part).
- **Distributions (T-007):** A position can carry the optional field `distributions`: a list of `{id, date, amount, tax, note}` (`amount` = net amount credited, `tax` optional, information only). They do not change holdings or cost basis. Export: table `ausschuettungen.csv`. Without the field nothing changes (no migration, schema version stays 1).
- **Further optional fields (all without migration, schema version stays 1):** category: `budget` (amount per month), `budget_carry` (carry over to next month), `budget_from` (first month, `YYYY-MM`). Transaction: `tax_relevant` (true, only if set). Account: `liability` (debt, balance counts negative), `rate` (monthly savings rate), `cap` (maximum balance), `rate_applied` (last month with the rate booked). Position: `asset_class`, `alert_low`, `alert_high` (price targets). Item: in `extra` `contract_end` (`YYYY-MM-DD`) and `notice_days` (number). Settings: `learn_threshold` (threshold for category suggestions), `default_account` (default account for bookings), `partials` (partial payments: `"item|month"` → list of `{id, amount, date}`; the actual amount in `actuals` is their sum). **Booking:** `own_account` (ID of the account the statement came from; missing = no account, T-081). Import log: `assigned` (IDs of existing bookings that got an account on re-import, for undo). Account: `interest` (interest rate % p. a.). Position: `watch` (watchlist), `currency` (currency of the price source), `symbol` (price symbol). Rhythm: additionally `{"days": 7|14|28, "first": "YYYY-MM-DD"}`.
- **Encrypted backup (`.fcbak`, T-013):** marker `FCBAK1`, salt, nonce, then the export (ZIP) encrypted with AES-256-GCM; key derived from the password with scrypt. The password is never stored.
- **Import data:** transactions of an import carry `import_id`; the settings hold `csv_profiles` (remembered CSV mappings: column headers, mapping, name, column names, last use; at most 10) and `import_log` (the last 30 imports with counts, the source `files` – file name without path, format, layout, period, count; older entries without – up to 30 skipped transactions and the manual entries merged into it so “Undo” can restore them) and `deleted_bookings` (remembered deleted bank transactions: ID, signature, date; up to 5000). Both are part of the export and the restore.
- The export has its own format identifier (`finanzcheck-export`, format version 1) and the program version so later versions can recognise it.

## Backing up
1. **Home Assistant backup:** the main file is in the configuration folder and therefore part of a full Home Assistant backup. **Check that your backup includes the configuration** (look in Home Assistant's backup list).
2. **Copy the file:** before every update copy `/config/.storage/finanzcheck.data` to a safe place.
3. **Export (ZIP):** panel → *Settings* → *Export all data (ZIP)* or service `export_data`. Contains `finanzcheck.json` and one CSV file per table. The export is **not encrypted** and serves to read, archive, switch tools and restore (see below).

## Restoring
- **From a Home Assistant backup:** restore it like any other configuration file.
- **From a copied file:** stop Home Assistant, copy the file as `finanzcheck.data` to `/config/.storage/`, start Home Assistant. Then let FinanzCheck rebuild the statistics.
- **From the export:** panel → *Settings* → *Restore data* → *Restore from export …* and choose the ZIP (`finanzcheck_export_….zip`). There are two steps: first a **preview** (counts per area, now and in the export; nothing is changed), then *Restore now* with a confirmation. This **replaces all current data with the export**. Before that, FinanzCheck automatically backs up the current state as a ZIP in `/config/finanzcheck_export/vor_wiederherstellung_<date>_<time>.zip` (which can be restored the same way). If the backup fails, nothing is changed; if replacing fails, the old state stays. Rejected: files that are not a FinanzCheck export, damaged exports, exports with a newer format or newer schema version (then update FinanzCheck). Older exports are lifted to the current schema version by the migrations. Not part of the export and therefore not restorable: long-term statistics (rebuild them afterwards) and the Alpha Vantage key.

## Encryption
The main file is not encrypted. A passphrase at every start was dropped because Home Assistant restarts often. Alternatives without input would be possible but have limits: the statistics in the database would stay readable. More in [Privacy](PRIVACY.md).

## After data loss
Restore a backup (see above), then rebuild the statistics. Anything entered since the backup is missing. Bank bookings can usually be imported again (duplicates are detected, repeating an import is harmless).
