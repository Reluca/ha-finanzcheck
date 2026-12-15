# Privacy and data security

This page describes where FinanzCheck stores your data, which internet connections exist, and what it does **not** protect. It describes the version at the top of [CHANGELOG.md](../CHANGELOG.md) and was checked against the source code. This is not legal advice.

**In short:** Everything stays local in your Home Assistant. There is no cloud, no AI service, no telemetry and no advertising. Only price lookups (ISIN or ticker), **if you have switched the online price lookup on**, and, once, the installation of the `pypdf` package go to the internet.

## 1. What is stored where?

| What | Where | Note |
|---|---|---|
| All financial data (accounts, bookings, items, portfolio, rules, settings) | `/config/.storage/finanzcheck.data` | Plain text (JSON), **not encrypted** |
| Long-term statistics (totals, categories per month, portfolio values) | Home Assistant recorder database, statistic IDs `finanzcheck:*` | Plain text in the HA database |
| Sensor values (totals only) | HA states and history | Any HA user can read them |
| Uploaded bank statement (PDF/CSV), only until the import | `/config/finanzcheck_import/bookings.json` | Deleted after the import (default: `delete_file: true`) |
| Data export (ZIP) | Browser download, or with the service `export_data` in `/config/finanzcheck_export/` | Plain text (JSON and CSV), **not encrypted** unless you set a password at export (then `.fcbak`, AES-256-GCM; the password is not stored, without it there is no access); the service keeps the file until you delete it |
| Amazon orders (optional, from your export file or the copied page text) | `/config/.storage/finanzcheck.data` (collection `amazon`) | Item names, prices, product groups and order dates in plain text; FinanzCheck never fetches them from Amazon. **Remove Amazon data** deletes them |
| Alpha Vantage key (optional) | Integration options (HA config entry) | Plain text in `/config/.storage/core.config_entries` |

The uploaded PDF/CSV files themselves are not kept. Only the bookings read from them are stored, plus the **file name** (without path) in the import log so it stays clear what came from where. Avoid file names with personal details if that bothers you.

## 2. Internet connections

Requests come from your Home Assistant server. The services see its IP address.

