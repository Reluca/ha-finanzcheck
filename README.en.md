# FinanzCheck for Home Assistant

**English** · [Deutsch](README.md)

**Documentation:** [User manual](docs/MANUAL.md) · [Installation](#installation) · [Getting started](#getting-started) · [Calculation rules](docs/CALCULATION.md) · [Services](docs/SERVICES.md) · [Beta guide](docs/BETA.en.md)

> **Status: beta.** Runs continuously at the author's home but is not yet hardened for other installations (see [CHANGELOG](CHANGELOG.md)).
> Please back up `/config/.storage/finanzcheck.data` before using it. **Testers:** guide, test wishes and known limits in [docs/BETA.en.md](docs/BETA.en.md).

Personal finance overview **entirely local** in Home Assistant, no cloud and no account: fixed costs and income with plan vs. actual, portfolios with
FIFO gain calculation and savings plans, accounts, bank bookings with rule-based assignment, sensors, long-term statistics and a Grafana dashboard.

## Features
- **Items and plan vs. actual:** categories and items (expense, income, saving, provision) with rhythm, due day and amount history.
- **Portfolio:** portfolios, positions, buys/sells, savings plans, prices from Yahoo (ISIN lookup) with OpenFIGI as a fallback, optional Alpha Vantage, or CSV import; gain/loss by FIFO from a start date.
- **Accounts:** balances with history.
- **Currency and language:** English and German UI (follows the user's language), currency from Home Assistant, number and date format by the user's language.
- **Bookings:** enter manually or import bank statements (CSV export of any bank with column mapping, plus PDF statements of German VR banks), automatic assignment to fixed items, transfers and categories.
- **Evaluation:** sensors, long-term statistics (`finanzcheck:*`), a dashboard card to browse months, Grafana dashboard.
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
4. Bank bookings: on the *Prices & import* tab upload a CSV file from your bank and map the columns (dry run first), or a PDF statement of German VR banks.

## Screenshots
All images show invented demo data. The user interface follows the language of the signed-in user; the images show the German version.

| | |
|---|---|
| ![Overview](docs/images/overview.png)<br>**Overview** with totals, net worth history and portfolio | ![Month](docs/images/month.png)<br>**Month:** plan and actual per item |
| ![Bookings](docs/images/bookings.png)<br>**Bookings** with categories, sorting and import | ![Items](docs/images/items.png)<br>**Items** and categories |
| ![Portfolio](docs/images/depot.png)<br>**Portfolio** with positions, gain/loss by FIFO | ![Accounts](docs/images/accounts.png)<br>**Accounts** with history |
| ![Welcome](docs/images/welcome.png)<br>**Welcome card** on an empty installation | ![CSV import](docs/images/csv-mapping.png)<br>**CSV import:** map the columns |
| ![Prices via CSV](docs/images/csv-prices.png)<br>**Prices via CSV** with dry run | ![Options](docs/images/options.png)<br>**Options** of the integration |
| ![Guided setup](docs/images/wizard.png)<br>**Guided setup** (step by step) | |


## View in Home Assistant
- **Sidebar panel:** works right after installation.
- **Own dashboard:** in the panel under *Prices & import* → *View in Home Assistant* → *Show dashboard template*, copy it and paste it into the raw editor. Only Home Assistant standard cards and the bundled month card, **nothing from HACS needed**. Requirements per card: [DASHBOARD.en.md](docs/DASHBOARD.en.md).
- **Grafana (optional):** ready-made file [`grafana/FinanzCheck-Grafana.json`](grafana/FinanzCheck-Grafana.json); needs Grafana and MariaDB/MySQL as recorder database. Instructions: [GRAFANA.en.md](docs/GRAFANA.en.md).

![Dashboard from the template](docs/images/dashboard.png)
*Dashboard from the template with month card, entity cards and history charts (demo data).*

## Documentation
- [**User manual**](docs/MANUAL.md) – what you can do in which tab with which button, with typical workflows
- [Calculation rules](docs/CALCULATION.md) – plan/actual, assigning bookings, FIFO, prices, statistics
- [View in Home Assistant](docs/DASHBOARD.en.md) · [Grafana](docs/GRAFANA.en.md)
- [Services](docs/SERVICES.md) – all actions with their fields (for automations and scripts)
- [Changes](CHANGELOG.md)
- [Blog post (German): how FinanzCheck was built with Claude Code](https://blog.reluca-ha-v8.de/finanzcheck-integration/)

## Privacy
All data is stored in `/config/.storage/finanzcheck.data`. No amounts are sent to the internet; for prices only the ISIN and ticker go to Yahoo, OpenFIGI or (optionally) Alpha Vantage.
Administrators and the users chosen in the options have access. Sensor values (totals only) can technically be read by any HA user.

## Disclaimer
FinanzCheck is a tool for private overview. It provides **no investment, tax or legal advice**. Prices come from third parties without warranty.
Taxes are not part of the gain calculation. Use at your own risk (see [LICENSE](LICENSE)).

## Development
Pure logic without Home Assistant lives in `custom_components/finanzcheck/*.py` and has tests: `python -X utf8 -I tests/test_<name>.py`.
