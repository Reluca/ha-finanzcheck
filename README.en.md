# FinanzCheck for Home Assistant

**English** · [Deutsch](README.md)

**Documentation:** [User manual](docs/MANUAL.md) · [Installation](#installation) · [Getting started](#getting-started) · [Calculation rules](docs/CALCULATION.md) · [Services](docs/SERVICES.md) · [Beta guide](docs/BETA.en.md)

> **Status: beta.** Runs continuously at the author's home but is not yet hardened for other installations (see [CHANGELOG](CHANGELOG.md)).
> Please back up `/config/.storage/finanzcheck.data` before using it. **Testers:** guide, test wishes and known limits in [docs/BETA.en.md](docs/BETA.en.md).

Personal finance overview **entirely local** in Home Assistant, no cloud and no account: fixed costs and income with plan vs. actual, portfolios with
FIFO gain calculation and savings plans, accounts, bank bookings with rule-based assignment, sensors, long-term statistics and a Grafana dashboard.

## Vision
FinanzCheck is a **local finance integration for Home Assistant**: an overview of household ledger, fixed costs and portfolio where you already run your home. Everything stays local, with no cloud or AI required. It does **not aim to be a full household ledger or a full portfolio manager**.
**Deliberately not planned:** tax calculation, loans with repayment plans, pension simulation, receipt OCR. What is planned, what only comes on demand and when FinanzCheck counts as "stable": [Vision, roadmap and the way to a stable version](docs/ROADMAP.en.md).

## Features
- **Items and plan vs. actual:** categories and items (expense, income, saving, provision) with rhythm, due day and amount history.
- **Portfolio:** portfolios, positions, buys/sells, savings plans, prices from Yahoo (ISIN lookup) with OpenFIGI as a fallback, optional Alpha Vantage, or CSV import; gain/loss by FIFO from a start date.
- **Accounts:** balances with history.
- **Currency and language:** English and German UI (follows the user's language), currency from Home Assistant, number and date format by the user's language.
- **Bookings:** enter manually or import bank statements (CSV export of any bank with column mapping, plus PDF statements of known layouts: VR banks, Sparkasse), automatic assignment to fixed items, transfers and categories.
- **Evaluation:** sensors, long-term statistics (`finanzcheck:*`), a dashboard card to browse months, Grafana dashboard.
- **Export:** download all data as a ZIP (JSON and one CSV per table), also as a service for automations.
- **Usability:** its own panel in the sidebar, no YAML needed. A welcome card with a guided setup (categories, accounts, portfolio with opening balances, items, bank statement), starter pack, demo data and a "Getting started" checklist.

## Installation
1. Settings → **Marketplace** → *Browse* → top right **Add from link** → enter `https://github.com/Reluca/ha-finanzcheck` and add it.
2. Search for **FinanzCheck**, choose **Install** and restart Home Assistant.
3. Settings → Devices & services → **Add integration** → *FinanzCheck*.
4. Under **Configure** choose which regular users get access in addition to administrators.

*Older Home Assistant versions with HACS:* HACS → Integrations → menu → **Custom repositories** → same URL, category *Integration*.

## Getting started
1. After installing, open the **FinanzCheck** panel in the sidebar (press Ctrl+F5 once after the first start).
2. On the welcome card start the **guided setup**, apply the **starter pack** (typical categories) or load the **demo data** to try it out. Demo data is
   fictional and can be removed completely with one click; while it is active no long-term statistics are written.
3. The "Getting started" checklist leads through the rest (accounts, portfolio, items, importing bookings).
4. Bank bookings: on the *Import* tab upload a CSV file from your bank and map the columns (dry run first), or (known layouts only) a PDF statement.

## Importing bank bookings
| Way | Status | Notes |
|---|---|---|
| **CSV export of any bank** | available (since 0.10.0) | Detects encoding, delimiter and header row automatically; you map the columns (or set them freely by hand), see a preview, then a dry run. The mapping is remembered for files with the same column headers. |
| **PDF statement** | available, known layouts only | VR banks and Sparkasse (layout with separate debit/credit columns) are read. **Important:** PDF statements are built differently from bank to bank and even between branches of the same bank; we cannot guarantee that your PDF is read. **Your PDF is not read?** Send us an anonymised sample as an issue (all names, IBANs, account numbers, amounts and payment purposes replaced, layout and columns unchanged, never a real statement); we will then build the reader for an upcoming version. If it is not recognised, export the transactions as CSV from online banking, or convert the PDF to CSV with a converter and upload the CSV. Checked strictly (balances must add up, statements must follow without gaps), with dry run. |
| **Enter by hand** | available | Quickly add expenses and income on the *Bookings* tab; matched to the bank booking on a later import. |
| **CAMT.053 and MT940** | planned | Structured bank formats. |
| **Sparkasse and VR banks (CSV)** | available | The CSV exports of Sparkasse (CSV-CAMT in two versions and CSV-MT940) and of the VR banks are detected without manual mapping. Pending bookings are skipped; for CSV-MT940 the counterparty IBAN is built from account number and bank code. Tested with invented sample files. |
| **More PDF layouts** | on a sample | Each layout needs a real, anonymised sample (see CONTRIBUTING). The other Sparkasse layouts are only known from images so far. |
| **OFX, QIF, XLSX** | only on demand | |
| **Photo/OCR of receipts** | deliberately not planned | Heavy add-ons, does not fit a lean local solution. |

For every way: dry run first, duplicate bookings are detected (repeating an import is harmless), then rules, fixed items and transfer detection assign the bookings. Everything runs locally. Details: [User manual](docs/MANUAL.md#importing-a-bank-statement).

## Screenshots
All images show invented data (demo or test data, no real accounts or transactions). The user interface follows the language of the signed-in user; the images show the German version.

| | |
|---|---|
| ![Overview](docs/images/overview.png)<br>**Overview** with totals, net worth history and portfolio | ![Month](docs/images/month.png)<br>**Month:** plan and actual per item |
| ![Bookings](docs/images/bookings.png)<br>**Bookings** with categories and sorting | ![Items](docs/images/items.png)<br>**Items** and categories |
| ![Portfolio](docs/images/depot.png)<br>**Portfolio** with positions, gain/loss by FIFO | ![Accounts](docs/images/accounts.png)<br>**Accounts** with history |
| ![Welcome](docs/images/welcome.png)<br>**Welcome card** on an empty installation | ![CSV import](docs/images/csv-mapping.png)<br>**CSV import:** map the columns |
| ![Prices via CSV](docs/images/csv-prices.png)<br>**Prices via CSV** with dry run | ![Options](docs/images/options.png)<br>**Options** of the integration |
| ![Guided setup](docs/images/wizard.png)<br>**Guided setup** (step by step) | ![Import](docs/images/import.png)<br>**Import:** bank statement, import log, prices |
| ![Settings](docs/images/settings.png)<br>**Settings:** rules, setup, export, maintenance | ![Split a transaction](docs/images/split.png)<br>**Split a transaction** across categories |
| ![Suggestions](docs/images/learn.png)<br>**Suggestions from assignments** (learned locally) | ![Detect and alerts](docs/images/recurring.png)<br>**Detect & alerts** for fixed items |
| ![Budgets](docs/images/budgets.png)<br>**Budgets** with traffic light | ![Calendar and forecast](docs/images/outlook.png)<br>**Calendar & forecast** |
| ![Year analysis](docs/images/year.png)<br>**Year analysis** | ![Returns](docs/images/returns.png)<br>**Returns** and benchmark |
| ![History](docs/images/position-history.png)<br>**Position history** with return and cost comparison | ![Allocation](docs/images/allocation.png)<br>**Allocation & price alerts** |
| ![Import with account](docs/images/import-konto.png)<br>**Check a statement** with the account of the transactions | ![Skipped file](docs/images/import-skipped.png)<br>**Unreadable file** is skipped |
| ![Import successful](docs/images/import-done.png)<br>**Import successful** | ![Choose icon](docs/images/icon-picker.png)<br>**Choose icon** with search |
| ![Earlier transactions](docs/images/assign-items.png)<br>**Assign earlier transactions** | ![Edit category](docs/images/category-edit.png)<br>**Edit category:** merge, delete |
| ![Encrypted export](docs/images/export-enc.png)<br>**Encrypted export** | |


## View in Home Assistant
- **Sidebar panel:** works right after installation.
- **Own dashboard:** in the panel under *Settings* → *View in Home Assistant* → *Show dashboard template*, copy it and paste it into the raw editor. Only Home Assistant standard cards and the bundled month card, **nothing from HACS needed**. Requirements per card: [DASHBOARD.en.md](docs/DASHBOARD.en.md).
- **Grafana (optional):** ready-made file [`grafana/FinanzCheck-Grafana.json`](grafana/FinanzCheck-Grafana.json); needs Grafana and MariaDB/MySQL as recorder database. Instructions: [GRAFANA.en.md](docs/GRAFANA.en.md).

![Dashboard from the template](docs/images/dashboard.png)
*Dashboard from the template with month card, entity cards and history charts (demo data).*

## Documentation
- [**User manual**](docs/MANUAL.md) – what you can do in which tab with which button, with typical workflows
- [Calculation rules](docs/CALCULATION.md) – plan/actual, assigning bookings, FIFO, prices, statistics
- [View in Home Assistant](docs/DASHBOARD.en.md) · [Grafana](docs/GRAFANA.en.md) · [Interfaces](docs/API.en.md)
- [Services](docs/SERVICES.md) – all actions with their fields (for automations and scripts)
- [Privacy](docs/PRIVACY.md) – what is stored where, all internet connections, limits
- [Data format, updates and backup](docs/DATA.md) – how data is stored and backed up, what applies on updates
- [Vision, roadmap and the way to a stable version](docs/ROADMAP.en.md)
- [Contributing](CONTRIBUTING.md) – bank formats, translations, bug reports
- [Changes](CHANGELOG.md)
- [Blog post (German): how FinanzCheck was built with Claude Code](https://blog.reluca-ha-v8.de/finanzcheck-integration/)

## Privacy
All data is stored locally in `/config/.storage/finanzcheck.data` (**not encrypted**). No amounts are sent to the internet; for prices only the ISIN and ticker go to Yahoo, OpenFIGI or (optionally) Alpha Vantage, and this can be **switched off** (new installations start with the price lookup off). No cloud, no AI, no telemetry. All connections, storage locations and limits: [**Privacy**](docs/PRIVACY.md).
Administrators and the users chosen in the options have access. Sensor values (totals only) can technically be read by any HA user.

## Disclaimer
FinanzCheck is a tool for private overview. It provides **no investment, tax or legal advice**. Prices come from third parties without warranty.
Taxes are not part of the gain calculation. Use at your own risk (see [LICENSE](LICENSE)).

## Development
Pure logic without Home Assistant lives in `custom_components/finanzcheck/*.py` and has tests: `python -X utf8 -I tests/test_<name>.py`.
