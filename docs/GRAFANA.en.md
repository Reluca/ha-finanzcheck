# Grafana dashboard (optional)

Deutsch: [GRAFANA.md](GRAFANA.md)

The Grafana dashboard “FinanzCheck – Vermögen & Haushalt” shows net worth history, portfolio per owner and per depot, plan vs. actual, spending by category and a
year comparison. It reads the integration's **long-term statistics** (`finanzcheck:*`) **directly from the Home Assistant database**. It is an extra for advanced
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