| Target | When | What is sent | What is not |
|---|---|---|---|
| **Yahoo Finance** (`query1.finance.yahoo.com`) | Only with the online price lookup switched on. Price lookup: automatically every 3 hours, on “Fetch prices now”, and in the wizard when you enter an ISIN | ISIN (search) or ticker (price history), for positions in a foreign currency also the exchange-rate symbol (e.g. `USDEUR=X`), `User-Agent: Mozilla/5.0` | Amounts, quantities, names, account data |
| **OpenFIGI** (`api.openfigi.com`) | Only if Yahoo finds no usable symbol for an ISIN | ISIN, without key or account | as above |
| **Alpha Vantage** (`www.alphavantage.co`) | Only if you enter your own key in the options and Yahoo returns nothing | Ticker or ISIN as search term and **your API key** | as above |
| **PyPI** (via Home Assistant's package installer) | Once, at the first PDF upload, if `pypdf` is missing | Package name and version (`pypdf==7.1.1`) | all financial data |

Please note:
- **Your list of ISINs reveals what you hold.** Amounts and quantities are not sent, but a price service sees which securities are queried regularly. If you do not want that, turn the price lookup off (see section 4) and enter prices by hand or via CSV.
- All price sources are third parties with their own terms. Yahoo is an unofficial interface.
- The interface (panel, month card) does not load anything from outside servers (no fonts, scripts or images from the web).
- There is **no telemetry, no error reporting to outside servers, no cloud sync and no AI feature.** There is no connection to bank servers (no FinTS/PSD2); bookings only come from your file.

## 3. Who can see what?

Status: checked in the code (0.17.0). “Permitted” means: **administrators** and the users selected in the integration options. Without a selection it is administrators only. The check runs **on the server**, not only in the interface; a test (`tests/test_access.py`) ensures that no websocket command, HTTP endpoint or service is added without this check.

| What | Who can do it |
|---|---|
| Panel data (bookings, items, portfolio, accounts), month card (data request) | permitted users |
| All changes made through the panel (websocket `finanzcheck/call`) | permitted users |
| Services `finanzcheck.*` (also Developer Tools) | permitted users; **automations and scripts without a user context are allowed** |
| Statement upload, export (download), restore | permitted users |
| “FinanzCheck” entry in the sidebar | visible to everyone, nothing opens without permission |
| The panel's program files (JavaScript) | any signed-in user; they contain only code, **no data** |
| **Sensor values** (totals: expenses, income, portfolio value, balances, net worth, etc.) | **any Home Assistant user**, as well as dashboards, automations and voice assistants that expose the sensors |
| **Long-term statistics** (monthly totals, categories) in the Home Assistant database | anyone with database access (e.g. Grafana, database add-on) |
| Files: `/config/.storage/finanzcheck.data`, `/config/finanzcheck_export/` (exports and backups made before a restore), `/config/finanzcheck_import/` | anyone with access to `/config` (file access, Samba/SSH add-on, Docker volume) |

What this means for you:
- If you do not want the **totals** visible to every user, you have to limit the sensors yourself (e.g. dashboards for administrators only, do not expose them to voice assistants). FinanzCheck cannot switch this off so far.
- Individual bookings, merchants and portfolio positions are **not** visible through sensors, only through the panel (permitted users) and the files.
- **There is no PIN protection** (e.g. for a wall tablet signed in as administrator). Whoever is signed in on the device sees everything their user may see. Use a separate user without permission for that.
- Exports and backups in `/config/finanzcheck_export/` are unencrypted and stay until you delete them.

## 4. Turning the price lookup on and off

The online price lookup (Yahoo, OpenFIGI, Alpha Vantage) has a switch: in the panel under **Settings** → **Use online price lookup** (or the service `set_online_prices`). When off, **no price requests** are sent, neither automatically nor via “Fetch prices now”. You then maintain prices with **Price** (by hand) or **Prices (CSV)**.

- **New installation:** starts **switched off**.
- **Existing installation** (data already present when updating to 0.16.0): keeps its previous behavior, the lookup stays **switched on**. Switch it off if you do not want it.
- The Alpha Vantage key is not used while the lookup is off; you can also delete it in the options.
- **Second price source:** Alpha Vantage is the fallback when Yahoo returns nothing. It is **only active if you enter your own key in the options** (new installations: no key, so off) and also depends on the switch above. The key is stored in plain text in `/config/.storage/core.config_entries` (not in the FinanzCheck data and not in the export). There are deliberately no further sources unless they are needed.
- **When a price source fails:** FinanzCheck never counts a missing price as 0 and does not crash; an error for one position does not stop the others. A position **without a price** is missing from portfolio value and net worth; **out-of-date prices** (older than 5 days) and positions for which the last lookup returned nothing are reported by the panel at the top of the overview and the portfolio as a “Price notice”. The last known price then applies; prices can always be entered by hand (**Price**) or via **Prices (CSV)**. The notes about the last lookup are kept in memory only and disappear on restart until the next lookup has run.
- The one-time installation of `pypdf` at the first PDF upload does not depend on this switch. If you only use CSV, you do not need it.

## 5. What FinanzCheck does not protect

- The data is **not encrypted**. Anyone who can read `/config` (file access, Samba/SSH add-on, Docker volume, stolen disk) can read everything.
- Home Assistant backups contain `/config/.storage`. They are only as safe as your backup password and the place they are stored. Home Assistant encrypts its own backups by default; **check this in your backup settings**, especially for cloud backups.
- There is no encryption or password scheme of its own. A password prompt after every restart was deliberately rejected because Home Assistant is restarted often.
- The long-term statistics live in the HA database and would be exposed even with an encrypted FinanzCheck file.

## 6. Recommendations

1. Run services like Samba, SSH or a file editor only with a password and only in your home network; do not expose Home Assistant to the internet without strong protection.
2. Only grant access to people who may see the financial data, and create normal users without administrator rights.
3. Have HA backups encrypted and keep the key separately.
4. Before bigger changes, make a copy of `/config/.storage/finanzcheck.data`.
5. When you show FinanzCheck data in bug reports (GitHub), blank out amounts, IBANs and names first.

## 7. Deleting

If you remove the integration, `/config/.storage/finanzcheck.data` stays. Delete the file by hand if the data should be gone. The `finanzcheck:*` statistics stay in the recorder database until they are cleaned up there by hand.
