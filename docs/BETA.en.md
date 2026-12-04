# Beta test: guide for testers

Deutsch: [BETA.md](BETA.md)

Thank you for trying FinanzCheck! This page says what you need, what should be tested and how to report problems.

## Before you start
- **Tested with:** Home Assistant 2026.11.3 (Core in Docker, fresh test instance). Other versions and install types (Supervisor/HAOS) have not been checked with this release.
- **Try it with demo data first** (welcome card in the panel). It is invented, can be removed with one click and does not touch your real data.
- **Make a backup** before entering real data: copy the file `/config/.storage/finanzcheck.data`. It is the integration's entire data.
- **Preferably on a test instance, or with care on your main instance.** The integration only writes to its own file and to the long-term statistics (`finanzcheck:*`) and does not change other integrations.
- **No amounts are sent to the internet.** For prices, ISIN and ticker go to Yahoo or OpenFIGI (and optionally Alpha Vantage).

## Installation
See the [README](../README.en.md): Settings → Marketplace → Browse → **Add from link** → `https://github.com/Reluca/ha-finanzcheck` → search for FinanzCheck → install → restart Home Assistant → add the integration → Ctrl+F5.

## What I would like tested
1. **First start:** welcome card, load and remove demo data, afterwards everything is empty.
2. **Guided setup** with your real data: accounts, portfolio, positions with ISIN (does a price history appear?), fixed items.
3. **Importing bank bookings**, especially **your bank's CSV** (map the columns, read the dry run). Do bookings wrongly end up under “Other expenses”? Are signs and date format right?
4. **Prices:** “Fetch prices now” with German and foreign securities; optionally an Alpha Vantage key; prices via CSV for funds without an online price.
5. **Language and currency:** HA user profile set to English, another currency in HA (test instance only!).
6. **Dashboard template** in the panel (tab “Settings”): does it work for you? Are the entities right?
7. **New in 0.17.0:** more robust duplicate detection (with a “possible duplicates” notice), rules with order and origin, rule suggestion after a manual assignment, rent and utilities in the starter pack, current price in the portfolio wizard. New in 0.16.0: import log (“Undo”), “Re-apply rules”, CSV profiles, export and **restore** (test data only!).
8. **Anything unclear:** texts, labels, missing explanations.

## Known limits
- Bank statements as **PDF** only for known layouts (VR banks; Sparkasse with separate debit/credit columns, checked on one demo statement only); PDFs are built differently per bank and branch, for all other banks use **CSV**. CSV mappings (including Sparkasse CSV-CAMT/CSV-MT940 and VR banks) were only checked with invented sample files, not with real bank exports.
- The **Yahoo** price source is unofficial and may block requests or change. The second source **Alpha Vantage** has not been checked with many German symbols.
- **Changing the currency** in HA changes the unit of the long-term statistics; do not try it on your main instance.
- The **Grafana dashboard** has only been tested at SQL level, not against a real Grafana. It needs MariaDB/MySQL.
- The built-in **default rules** for assigning bookings are designed for German merchants (can be switched off).
- Taxes are not part of the gain calculation. No orders are placed.
- The UI is available in German and English; other languages are missing.

## Reporting problems and wishes
On GitHub under **Issues** → *New issue*: template “Bug report” or “Feedback / request”.

**Please remove beforehand:** IBANs, account numbers, names, merchant names with a location, contract numbers, amounts, API keys, IP addresses and credentials. Check screenshots and log excerpts before uploading.

Helpful for bug reports:
- FinanzCheck version (Settings → Devices & services → FinanzCheck) and Home Assistant version
- What you did, what happened and what you expected
- Log excerpt: Settings → System → Logs (filter for “finanzcheck”), or the browser console (F12) for panel errors
