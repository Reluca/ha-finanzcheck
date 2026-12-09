# Grafana dashboard (optional)

Deutsch: [GRAFANA.md](GRAFANA.md)

The Grafana dashboard “FinanzCheck – Vermögen & Haushalt” shows net worth history, **assets and liabilities separately**, portfolio per owner and per depot, plan vs. actual,
**balance per month (income minus expenses)**, **budgets (spent and remaining)**, **split by asset class**, spending by category and a year comparison. It reads the integration's **long-term statistics** (`finanzcheck:*`) **directly from the Home Assistant database**. It is an extra for advanced
users; the panel and the HA dashboard ([DASHBOARD.en.md](DASHBOARD.en.md)) do not need it.

## Requirements

| What | Details |
|---|---|
| **Grafana** | Version 9.0 or newer, reachable in your home network (own server, Docker or add-on). The MySQL plugin is built into Grafana. |
| **MariaDB or MySQL recorder database** | Home Assistant has `recorder: db_url: mysql://…` configured. **It does not work with the default SQLite database.** |
| **Read-only database user** | A separate user for reading only (see below). Do not share credentials in files or screenshots. |
| **Data source in Grafana** | Type **MySQL** (also works for MariaDB) pointing to the Home Assistant database. |
| **Statistics exist** | Real data in FinanzCheck. Statistics are written automatically after changes (otherwise “Rebuild statistics” in the panel). **Demo data** writes nothing. |
| **The file** | `grafana/FinanzCheck-Grafana.json` from this repository (open the file → “Raw” → save as, or download the repository as a zip). |

## Set up

1. **Create a read-only user** (in MariaDB, with an administrator account; adjust database name and password):
   ```sql
   CREATE USER 'grafana_ro'@'%' IDENTIFIED BY 'a-long-password';
   GRANT SELECT ON homeassistant.statistics TO 'grafana_ro'@'%';
   GRANT SELECT ON homeassistant.statistics_meta TO 'grafana_ro'@'%';
   FLUSH PRIVILEGES;
   ```
   The dashboard only needs these two tables. Instead of `%` better use the IP address of the Grafana machine.
2. **Create the data source:** Grafana → Connections → Data sources → Add → **MySQL**. Host `database-ip:3306`, Database `homeassistant` (or whatever you configured),
   user and password as above → *Save & test* must report “Database Connection OK”.
3. **Import the dashboard:** Grafana → Dashboards → New → **Import** → upload the JSON file. In the **MariaDB** field choose the data source from step 2 → Import.
4. Pick a suitable time range at the top right (for example “Last 12 months”).

## What the dashboard shows and what is missing
New in this version: **assets and liabilities** (separate, liabilities in red) and **balance per month** (plan, and actual for months with recorded income and expenses). The assets and liabilities series exist from version 0.19.0; for older periods use **Rebuild statistics** once in the panel. This also changes the history of **account balances total** and **net worth** if you have entered liabilities: they are now subtracted (they were wrongly added before).

From version 0.19.0 (dashboard version 7) there are also: **Budgets: spent and remaining** (table with the last month of the selected range: available including carry-over, spent, remaining, percent used; next to it **Budget remaining per month**, below 0 the budget is exceeded) and **Split by asset class** (pie chart of the latest values and a stacked history). They use the new series `finanzcheck:budget_<category>_month` and `finanzcheck:class_<asset_class>`; for older periods use **Rebuild statistics** once in the panel. Positions without an asset class appear as “Ohne Anlageklasse” (“No asset class”). The panels show data only once budgets (Items tab, Budgets) or asset classes on the positions have been entered.

From version 0.20.0 (dashboard version 8) there are also: the variable **Fixed-cost categories** (top of the dashboard, multi-select: choose the categories with items, savings and provision, then save the dashboard). It separates **Running expenses per month by category** from **Fixed costs, savings and provision per month by category** (each with a pie chart). New as well: **Fixed costs vs. running expenses per month**, **Savings rate per month**, **Plan vs. actual: income, savings, provision**, **Portfolio: gain/loss per month**, **Portfolio distributions (cumulative)** and the tiles “Gain/loss since purchase”, “Gain/loss in the month” and “Expenses actual”. The distributions series appears after “Rebuild statistics”. “Portfolio: gain/loss per month” uses a window function and needs **MariaDB 10.2 or newer** or MySQL 8.

**Not** included on purpose: returns (IRR/TWR) and year analysis.

## More series
Besides the dashboard's series there are more statistic IDs (per account, portfolio per owner, running expenses per month). The complete list is in [API.en.md](API.en.md). You can build your own panels with the same SQL queries (tables `statistics_meta` and `statistics`, filter `statistic_id LIKE 'finanzcheck:%'`). The budget and alert counters (`budget_over_count` etc.) are **not** statistic series; they are in Home Assistant's normal state history.

## Troubleshooting

| Symptom | Cause and remedy |
|---|---|
| All panels empty (“No data”) | Do statistics exist? Check in the database: `SELECT statistic_id FROM statistics_meta WHERE statistic_id LIKE 'finanzcheck:%';` Empty → enter real data or use “Rebuild statistics” in the panel. Demo data writes nothing. |
| “Datasource not found” | No data source was chosen during import, or it is not of type MySQL. Import the dashboard again. |
| “Access denied” / “Table doesn't exist” | The user may not read `statistics` and `statistics_meta`, or the database name is wrong. |
| Connection fails | Home Assistant uses SQLite (default), or the database does not accept outside connections (`bind-address` in the MariaDB configuration, firewall). |
| Times shifted | The database time zone differs from Grafana; adjust the time zone in the dashboard settings. |
| Some series missing | Only currently maintained series are shown (written within the last 3 days). Archived accounts, positions and items do not count. |

## Rebuilding the dashboard

The file is generated from `dashboard/build_grafana.py` when publishing. Generate it yourself: `python dashboard/build_grafana.py FinanzCheck-Grafana.json`.
The titles inside the dashboard are in German.
